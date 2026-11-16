"""UI setup for iter157: a completed case (non-example.com accounts) with the Legal Lens builder opened, for the statement-review UI."""
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("REACT_APP_BACKEND_URL", "https://align-report.preview.emergentagent.com")
from casekit import TEST_PASSWORD, fill, new_user  # noqa: E402

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
t = uuid.uuid4().hex[:6]
pro = new_user(API, "professional", "TEST Iter157 Pro", email=f"test_i157pro_{t}@qa-smoke-sacp.com")
ea, eb = f"test_i157pa_{t}@qa-smoke-sacp.com", f"test_i157pb_{t}@qa-smoke-sacp.com"
d = pro.post(f"{API}/joint/reports/professional", json={"subject": "education", "child_name": "TEST_Kid", "parent_a_name": "Parent A", "parent_a_email": ea, "parent_b_name": "Parent B", "parent_b_email": eb}).json()
toks = {i["role"]: i["link"].split("invite=")[-1] for i in d["invitations"]}
pa = new_user(API, "parent", "Parent A", email=ea, invite=toks["a"])
pb = new_user(API, "parent", "Parent B", email=eb, invite=toks["b"])
for s, tok in ((pa, toks["a"]), (pb, toks["b"])):
    assert s.post(f"{API}/joint/invitations/accept", json={"code": tok}).json().get("ok")
fill(API, pa, d["id"], "alpha")
fill(API, pb, d["id"], "beta")
assert pro.get(f"{API}/cases/{d['id']}/legal-report").status_code == 200
out = {"rid": d["id"], "pro": pro.email, "pa": ea, "pb": eb, "password": TEST_PASSWORD}
json.dump(out, open("/tmp/iter157_ui.json", "w"))
print(json.dumps(out))
