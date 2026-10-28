# Helper: python share_new_fields_iter196.py mom|dad [check] — merge 5 new fields + sign data into statement, sign & share
import sys

sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import test_signing_amendments_iter186 as t  # noqa: E402

STMT = f"{t.BASE_URL}/api/foundation-statement"
NEW = ["school_messages", "school_conferences", "school_iep504", "med_doctors", "med_medicines"]
who = sys.argv[1]
email, name, sched, reloc = (("parent3@test.com", "Morgan Mother", "Week on week off", "60") if who == "mom"
                             else ("parent4@test.com", "Casey Father", "2-2-3 rotation", "90"))
s = t.login(email)
cur = s.get(STMT).json()
d = (cur.get("data") or (cur.get("statement") or {}).get("data") or {})
print("current new fields:", {k: d.get(k) for k in NEW})
if len(sys.argv) > 2:
    sys.exit()
d.update(t.data(name, sched, reloc))
d.update({k: True for k in NEW})
r = s.put(STMT, json={"data": d})
print("put", r.status_code, r.json().get("signed"))
r = s.post(f"{STMT}/share")
print("share", r.status_code, r.text[:200])
