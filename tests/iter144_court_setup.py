# Setup for iter144: court-referred case -> lens_v3 finalized -> submitted to court (qa domain accounts)
import json, sys, uuid
sys.path.insert(0, "/app/backend/tests")
from casekit import new_user, court_case, complete_both, finalize_lens

API = "https://align-report.preview.emergentagent.com/api"
tag = uuid.uuid4().hex[:6]; dom = "qa-iter144.com"
pro = new_user(API, "professional", "TEST CourtPro144", email=f"cpro_{tag}@{dom}")
judge = new_user(API, "judge", "TEST Judge144", email=f"judge_{tag}@{dom}")
me = pro.get(f"{API}/auth/me").json()
r = judge.post(f"{API}/court-dashboard/referrals", json={"parent_a_name": "Ann Test", "parent_a_email": f"cpa_{tag}@{dom}",
    "parent_b_name": "Ben Test", "parent_b_email": f"cpb_{tag}@{dom}", "professional_id": me["id"],
    "cause_number": f"2026-CI-Q{tag[:4]}", "requested_reports": ["education"]})
assert r.status_code == 200, r.text
ref = r.json()
pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").raise_for_status()
case = court_case(API, pro, ref).json(); rid = case["id"]
pa, pb = complete_both(API, pro, rid, case["invitations"])
v = finalize_lens(API, pro, rid, "TEST CourtPro144")
print("final status:", v.get("status"))
s = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
print("submit:", s.status_code, s.text[:300])
print(json.dumps({"rid": rid, "ref_id": ref["id"], "pro": pro.email, "judge": judge.email}))
