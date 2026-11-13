"""Iter 133: judge welcome email (approval + auto-approval + admin resend), referral status alerts (accepted / parents complete /
report ready — once each, neutral), seeded bexar.org court domain, captions + thumbnail assets."""
import hashlib
import os
import sys
import uuid

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import complete_both, court_case, new_user, ref_parents  # noqa: E402

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ROOT = API[:-4]
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _admin() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": "qa.admin.preview@bsossi.com", "password": "QaAdmin2026!"})
    assert r.status_code == 200, r.text
    return s


def _code_for(email: str) -> str:
    rec = MONGO.court_login_codes.find_one({"email": email, "used": False}, sort=[("created_at", -1)])
    for n in range(1_000_000):
        c = f"{n:06d}"
        if hashlib.sha256(f"{email}:{c}".encode()).hexdigest() == rec["code_hash"]:
            return c
    raise AssertionError("code not recovered")


def test_assets_and_seeded_domain():
    for path, ctype in (("/judge-walkthrough.vtt", "text/vtt"), ("/judge-walkthrough-thumb.jpg", "image/jpeg")):
        r = requests.get(f"{ROOT}{path}", timeout=15)
        assert r.status_code == 200 and ctype in r.headers.get("content-type", ""), (path, r.status_code, r.headers.get("content-type"))
    vtt = requests.get(f"{ROOT}/judge-walkthrough.vtt", timeout=15).text
    assert vtt.startswith("WEBVTT") and "-->" in vtt and "SA CoParents Align" in vtt
    assert any(d["domain"] == "bexar.org" for d in _admin().get(f"{API}/admin/court-domains").json())
    assert MONGO.court_domain_seeds.find_one({"domain": "bexar.org"})


def test_welcome_on_admin_approval_and_resend():
    admin = _admin()
    s, email = requests.Session(), f"t_wj_{uuid.uuid4().hex[:8]}@example.com"
    assert s.post(f"{API}/auth/register", json={"name": "Judge Welcome", "email": email, "password": "testpass123", "role": "judge", "agreements_accepted": True, "organization": "Court", "pro_role": "Judge"}).status_code == 200
    jid = s.get(f"{API}/auth/me").json()["id"]
    assert MONGO.users.find_one({"_id": jid}).get("welcome_email_sent_at") is None
    assert admin.post(f"{API}/admin/judges/{jid}/welcome").status_code == 404  # not approved yet
    assert admin.post(f"{API}/admin/judges/{jid}/approve").status_code == 200
    first = MONGO.users.find_one({"_id": jid})["welcome_email_sent_at"]
    assert first
    row = next(x for x in admin.get(f"{API}/admin/judges").json() if x["id"] == jid)
    assert row["welcome_email_sent_at"] == first
    r = admin.post(f"{API}/admin/judges/{jid}/welcome")
    assert r.status_code == 200 and r.json()["welcome_email_sent_at"] >= first
    pro = new_user(API, "professional", "Not Admin")
    assert pro.post(f"{API}/admin/judges/{jid}/welcome").status_code == 403


def test_welcome_on_code_signin_auto_approval():
    dom = f"welcome{uuid.uuid4().hex[:6]}.example.org"
    _admin().post(f"{API}/admin/court-domains", json={"domain": dom, "note": "Welcome County"})
    email, s = f"judge@{dom}", requests.Session()
    assert s.post(f"{API}/auth/court/code/request", json={"email": email}).status_code == 200
    assert s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": _code_for(email), "name": "Judge Auto", "agreements_accepted": True}).status_code == 200
    assert MONGO.users.find_one({"email": email})["welcome_email_sent_at"]


def test_welcome_html_is_one_page_with_portal_link_and_thumbnail():
    sys.path.insert(0, "/app/backend")
    from judge_alerts import judge_welcome_html
    html = judge_welcome_html("Judge Alvarado")
    assert "Welcome, Judge Alvarado" in html and "/court-dashboard" in html and "judge-walkthrough-thumb.jpg" in html
    assert "/auth?court=1" in html and "never shown" in html and html.count("<li") == 6
    assert "<script" not in html


def test_referral_alerts_fire_once_each_and_never_for_private_cases():
    judge, pro = new_user(API, "judge", "Alert Judge"), new_user(API, "professional", "Alert Pro")
    me = pro.get(f"{API}/auth/me").json()
    ref = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-A{uuid.uuid4().hex[:4]}", "requested_reports": ["co_parenting"]}).json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    doc = MONGO.court_referrals.find_one({"id": ref["id"]})
    assert doc["judge_alerts"]["accepted"]
    log_kinds = lambda: sorted(c["kind"] for c in MONGO.communications.find({"case_id": ref["id"]}))  # noqa: E731
    assert "court_referral_accepted" in log_kinds()
    case = court_case(API, pro, ref).json()
    complete_both(API, pro, case["id"], case["invitations"])
    doc = MONGO.court_referrals.find_one({"id": ref["id"]})
    assert doc["judge_alerts"]["parents_complete"] and "court_parents_complete" in log_kinds()
    assert pro.get(f"{API}/joint/reports/{case['id']}/report").status_code == 200
    doc = MONGO.court_referrals.find_one({"id": ref["id"]})
    assert doc["judge_alerts"]["report_ready"] and "court_report_ready" in log_kinds()
    assert pro.get(f"{API}/joint/reports/{case['id']}/report").status_code == 200  # second view: no second alert
    assert log_kinds().count("court_report_ready") == 1 and log_kinds().count("court_referral_accepted") == 1
    # the judge's communications log shows the new kinds with labels
    comms = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/communications").json()
    kinds = {c["kind"] for c in (comms if isinstance(comms, list) else comms.get("items", []))}
    assert {"court_referral_accepted", "court_parents_complete", "court_report_ready"} <= kinds
    # a private (non-court) case never alerts anyone at court
    pro2, pa, pb, created = __import__("casekit").new_case(API)
    assert MONGO.court_referrals.count_documents({"case_id": created["id"]}) == 0
