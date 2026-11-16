"""Iter-150: the two professional reports are ONE document — Legal Lens sections 1-11 + Professional Statement (Section 12).
Court packet = merged Professional Legal Report + Joint Alignment Report (no separate statement PDF)."""
import os
import uuid

import fitz
import pymongo
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")

from casekit import new_user, complete_both, ref_parents, court_case, finalize_lens

BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or "").rstrip("/")
API = f"{BASE_URL}/api"
STMT = {"role_basis": "Court-referred parenting facilitator.", "process_summary": "Both parents completed independent reflections.",
        "observations": "Parents align on schedule consistency; differ on communication channel.",
        "safety_considerations": "", "next_steps": "Two facilitated sessions.", "status": "ready"}


def _db():
    return pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _judge() -> requests.Session:
    s = requests.Session()
    e = f"t_i150j_{uuid.uuid4().hex[:8]}@example.com"
    r = s.post(f"{API}/auth/register", json={"name": "Judge 150", "email": e, "password": "testpass123", "role": "judge",
                                             "agreements_accepted": True, "organization": "285th District Court", "pro_role": "Judge"})
    assert r.status_code == 200, r.text
    _db().users.update_one({"email": e}, {"$set": {"approved": True}})
    return s


def _pages_text(pdf: bytes) -> str:
    return "\n".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))


@pytest.fixture(scope="module")
def flow():
    judge = _judge()
    pro = new_user(API, "professional", "Iter150 Pro")
    me = pro.get(f"{API}/auth/me").json()
    ref = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"],
        "cause_number": f"2026-CI-{uuid.uuid4().hex[:5]}", "child_initials": "E.T.",
        "parent_a_name": "Robin", "parent_a_email": f"t_pa_{uuid.uuid4().hex[:6]}@example.com",
        "parent_b_name": "Jamie", "parent_b_email": f"t_pb_{uuid.uuid4().hex[:6]}@example.com"}).json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    d = court_case(API, pro, ref).json()
    complete_both(API, pro, d["id"], d["invitations"])
    return {"judge": judge, "pro": pro, "rid": d["id"]}


def test_statement_part_rides_inside_lens_view(flow):
    pro, rid = flow["pro"], flow["rid"]
    assert pro.put(f"{API}/joint/reports/{rid}/professional-statement", json=STMT).status_code == 200
    v = pro.get(f"{API}/cases/{rid}/professional-report").json()
    assert v["statement"]["statement"]["role_basis"] == STMT["role_basis"]
    assert v["statement"]["statement"]["status"] == "ready"
    assert "attestation_text" in v["statement"]


def test_merged_pdf_contains_lens_and_statement(flow):
    pro, rid = flow["pro"], flow["rid"]
    finalize_lens(API, pro, rid)
    r = pro.get(f"{API}/cases/{rid}/professional-report/pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    text = _pages_text(r.content)
    assert "Concise Court Summary" in text and "Professional Statement" in text
    assert "Two facilitated sessions." in text and "Professional Certification" in text
    # legacy statement URL now serves the same merged document
    r2 = pro.get(f"{API}/joint/reports/{rid}/professional-statement.pdf")
    assert r2.status_code == 200 and "Two facilitated sessions." in _pages_text(r2.content)
    assert "professional-legal-report" in r2.headers.get("content-disposition", "")


def test_submit_builds_single_professional_document(flow):
    judge, pro, rid = flow["judge"], flow["pro"], flow["rid"]
    sub = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
    assert sub.status_code == 200, sub.text
    s = sub.json()["submission"]
    assert s["legal_report_included"] is True and len(s["legal_sha256"]) == 64
    assert s["statement_sha256"] == s["legal_sha256"]  # one professional document
    pk = judge.get(f"{API}/court-dashboard/packets/{s['packet_id']}/pdf")
    assert pk.status_code == 200, pk.text
    text = _pages_text(pk.content)
    assert "Two facilitated sessions." in text and "Joint Alignment Report" in text
    assert text.count("Professional Certification") == 1  # statement is not duplicated as a separate PDF
    act = pro.get(f"{API}/joint/reports/{rid}/activity").json()
    assert any("Submitted Professional Legal Report + Joint Report" in e["action"] for e in act["lifecycle"])


def test_parent_cannot_pull_merged_pdf(flow):
    rid = flow["rid"]
    anon = requests.get(f"{API}/cases/{rid}/professional-report/pdf")
    assert anon.status_code in (401, 403)
