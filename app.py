import asyncio, hashlib, hmac, json, logging, os, re
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import httpx, psycopg
from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

log = logging.getLogger("leads")
IST = timezone(timedelta(hours=5, minutes=30))
GRAPH = "https://graph.facebook.com/" + os.getenv("GRAPH_VERSION", "v26.0")
env = os.environ.__getitem__

def db():
    return psycopg.connect(env("DATABASE_URL"), autocommit=True, row_factory=dict_row)

def graph(url, **params):
    # token goes in a header so it never appears in logged URLs
    r = httpx.get(url if url.startswith("http") else f"{GRAPH}/{url}", params=params or None,
                  headers={"Authorization": f"Bearer {env('PAGE_ACCESS_TOKEN')}"}, timeout=15)
    if r.is_error:
        raise RuntimeError(f"Graph {r.status_code}: {r.text[:300]}")
    return r.json()

def telegram(text):
    try:
        r = httpx.post(f"https://api.telegram.org/bot{env('TELEGRAM_BOT_TOKEN')}/sendMessage",
                       json={"chat_id": env("TELEGRAM_CHAT_ID"), "text": text}, timeout=15)
    except httpx.HTTPError as e:
        raise RuntimeError(f"Telegram unreachable: {type(e).__name__}") from None
    if r.is_error:
        raise RuntimeError(f"Telegram {r.status_code}: {r.text[:200]}")

def normalise_phone(raw):
    """Return (phone, valid). Invalid input is kept as typed, never dropped."""
    raw = (raw or "").strip()
    d = re.sub(r"\D", "", raw)
    if raw.startswith("+") and not d.startswith("91"):
        return raw, False
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    if re.fullmatch(r"[6-9]\d{9}", d) and not re.search(r"[A-Za-z]", raw):
        return "+91" + d, True
    return raw, False

def save_lead(conn, leadgen_id, lead):
    answers = {f["name"]: ", ".join(f.get("values", [])) for f in lead.get("field_data", [])}
    name = answers.get("full_name") or " ".join(
        filter(None, [answers.get("first_name"), answers.get("last_name")]))
    phone, valid = normalise_phone(answers.get("phone_number") or answers.get("phone"))
    form_id = lead.get("form_id", "")
    form_name = lead.get("form_name") or (graph(form_id, fields="name")["name"] if form_id else "")
    created = datetime.strptime(lead["created_time"], "%Y-%m-%dT%H:%M:%S%z")
    ist = created.astimezone(IST).strftime("%d %b %Y, %I:%M:%S %p IST")
    key = f"{phone}|{form_id}" if valid else f"id:{leadgen_id}"
    row = conn.execute("""
        insert into leads (dedupe_key, leadgen_ids, name, phone, phone_valid, answers,
                           form_name, submitted_at, submitted_ist)
        values (%s, array[%s], %s, %s, %s, %s, %s, %s, %s)
        on conflict (dedupe_key) do update set leadgen_ids =
          case when %s = any(leads.leadgen_ids) then leads.leadgen_ids
               else array_append(leads.leadgen_ids, %s) end
        returning *""",
        (key, leadgen_id, name, phone, valid, Jsonb(answers), form_name, created, ist,
         leadgen_id, leadgen_id)).fetchone()
    title = "New lead" if row["leadgen_ids"][0] == leadgen_id else "Repeat enquiry"
    extra = "\n".join(f"{k}: {v}" for k, v in answers.items()
                      if k not in ("full_name", "phone_number", "phone"))
    warn = "" if valid else " (CHECK NUMBER)"
    return f"{title}\n{name}\n{phone}{warn}\n{extra}\n{form_name}\n{ist}"

