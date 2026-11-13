"""Iter132 spot checks: judge walkthrough video asset + stats, court code sign-in errors, admin court domains, referral token privacy."""
import os
import sys
import uuid

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
ADMIN = ("qa.admin.preview@bsossi.com", "QaAdmin2026!")
JUDGE = ("judge.ui.preview@sacoparentsalign.com", "testpass123")


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw}, timeout=15)
    assert r.status_code == 200, r.text
    return s


# Video asset + stats
def test_video_assets_served():
    r = requests.get(f"{BASE}/judge-walkthrough.mp4", stream=True, timeout=20)
    assert r.status_code == 200 and r.headers["content-type"].startswith("video/mp4")
    r = requests.get(f"{BASE}/judge-walkthrough-poster.jpg", timeout=20)
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")


def test_video_event_and_admin_stats():
    r = requests.post(f"{API}/video-stats/event", json={"video": "judge-walkthrough", "page": "court-dashboard", "event": "play"}, timeout=10)
    assert r.status_code == 200 and r.json().get("ok") is True
    admin = _login(*ADMIN)
    st = admin.get(f"{API}/video-stats", timeout=10)
    assert st.status_code == 200
    assert "court-dashboard" in st.text


# Court code sign-in errors
def test_code_request_unknown_domain_and_professional_rejected():
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"x_{uuid.uuid4().hex[:6]}@nowhere.example.org"}, timeout=10).status_code == 403
    pro = new_user(API, "professional", "TEST_Spot Pro")
    assert requests.post(f"{API}/auth/court/code/request", json={"email": pro.email}, timeout=10).status_code == 403


def test_admin_rejects_public_domain():
    admin = _login(*ADMIN)
    assert admin.post(f"{API}/admin/court-domains", json={"domain": "gmail.com"}, timeout=10).status_code == 400


# Password login regression for judge
def test_judge_password_login_and_referrals_have_no_tokens():
    j = _login(*JUDGE)
    me = j.get(f"{API}/auth/me").json()
    assert me["role"] == "judge" and me["approved"] is True
    r = j.get(f"{API}/court-dashboard/referrals", timeout=15)
    assert r.status_code == 200
    toks = [i["token"] for i in MONGO.invitations.find({"report_id": {"$in": [x.get("case_id") for x in r.json() if x.get("case_id")]}}, {"token": 1}) if i.get("token")]
    assert all(t not in r.text for t in toks)
    assert '"token"' not in r.text


# Domain removal (UI-removed testcourt-74246b.example.org): new addresses blocked, existing code-created account keeps access
def test_removed_domain_blocks_new_but_existing_allowed():
    dom = "testcourt-74246b.example.org"
    if not MONGO.users.find_one({"email": f"judge.uiflow1@{dom}"}):
        import pytest
        pytest.skip("UI-created judge not present")
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"new_{uuid.uuid4().hex[:4]}@{dom}"}, timeout=10).status_code == 403
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"judge.uiflow1@{dom}"}, timeout=10).status_code in (200, 429)  # 429 = rate limited, still not domain-blocked


# Referral links are professional-only; judge endpoints never expose invite tokens
def test_other_pro_404_and_judge_endpoints_no_tokens():
    j = new_user(API, "judge", "TEST_Spot Judge")
    pro = new_user(API, "professional", "TEST_Spot Ref Pro")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    u = uuid.uuid4().hex[:6]
    r = j.post(f"{API}/court-dashboard/referrals", json={"professional_id": pro_id, "cause_number": f"TEST_{u}", "court_name": "T", "child_initials": "E.T.",
               "requested_reports": ["co_parenting"], "parent_a_name": "A", "parent_a_email": f"t_pa_{u}@example.com", "parent_b_name": "B", "parent_b_email": f"t_pb_{u}@example.com"})
    assert r.status_code == 200, r.text
    ref = r.json()
    assert ref["invites_emailed"] is False
    other = new_user(API, "professional", "TEST_Other Pro")
    assert other.get(f"{API}/professional/court-referrals/{ref['id']}/invites").status_code == 404
    toks = [i["token"] for i in MONGO.invitations.find({"report_id": ref["case_id"]})]
    assert len(toks) == 2
    for path in ("court-dashboard/referrals", f"court-dashboard/cases/{ref['id']}", "court-dashboard/packets"):
        rr = j.get(f"{API}/{path}", timeout=15)
        assert rr.status_code == 200, (path, rr.status_code)
        assert all(t not in rr.text for t in toks), path
