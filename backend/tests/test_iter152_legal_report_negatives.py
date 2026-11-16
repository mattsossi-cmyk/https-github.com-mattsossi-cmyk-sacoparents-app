"""Iter-152: Legal Lens Report v2 API negatives + access control + legacy lock."""
import os
import uuid

import pymupdf
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
from casekit import completed_case, finalize_lens, run_backend_async  # noqa: E402

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _text(pdf: bytes) -> str:
    return "\n".join(p.get_text() for p in pymupdf.open(stream=pdf, filetype="pdf"))


@pytest.fixture(scope="module")
def flow():
    pro, pa, pb, d, detail = completed_case(API)
    rid = d["id"]
    v = pro.get(f"{API}/cases/{rid}/legal-report")
    assert v.status_code == 200, v.text
    return {"pro": pro, "pa": pa, "rid": rid, "view": v.json()}


def _act(s, rid, body):
    return s.post(f"{API}/cases/{rid}/legal-report/action", json=body)


# Action validation on a draft
def test_unknown_action_400(flow):
    assert _act(flow["pro"], flow["rid"], {"action": "nope"}).status_code in (400, 422)


def test_set_category_non_auto_empty_reason_400(flow):
    key = flow["view"]["topics"][0]["key"]
    auto = flow["view"]["report"]["part2"][key]["category_auto"]
    other = next(c for c in ("aligned", "different", "partly_aligned") if c != auto)
    r = _act(flow["pro"], flow["rid"], {"action": "set_category", "topic": key, "category": other, "reason": "  "})
    assert r.status_code == 400 and "reason" in r.text.lower()
    g = flow["pro"].get(f"{API}/cases/{flow['rid']}/legal-report").json()["report"]["part2"][key]
    assert g["category"] == auto and g["draft"] is True


def test_finalize_confirm_false_400(flow):
    r = _act(flow["pro"], flow["rid"], {"action": "finalize", "confirm": False, "name": "X"})
    assert r.status_code == 400


def test_unknown_topic_400(flow):
    assert _act(flow["pro"], flow["rid"], {"action": "approve_row", "topic": "bogus"}).status_code == 400


def test_bad_role_400(flow):
    assert _act(flow["pro"], flow["rid"], {"action": "set_info", "info": {"role": "wizard"}}).status_code == 400


# Access control
def test_anonymous_401(flow):
    assert requests.get(f"{API}/cases/{flow['rid']}/legal-report").status_code in (401, 403)
    assert requests.post(f"{API}/cases/{flow['rid']}/legal-report/action", json={"action": "approve_row"}).status_code in (401, 403)


def test_parent_403(flow):
    pa = flow["pa"]
    assert pa.get(f"{API}/cases/{flow['rid']}/legal-report").status_code in (403, 404)
    assert _act(pa, flow["rid"], {"action": "set_part3", "part3": {"observations": "x"}}).status_code in (403, 404)
    assert pa.get(f"{API}/cases/{flow['rid']}/legal-report/pdf").status_code in (403, 404)


def test_other_pro_denied(flow):
    from casekit import new_user
    o = new_user(API, "professional", "Other")
    assert o.get(f"{API}/cases/{flow['rid']}/legal-report").status_code in (403, 404)
    assert _act(o, flow["rid"], {"action": "approve_row", "topic": flow["view"]["topics"][0]["key"]}).status_code in (403, 404)


# Final lock + legacy endpoints
def test_final_locks_all_edits_409(flow):
    pro, rid = flow["pro"], flow["rid"]
    finalize_lens(API, pro, rid, "QA Neg Pro")
    key = flow["view"]["topics"][0]["key"]
    for body in ({"action": "set_info", "info": {"court": "x"}}, {"action": "approve_row", "topic": key},
                 {"action": "set_category", "topic": key, "category": "aligned", "reason": "r"},
                 {"action": "set_part3", "part3": {"observations": "y"}}, {"action": "finalize", "confirm": True, "name": "Z"}):
        r = _act(pro, rid, body)
        assert r.status_code == 409, (body, r.status_code, r.text)
    assert pro.put(f"{API}/cases/{rid}/professional-report", json={"fields": {"joint_rating": 5}}).status_code == 409


def test_legacy_statement_url_serves_v2(flow):
    r = flow["pro"].get(f"{API}/joint/reports/{flow['rid']}/professional-statement.pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    t = _text(r.content)
    assert "Part 3: Professional Findings" in t and "Signed electronically by QA Neg Pro" in t
    assert "Safety and protective concerns (professional only)" not in t


def test_sample_endpoints_public():
    for p in ("/joint/sample-legal-report/pdf", "/joint/sample-legal-lens/pdf"):
        r = requests.get(API + p)
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf"), p
        assert "Part 2: Assessment Comparison" in _text(r.content)


def test_legacy_final_report_archived_and_downloadable():
    """A report finalized in the old 12-section format stays locked: GET v2 -> 409, new_version archives it, legacy.pdf serves v1."""
    pro, _pa, _pb, d, _ = completed_case(API)
    rid = d["id"]
    run_backend_async(f"""
from core import db
await db.professional_reports.delete_one({{"case_id": "{rid}"}})
await db.professional_reports.insert_one({{"id": "legacy-{rid}", "case_id": "{rid}", "status": "final", "version": 1, "versions": [],
    "fields": {{"joint_rating": 6, "a_rating": 7, "b_rating": 5, "summary": "Legacy summary text."}},
    "attestation": {{"name": "Old Pro", "signed_at": "2026-01-01T00:00:00+00:00"}}, "finalized_at": "2026-01-01T00:00:00+00:00",
    "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}})
""")
    r = pro.get(f"{API}/cases/{rid}/legal-report")
    assert r.status_code == 200 and r.json()["legacy"] is True and r.json()["status"] == "final"
    assert pro.get(f"{API}/cases/{rid}/legal-report/pdf").status_code == 409
    old = pro.get(f"{API}/cases/{rid}/legal-report/legacy.pdf")
    assert old.status_code == 200 and old.content[:4] == b"%PDF"
    v = _act(pro, rid, {"action": "new_version"})
    assert v.status_code == 200, v.text
    v = v.json()
    assert v["version"] == 2 and v["status"] == "draft" and v["versions"][0]["legacy"] is True
    arch = run_backend_async(f'from core import db\nprint(json.dumps(await db.professional_reports_archive.count_documents({{"case_id": "{rid}"}})))')
    assert arch.strip().endswith("1"), arch
    again = pro.get(f"{API}/cases/{rid}/legal-report/legacy.pdf")
    assert again.status_code == 200 and again.content[:4] == b"%PDF"
    assert _act(pro, rid, {"action": "new_version"}).status_code == 400
