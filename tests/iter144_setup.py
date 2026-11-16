# Setup for iter144 UI testing: fresh pro + case with both parents completed (non-example.com domain so pytest cleanup won't wipe it mid-session)
import json, sys, uuid
sys.path.insert(0, "/app/backend/tests")
import casekit
from casekit import new_user, fill

API = "https://align-report.preview.emergentagent.com/api"
tag = uuid.uuid4().hex[:6]
dom = "qa-iter144.com"
pro = new_user(API, "professional", "TEST Pro144", email=f"pro_{tag}@{dom}")
ea, eb = f"pa_{tag}@{dom}", f"pb_{tag}@{dom}"
r = pro.post(f"{API}/joint/reports/professional", json={"subject": "education", "custom_subject": "", "child_name": "TEST_Kid",
             "parent_a_name": "Parent A", "parent_a_email": ea, "parent_b_name": "Parent B", "parent_b_email": eb})
assert r.status_code == 200, r.text
d = r.json(); rid = d["id"]
toks = {i["role"]: i["link"].split("invite=")[-1] for i in d["invitations"]}
pa = new_user(API, "parent", "Parent A", email=ea, invite=toks["a"])
pb = new_user(API, "parent", "Parent B", email=eb, invite=toks["b"])
for s, t in ((pa, toks["a"]), (pb, toks["b"])):
    assert s.post(f"{API}/joint/invitations/accept", json={"code": t}).json().get("ok")
fill(API, pa, rid, "alpha"); fill(API, pb, rid, "beta")
det = pro.get(f"{API}/joint/reports/{rid}").json()
print(json.dumps({"rid": rid, "pro": pro.email, "pa": ea, "pb": eb, "status": det["status"]}))
