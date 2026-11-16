"""Iter-154 UI setup: fresh @qa-smoke-sacp.com judge + pro with three court-referred completed cases:
draft (Legal Lens still draft), released (finalized -> parents see released card), submitted (finalized + submitted to court).
Writes /tmp/iter154.json."""
import json
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
from casekit import new_user, complete_both, court_case, finalize_lens  # noqa: E402

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
D = "qa-smoke-sacp.com"
u = uuid.uuid4().hex[:6]
STMT = {"role_basis": "Court-referred parenting facilitator.", "process_summary": "Both parents completed independent reflections.",
        "observations": "Parents align on schedule consistency; differ on communication channel.", "safety_considerations": "", "next_steps": "Two facilitated sessions."}

judge_email = f"i154.judge.{u}@{D}"
judge = new_user(API, "judge", "Judge I154", email=judge_email)
pro_email = f"i154.pro.{u}@{D}"
pro = new_user(API, "professional", "Iter154 Pro", email=pro_email)
me = pro.get(f"{API}/auth/me").json()


CATSEQ = ["aligned", "partly_aligned", "different", "one_parent", "aligned", "different"]


def vary(rid: str) -> None:
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    for r, cat in zip(v["rows"], CATSEQ):
        a = pro.post(f"{API}/cases/{rid}/legal-report/action", json={"action": "set_row", "key": r["key"], "category": cat})
        assert a.status_code == 200, a.text


def make(tag: str) -> dict:
    ref = judge.post(f"{API}/court-dashboard/referrals", json={"professional_id": me["id"], "cause_number": f"2026-CI-I154{tag}{u[:3]}", "child_initials": "E.T.", "requested_reports": ["co_parenting"],
                                                               "parent_a_name": "Robin", "parent_a_email": f"i154.{tag}pa.{u}@{D}",
                                                               "parent_b_name": "Jamie", "parent_b_email": f"i154.{tag}pb.{u}@{D}"})
    assert ref.status_code == 200, ref.text
    ref = ref.json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    d = court_case(API, pro, ref).json()
    complete_both(API, pro, d["id"], d["invitations"])
    ok = pro.put(f"{API}/joint/reports/{d['id']}/professional-statement", json={**STMT, "status": "ready"})
    assert ok.status_code == 200, ok.text
    return {"rid": d["id"], "ref_id": ref["id"], "pa": f"i154.{tag}pa.{u}@{D}", "pb": f"i154.{tag}pb.{u}@{D}"}


draft = make("d")
pro.get(f"{API}/cases/{draft['rid']}/legal-report")  # create the v3 draft
released = make("r")
vary(released["rid"])
finalize_lens(API, pro, released["rid"])
sub = make("s")
vary(sub["rid"])
finalize_lens(API, pro, sub["rid"])
s = pro.post(f"{API}/joint/reports/{sub['rid']}/submit-to-court", json={"attest": True})
assert s.status_code == 200, s.text
sub["packet_id"] = s.json()["submission"].get("id") or s.json()["submission"].get("packet_id")
out = {"judge": judge_email, "pro": pro_email, "pw": "testpass123", "draft": draft, "released": released, "submitted": sub}
json.dump(out, open("/tmp/iter154.json", "w"), indent=1)
print(json.dumps(out, indent=1))
