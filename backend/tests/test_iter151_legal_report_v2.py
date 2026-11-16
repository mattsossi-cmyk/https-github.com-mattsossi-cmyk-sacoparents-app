"""Iter-151: Legal Lens Report (Parts 1 / 2 / 3) replaces the 12-section report.
Part 1 + Part 2 drafted from the parents' answers; Part 3 by the professional; finalize locks a snapshot; court packet carries the v2 PDF."""
import os
import uuid

import pymupdf
import pymongo
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")

from casekit import new_user, complete_both, ref_parents, court_case, finalize_lens

BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "").rstrip("/")
API = f"{BASE_URL}/api"


def _db():
    return pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _judge() -> requests.Session:
    s = requests.Session()
    e = f"t_i151j_{uuid.uuid4().hex[:8]}@example.com"
    r = s.post(f"{API}/auth/register", json={"name": "Judge 151", "email": e, "password": "testpass123", "role": "judge",
                                             "agreements_accepted": True, "organization": "285th District Court", "pro_role": "Judge"})
    assert r.status_code == 200, r.text
    _db().users.update_one({"email": e}, {"$set": {"approved": True}})
    return s


def _text(pdf: bytes) -> str:
    return "\n".join(p.get_text() for p in pymupdf.open(stream=pdf, filetype="pdf"))


@pytest.fixture(scope="module")
def flow():
    judge = _judge()
    pro = new_user(API, "professional", "Iter151 Pro")
    me = pro.get(f"{API}/auth/me").json()
    ref = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"],
        "cause_number": f"2026-CI-{uuid.uuid4().hex[:5]}", "child_initials": "E.T.",
        "parent_a_name": "Robin", "parent_a_email": f"t_pa_{uuid.uuid4().hex[:6]}@example.com",
        "parent_b_name": "Jamie", "parent_b_email": f"t_pb_{uuid.uuid4().hex[:6]}@example.com"}).json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    d = court_case(API, pro, ref).json()
    complete_both(API, pro, d["id"], d["invitations"])
    return {"judge": judge, "pro": pro, "rid": d["id"], "ref": ref}


def _act(pro, rid, body):
    return pro.post(f"{API}/cases/{rid}/legal-report/action", json=body)


def test_view_drafts_parts_1_and_2_from_answers(flow):
    pro, rid = flow["pro"], flow["rid"]
    v = pro.get(f"{API}/cases/{rid}/legal-report")
    assert v.status_code == 200, v.text
    v = v.json()
    assert v["format"] == "lens_v2" and v["status"] == "draft" and v["version"] == 1
    assert len(v["topics"]) == 6
    p1 = v["report"]["part1"]
    assert p1["a"][v["topics"][0]["key"]][0]["answer"] and p1["a"][v["topics"][0]["key"]][0]["source"]["label"].endswith("assessment")
    rows = v["report"]["part2"]
    assert len(rows) == 6 and all(r["draft"] is True and r["category"] in ("aligned", "partly_aligned", "different", "one_parent", "neither") for r in rows.values())
    assert any("Report information" in p for p in v["finalizeProblems"]) and any("Part 2" in p for p in v["finalizeProblems"])
    assert "safety" in v["report"] and isinstance(v["report"]["safety"], list)


def test_finalize_blocked_until_rows_approved_and_part3(flow):
    pro, rid = flow["pro"], flow["rid"]
    r = _act(pro, rid, {"action": "finalize", "confirm": True, "name": "QA Pro"})
    assert r.status_code == 400 and "Part 2" in r.text
    # category override without a reason is rejected
    key = pro.get(f"{API}/cases/{rid}/legal-report").json()["topics"][0]["key"]
    row = pro.get(f"{API}/cases/{rid}/legal-report").json()["report"]["part2"][key]
    other = next(c for c in ("aligned", "different") if c != row["category_auto"])
    assert _act(pro, rid, {"action": "set_category", "topic": key, "category": other, "reason": ""}).status_code == 400
    ok = _act(pro, rid, {"action": "set_category", "topic": key, "category": other, "reason": "Checked against both answers."})
    assert ok.status_code == 200 and ok.json()["report"]["part2"][key]["override_reason"] == "Checked against both answers."
    # custody wording in Part 3 is blocked at finalize
    _act(pro, rid, {"action": "set_part3", "part3": {"observations": "x", "conclusions": "Mother should be awarded sole custody."}})
    for t in pro.get(f"{API}/cases/{rid}/legal-report").json()["topics"]:
        _act(pro, rid, {"action": "approve_row", "topic": t["key"]})
    _act(pro, rid, {"action": "set_info", "info": {"case_name": "ITIO E.T.", "court": "285th", "professional_name": "QA Pro", "role": "mediator", "appointment": "Appointed.", "scope": "Scope."}})
    r = _act(pro, rid, {"action": "finalize", "confirm": True, "name": "QA Pro"})
    assert r.status_code == 400 and "custody" in r.text.lower()