def process_inbox():
    with db() as conn:
        # one processor at a time, so no double alerts
        if not conn.execute("select pg_try_advisory_lock(42) as ok").fetchone()["ok"]:
            return
        rows = conn.execute("""select * from inbox where status='pending' and next_try <= now()
                               order by received_at limit 50""").fetchall()
        for r in rows:
            lid = r["leadgen_id"]
            try:
                lead = r["raw"] or graph(lid, fields="id,created_time,field_data,form_id")
                conn.execute("update inbox set raw=%s where leadgen_id=%s", (Jsonb(lead), lid))
                message = save_lead(conn, lid, lead)        # CRM first
                if not r["alerted_at"]:
                    telegram(message)                       # then alert
                conn.execute("""update inbox set status='done', last_error=null,
                    alerted_at=coalesce(alerted_at, now()) where leadgen_id=%s""", (lid,))
            except Exception as e:
                n, err = r["attempts"] + 1, f"{type(e).__name__}: {e}"[:500]
                delay = min(30 * 2 ** min(n - 1, 10), 3600)  # 30s, 60s ... max 1h, never gives up
                log.warning("lead %s attempt %s failed: %s", lid, n, err)
                conn.execute("insert into failures (leadgen_id, error) values (%s,%s)", (lid, err))
                conn.execute("""update inbox set attempts=%s, last_error=%s,
                    next_try=now() + make_interval(secs => %s) where leadgen_id=%s""",
                    (n, err, delay, lid))
                if n == 5:
                    try:
                        telegram(f"Lead {lid} failed 5 times, still retrying. Check the failures table.")
                    except Exception:
                        log.exception("could not send failure alert")

def safe_process():
    try:
        process_inbox()
    except Exception:
        log.exception("processor error")

def enqueue(conn, leadgen_id, source):
    return conn.execute("""insert into inbox (leadgen_id, source) values (%s,%s)
                           on conflict do nothing""", (leadgen_id, source)).rowcount

@asynccontextmanager
async def lifespan(_):
    async def loop():
        while True:
            await asyncio.to_thread(safe_process)
            await asyncio.sleep(15)
    task = asyncio.create_task(loop())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)

@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    return {"ok": True}

@app.get("/privacy", response_class=PlainTextResponse)
def privacy():
    return ("Privacy policy (test app). Details submitted in our lead forms (name, phone, budget, "
            "location) are used only to contact you about property enquiries. They are not sold. "
            f"To have your data deleted, email {env('CONTACT_EMAIL')}.")

@app.get("/webhook")
def verify(request: Request):
    q = request.query_params
    if q.get("hub.mode") == "subscribe" and q.get("hub.verify_token") == env("VERIFY_TOKEN"):
        return Response(q.get("hub.challenge", ""), media_type="text/plain")
    raise HTTPException(403)

def store_signal(payload):
    with db() as conn, conn.transaction():
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                if change.get("field") == "leadgen":
                    enqueue(conn, str(change["value"]["leadgen_id"]), "webhook")

@app.post("/webhook")
async def receive(request: Request, tasks: BackgroundTasks):
    body = await request.body()
    good = "sha256=" + hmac.new(env("APP_SECRET").encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good.encode(), request.headers.get("x-hub-signature-256", "").encode()):
        raise HTTPException(403, "bad signature")
    # if the database is down this raises, we return 500 and Meta redelivers
    await asyncio.to_thread(store_signal, json.loads(body))
    tasks.add_task(safe_process)
    return {"ok": True}

def pages(path, **params):
    data = graph(path, **params)
    while True:
        yield from data.get("data", [])
        url = data.get("paging", {}).get("next")
        if not url:
            return
        data = graph(url)

@app.post("/reconcile")
def reconcile(tasks: BackgroundTasks, x_key: str = Header("")):
    """Compare every lead Meta holds with our inbox and queue the missing ones."""
    if not hmac.compare_digest(x_key.encode(), env("RECONCILE_KEY").encode()):
        raise HTTPException(403)
    checked = added = 0
    with db() as conn:
        for form in pages(f"{env('PAGE_ID')}/leadgen_forms", fields="id", limit=100):
            for lead in pages(f"{form['id']}/leads", fields="id", limit=100):
                checked += 1
                added += enqueue(conn, lead["id"], "reconcile")
    tasks.add_task(safe_process)
    return {"checked": checked, "recovered": added}
