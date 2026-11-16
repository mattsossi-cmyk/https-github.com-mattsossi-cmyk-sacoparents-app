"""Iter-154: Packet preview (draft-safe, records nothing), topic comparison 'cat' fields, public sample Exhibit A.
Uses the cases created by tests/setup_iter154_ui.py (/tmp/iter154.json); skips if absent."""
import json
import os

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
API = f"{BASE_URL}/api"
CATS = ("aligned", "partly_aligned", "different", "one_parent", "neither")


@pytest.fixture(scope="module")
def cfg():
    if not os.path.exists("/tmp/iter154.json"):
        pytest.skip("run tests/setup_iter154_ui.py first")
    return json.load(open("/tmp/iter154.json"))


def _login(email, pw="testpass123"):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return s


@pytest.fixture(scope="module")
def pro(cfg):
    return _login(cfg["pro"])


# Packet preview on a DRAFT Legal Lens
def test_preview_on_draft_records_nothing(cfg, pro):
    rid = cfg["draft"]["rid"]
    before = pro.get(f"{API}/cases/{rid}/legal-report").json()
    assert before["status"] == "draft"
    r = pro.post(f"{API}/joint/reports/{rid}/court-packet-preview", json={"packet_mode": None})
    assert r.status_code == 200, r.text[:300]
    assert r.headers["content-type"].startswith("application/pdf") and r.content[:4] == b"%PDF"
    assert r.headers.get("X-Packet-Preview") == "1"
    after = pro.get(f"{API}/cases/{rid}/legal-report").json()
    assert after["status"] == "draft"
    assert after.get("version") == before.get("version")
    case = pro.get(f"{API}/joint/reports/{rid}").json()
    assert not case.get("court_submissions")


def test_preview_flag_does_not_bypass_submit(cfg, pro):
    rid = cfg["draft"]["rid"]
    r = pro.post(f"{API}/joint/reports/{rid}/submit-to-court", json={"attest": True, "preview": True})
    assert r.status_code == 400, r.text
    assert pro.get(f"{API}/cases/{rid}/legal-report").json()["status"] == "draft"


def test_preview_parent_forbidden(cfg):
    pa = _login(cfg["draft"]["pa"])
    r = pa.post(f"{API}/joint/reports/{cfg['draft']['rid']}/court-packet-preview", json={"packet_mode": None})
    assert r.status_code in (401, 403), r.status_code


def test_preview_unauthenticated(cfg):
    r = requests.post(f"{API}/joint/reports/{cfg['draft']['rid']}/court-packet-preview", json={})
    assert r.status_code in (401, 403)


# Packet preview on a FINAL report keeps status 'final'
def test_preview_on_final_keeps_final(cfg, pro):
    rid = cfg["released"]["rid"]
    assert pro.get(f"{API}/cases/{rid}/legal-report").json()["status"] == "final"
    r = pro.post(f"{API}/joint/reports/{rid}/court-packet-preview", json={"packet_mode": None})
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert pro.get(f"{API}/cases/{rid}/legal-report").json()["status"] == "final"
    assert not pro.get(f"{API}/joint/reports/{rid}").json().get("court_submissions")


# Topic comparison 'cat' in detailed record Part 2
def test_legal_record_part2_has_cat(cfg, pro):
    rid = cfg["released"]["rid"]
    rec = pro.get(f"{API}/joint/reports/{rid}/legal-record")
    assert rec.status_code == 200, rec.text
    rows = rec.json()["part2"]
    assert rows
    for t in rows:
        assert t["cat"] in CATS, t
        assert isinstance(t.get("category"), str) and t["category"]


def test_parent_sees_record_after_release(cfg):
    pa = _login(cfg["released"]["pa"])
    rec = pa.get(f"{API}/joint/reports/{cfg['released']['rid']}/legal-record")
    assert rec.status_code == 200, rec.text
    assert all(t["cat"] in CATS for t in rec.json()["part2"])


def test_parent_record_blocked_on_draft(cfg):
    pa = _login(cfg["draft"]["pa"])
    rec = pa.get(f"{API}/joint/reports/{cfg['draft']['rid']}/legal-record")
    assert rec.status_code in (200, 403, 404), rec.status_code
    if rec.status_code == 200:
        assert rec.json() == {"available": False}


# Judge packet view: legal_summary.topics carry 'cat'
def test_judge_packet_topics_have_cat(cfg):
    judge = _login(cfg["judge"])
    v = judge.get(f"{API}/court-dashboard/cases/{cfg['submitted']['ref_id']}")
    assert v.status_code == 200, v.text
    d = v.json()
    st = d.get("statement") or {}
    topics = (st.get("legal_summary") or {}).get("topics") or []
    assert topics, list(st.keys())
    assert all(t.get("cat") in CATS for t in topics), topics[:2]
    assert {t["cat"] for t in topics} >= {"aligned", "partly_aligned", "different", "one_parent"}
    assert (st.get("legal_summary") or {}).get("format") == "lens_v3"
    pro = _login(cfg["pro"])
    assert pro.get(f"{API}/cases/{cfg['submitted']['rid']}/legal-report").json()["status"] == "submitted_to_court"


# Public sample Exhibit A
def test_sample_exhibit_a_public():
    r = requests.get(f"{API}/joint/sample-exhibit-a/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf") and r.content[:4] == b"%PDF"
    r2 = requests.get(f"{API}/joint/sample-exhibit-a/pdf?inline=1")
    assert r2.status_code == 200 and "inline" in r2.headers.get("content-disposition", "")