def test_finalize_locks_snapshot_and_bridges_statement(flow):
    pro, rid = flow["pro"], flow["rid"]
    v = finalize_lens(API, pro, rid, "QA Pro 151")
    assert v["status"] == "final" and v["report"]["attestation"]["name"] == "QA Pro 151"
    assert v["finalizeProblems"] == []
    # locked: edits are refused
    assert _act(pro, rid, {"action": "set_part3", "part3": {"observations": "late edit"}}).status_code == 409
    # court workflow sees Part 3 as the ready professional statement
    st = pro.get(f"{API}/joint/reports/{rid}/professional-statement").json()["statement"]
    assert st["status"] == "ready" and st["source"] == "lens_v2" and "method" in st["alignment_summary"].lower()
    # legacy 12-section PUT is refused for v2 docs
    assert pro.put(f"{API}/cases/{rid}/professional-report", json={"fields": {"joint_rating": 5}}).status_code == 409


def test_pdf_has_three_parts_and_no_safety_section(flow):
    pro, rid = flow["pro"], flow["rid"]
    r = pro.get(f"{API}/cases/{rid}/legal-report/pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    t = _text(r.content)
    for s in ("How to read this report", "Report information", "Sources and completion", "Part 1: Parental Statements", "Part 2: Assessment Comparison", "Part 3: Professional Findings", "Limitations and attestation", "Signed electronically by QA Pro 151"):
        assert s in t, s
    assert "Safety and protective concerns (professional only)" not in t
    assert "Parent A" in t and "Mother" not in t
    # legacy statement URL serves the same v2 document
    r2 = pro.get(f"{API}/joint/reports/{rid}/professional-statement.pdf")
    assert r2.status_code == 200 and "Part 3: Professional Findings" in _text(r2.content)


def test_submit_to_court_uses_v2_pdf_and_summary(flow):
    judge, pro, rid = flow["judge"], flow["pro"], flow["rid"]
    sub = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
    assert sub.status_code == 200, sub.text
    s = sub.json()["submission"]
    assert s["legal_report_included"] is True and len(s["legal_sha256"]) == 64
    pk = judge.get(f"{API}/court-dashboard/cases/{flow['ref']['id']}")
    assert pk.status_code == 200, pk.text
    summ = pk.json()["statement"]["legal_summary"]
    assert summ["format"] == "lens_v2" and summ["counts"] and "method" in summ["conclusions"].lower()
    pdf = judge.get(f"{API}/court-dashboard/packets/{s['packet_id']}/pdf")
    assert pdf.status_code == 200 and "Part 3: Professional Findings" in _text(pdf.content) and "Joint" in _text(pdf.content)


def test_new_version_reopens_draft(flow):
    pro, rid = flow["pro"], flow["rid"]
    v = _act(pro, rid, {"action": "new_version"})
    assert v.status_code == 200, v.text
    v = v.json()
    assert v["status"] == "draft" and v["version"] == 2 and v["versions"][0]["version"] == 1
    assert all(row["draft"] for row in v["report"]["part2"].values()), "new version must re-open every Part 2 row"
    assert pro.get(f"{API}/joint/reports/{rid}/professional-statement").json()["statement"]["status"] == "draft"


def test_access_is_relationship_scoped(flow):
    rid = flow["rid"]
    assert requests.get(f"{API}/cases/{rid}/legal-report").status_code in (401, 403)
    other = new_user(API, "professional", "Other Pro 151")
    assert other.get(f"{API}/cases/{rid}/legal-report").status_code in (403, 404)
    assert other.get(f"{API}/cases/{rid}/legal-report/pdf").status_code in (403, 404)


def test_public_sample_report():
    r = requests.get(f"{API}/joint/sample-legal-report")
    assert r.status_code == 200 and r.json()["sample"] is True and len(r.json()["topics"]) == 6
    pdf = requests.get(f"{API}/joint/sample-legal-report/pdf")
    assert pdf.status_code == 200 and "Part 2: Assessment Comparison" in _text(pdf.content)
