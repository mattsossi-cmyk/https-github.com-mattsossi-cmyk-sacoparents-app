"""Iter-152 UI setup: fresh @qa-smoke-sacp.com judge + pro, court-referred completed case (v2 editor flow),
plus a second pro case finalized in the OLD (legacy) format. Writes /tmp/iter152.json."""
import json
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
from casekit import new_user, complete_both, court_case, new_case, CaseSpec, fill  # noqa: E402

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
D = "qa-smoke-sacp.com"
u = uuid.uuid4().hex[:6]
pw = "testpass123"

judge_email = f"i152.judge.{u}@{D}"
judge = new_user(API, "judge", "Judge I152", email=judge_email)
pro_email = f"i152.pro.{u}@{D}"
pro = new_user(API, "professional", "Iter152 Pro", email=pro_email)
me = pro.get(f"{API}/auth/me").json()
ref = judge.post(f"{API}/court-dashboard/referrals", json={"professional_id": me["id"],
    "cause_number": f"2026-CI-I152{u[:3]}", "child_initials": "E.T.",
    "parent_a_name": "Robin", "parent_a_email": f"i152.pa.{u}@{D}",
    "parent_b_name": "Jamie", "parent_b_email": f"i152.pb.{u}@{D}"})
assert ref.status_code == 200, ref.text
ref = ref.json()
assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
d = court_case(API, pro, ref).json()
complete_both(API, pro, d["id"], d["invitations"])

# Legacy: a separate pro-created completed case finalized via the OLD endpoint
lp = new_user(API, "professional", "Legacy Pro", email=f"i152.lpro.{u}@{D}")
r = lp.post(f"{API}/joint/reports/professional", json={"subject": "education", "custom_subject": "", "child_name": "TEST_Kid",
    "parent_a_name": "Parent A", "parent_a_email": f"i152.lpa.{u}@{D}", "parent_b_name": "Parent B", "parent_b_email": f"i152.lpb.{u}@{D}"})
assert r.status_code == 200, r.text
ld = r.json()
lrid = ld["id"]
complete_both(API, lp, lrid, ld["invitations"])
g = lp.get(f"{API}/cases/{lrid}/professional-report")
assert g.status_code == 200, g.text
p1 = lp.put(f"{API}/cases/{lrid}/professional-report", json={"fields": {"parent_a_rating": 5, "parent_b_rating": 7, "joint_rating": 6,
    "parent_a_growth": "Use BIFF messages.", "parent_b_growth": "Arrive on time.", "conflict_pathway": "mediation"}})
assert p1.status_code == 200, p1.text
p2 = lp.put(f"{API}/cases/{lrid}/professional-report", json={"fields": {"signature_name": "Legacy Pro", "professional_title": "Mediator",
    "professional_summary": "Neutral facilitation observations."}, "status": "final"})
assert p2.status_code == 200, p2.text
lv = lp.get(f"{API}/cases/{lrid}/legal-report").json()
out = {"judge": judge_email, "pro": pro_email, "pw": pw, "rid": d["id"], "ref_id": ref["id"],
       "legacy_pro": lp.email, "legacy_rid": lrid, "legacy_view": {"legacy": lv.get("legacy"), "status": lv.get("status")}}
json.dump(out, open("/tmp/iter152.json", "w"), indent=1)
print(json.dumps(out, indent=1))
