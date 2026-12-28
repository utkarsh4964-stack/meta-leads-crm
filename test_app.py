"""Offline test: real Postgres, fake Meta and Telegram. Needs DATABASE_URL."""
import hashlib, hmac, json, os
os.environ.update(APP_SECRET="s", VERIFY_TOKEN="v", RECONCILE_KEY="k", PAGE_ID="p",
                  CONTACT_EMAIL="a@b.c")
import app
from fastapi.testclient import TestClient

sent, down = [], {"graph": False, "telegram": False}

def fake_graph(path, **_):
    if down["graph"]: raise RuntimeError("Graph 500")
    if path == "p/leadgen_forms": return {"data": [{"id": "f"}]}
    if path == "f/leads": return {"data": [{"id": "1"}, {"id": "2"}, {"id": "3"}]}
    if path == "f": return {"name": "Flat enquiry"}
    phone = "<test lead: dummy data for phone_number>" if path == "3" else "098765 43210"
    return {"id": path, "form_id": "f", "created_time": "2026-12-28T10:00:00+0000", "field_data": [
        {"name": "full_name", "values": ["Asha"]}, {"name": "phone_number", "values": [phone]},
        {"name": "budget", "values": ["80L"]}]}

def fake_telegram(text):
    if down["telegram"]: raise RuntimeError("Telegram 500")
    sent.append(text)

app.graph, app.telegram = fake_graph, fake_telegram
with app.db() as c:
    c.execute("drop table if exists inbox, leads, failures")
    c.execute(open("schema.sql").read())
client = TestClient(app.app)

def signal(lid, secret=b"s"):
    body = json.dumps({"entry": [{"changes": [{"field": "leadgen", "value": {"leadgen_id": lid}}]}]}).encode()
    sig = "sha256=" + hmac.new(secret, body, hashlib.sha256).hexdigest()
    return client.post("/webhook", content=body, headers={"x-hub-signature-256": sig})

def q(sql):
    with app.db() as c: return c.execute(sql).fetchall()

def retry_now():
    with app.db() as c: c.execute("update inbox set next_try=now()")
    app.process_inbox()

assert signal("1", b"wrong").status_code == 403
down["graph"] = True; signal("1")
assert not q("select * from leads") and q("select attempts from inbox")[0]["attempts"] == 1
down.update(graph=False, telegram=True); retry_now()
assert len(q("select * from leads")) == 1 and not sent           # saved, alert pending
down["telegram"] = False; retry_now()
assert len(sent) == 1
signal("1"); assert len(sent) == 1                               # repeated notification
r = client.post("/reconcile", headers={"x-key": "k"}).json()     # 2 and 3 were "missed"
assert r == {"checked": 3, "recovered": 2}, r
rows = q("select * from leads order by dedupe_key")
assert len(rows) == 2 and len(sent) == 3
good = [x for x in rows if x["phone_valid"]][0]
assert good["phone"] == "+919876543210" and good["leadgen_ids"] == ["1", "2"]
assert good["stage"] == "New" and good["submitted_ist"] == "28 Dec 2026, 03:30:00 PM IST"
assert client.get("/webhook?hub.mode=subscribe&hub.verify_token=v&hub.challenge=9").text == "9"
print("ALL TESTS PASSED")
