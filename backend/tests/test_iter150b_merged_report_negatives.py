"""Iter-150b: merged Professional Legal Report — view shape, legacy PDF 400, submit prerequisites, authorization negatives."""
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

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE_URL}/api"
STMT = {"role_basis": "Court-referred facilitator.", "process_summary": "Both parents completed reflections.",
        "observations": "Parents align on schedule.", "safety_considerations": "", "next_steps": "TEST_NEXT_150B three facilitated sessions."}


def _db():
    return pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _judge() -> requests.Session:
    s = requests.Session()
    e = f"t_i150bj_{uuid.uuid4().hex[:8]}@example.com"
    r = s.post(f"{API}/auth/register", json={"name": "Judge 150b", "email": e, "password": "testpass123", "role": "judge",
                                             "agreements_accepted": True, "organization": "285th District Court", "pro_role": "Judge"})
    assert r.status_code == 200, r.text
    _db().users.update_one({"email": e}, {"$set": {"approved": True}})
    return s


def _text(pdf: bytes) -> str:
    return "\n".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))


@pytest.fixture(scope="class")
def flow():
    judge = _judge()
    pro = new_user(API, "professional", "Iter150b Pro")
    me = pro.get(f"{API}/auth/me").json()
    ref = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"],
                     "cause_number": f"2026-CI-{uuid.uuid4().hex[:5]}", "child_initials": "Q.T."}).json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    d = court_case(API, pro, ref).json()
    pa, pb = complete_both(API, pro, d["id"], d["invitations"])
    return {"judge": judge, "pro": pro, "pa": pa, "rid": d["id"]}


class TestMergedReportNegatives:
    def test_legacy_pdf_400_before_lens_opened(self, flow):
        r = flow["pro"].get(f"{API}/joint/reports/{flow['rid']}/professional-statement.pdf")
        assert r.status_code == 400, r.text
        assert "Professional Legal Report" in r.json()["detail"]

    def test_submit_blocked_statement_not_ready(self, flow):
        pro, rid = flow["pro"], flow["rid"]
        finalize_lens(API, pro, rid)
        r = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
        assert r.status_code == 400, r.text
        assert "Professional Statement" in r.json()["detail"]

    def test_view_has_statement_object(self, flow):
        pro, rid = flow["pro"], flow["rid"]
        v = pro.get(f"{API}/cases/{rid}/professional-report").json()
        assert "statement" in v and v["statement"] is None  # by design: None until a statement field is written
        assert pro.put(f"{API}/joint/reports/{rid}/professional-statement", json={**STMT, "status": "draft"}).status_code == 200
        v = pro.get(f"{API}/cases/{rid}/professional-report").json()
        for k in ("statement", "findings", "attestation_text", "level_history"):
            assert k in v["statement"], k
        assert v["statement"]["statement"]["next_steps"] == STMT["next_steps"]

    def test_custody_recommendation_rejected(self, flow):
        r = flow["pro"].put(f"{API}/joint/reports/{flow['rid']}/professional-statement",
                            json={**STMT, "next_steps": "Mother should be awarded sole custody.", "status": "ready"})
        assert r.status_code == 400 and "custody" in r.json()["detail"].lower()

    def test_submit_blocked_lens_not_final(self, flow):
        pro, rid = flow["pro"], flow["rid"]
        assert pro.put(f"{API}/joint/reports/{rid}/professional-statement", json={**STMT, "status": "ready"}).status_code == 200
        _db().professional_reports.update_one({"case_id": rid}, {"$set": {"status": "draft"}})
        r = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
        assert r.status_code == 400, r.text
        assert "finaliz" in r.json()["detail"].lower() and "Professional Legal Report" in r.json()["detail"]
        _db().professional_reports.update_one({"case_id": rid}, {"$set": {"status": "final"}})

    def test_merged_pdf_single_certification(self, flow):
        r = flow["pro"].get(f"{API}/cases/{flow['rid']}/professional-report/pdf")
        assert r.status_code == 200 and r.content[:4] == b"%PDF"
        t = _text(r.content)
        assert "Concise Court Summary" in t and "Professional Statement" in t and "TEST_NEXT_150B" in t
        assert t.count("Professional Certification") == 1
        r2 = flow["pro"].get(f"{API}/joint/reports/{flow['rid']}/professional-statement.pdf")
        assert r2.status_code == 200 and 'professional-legal-report-' in r2.headers["content-disposition"]

    def test_anonymous_parent_and_other_pro_denied(self, flow):
        rid = flow["rid"]
        for path in (f"/cases/{rid}/professional-report", f"/cases/{rid}/professional-report/pdf", f"/joint/reports/{rid}/professional-statement.pdf"):
            assert requests.get(f"{API}{path}").status_code in (401, 403), path
            assert flow["pa"].get(f"{API}{path}").status_code in (403, 404), path
            other = new_user(API, "professional", "Other Pro")
            assert other.get(f"{API}{path}").status_code in (403, 404), path

    def test_submit_success_single_document(self, flow):
        pro, rid, judge = flow["pro"], flow["rid"], flow["judge"]
        r = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True})
        assert r.status_code == 200, r.text
        s = r.json()["submission"]
        assert s["legal_report_included"] is True and s["statement_sha256"] == s["legal_sha256"]
        lst = judge.get(f"{API}/court-dashboard/packets").json()
        items = lst if isinstance(lst, list) else lst.get("packets", lst.get("items", []))
        assert any(p.get("id") == s["packet_id"] for p in items)
        lr = judge.get(f"{API}/court-dashboard/packets/{s['packet_id']}/legal-report.pdf")
        assert lr.status_code == 200 and lr.content[:4] == b"%PDF"
