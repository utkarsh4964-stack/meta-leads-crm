"""ONLY if Meta blocks you: a SIMULATED lead, labelled as such. Usage: python simulate.py https://your-app"""
import hashlib, hmac, json, sys, time
import httpx
from dotenv import load_dotenv
from psycopg.types.json import Jsonb
load_dotenv()
import app

lid = f"SIM-{int(time.time())}"
lead = {"created_time": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime()),
        "form_id": "SIM", "form_name": "SIMULATED form", "field_data": [
        {"name": "full_name", "values": ["SIMULATED Lead"]},
        {"name": "phone_number", "values": ["98765 43210"]},
                {"name": "budget", "values": ["80 lakh"]},
        {"name": "preferred_location", "values": ["Sector 62, Noida"]}]}
with app.db() as c:  # stands in for the Graph API fetch; next_try delays it until the signal lands
    c.execute("insert into inbox (leadgen_id, source, raw, next_try) values "
              "(%s,'simulated',%s, now() + interval '5 seconds')", (lid, Jsonb(lead)))
body = json.dumps({"object": "page", "entry": [{"changes": [
    {"field": "leadgen", "value": {"leadgen_id": lid}}]}]}).encode()
sig = "sha256=" + hmac.new(app.env("APP_SECRET").encode(), body, hashlib.sha256).hexdigest()
r = httpx.post(sys.argv[1] + "/webhook", content=body, headers={"x-hub-signature-256": sig})
print(lid, r.status_code, r.text)
