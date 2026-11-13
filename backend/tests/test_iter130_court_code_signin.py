"""Court email-code sign-in + admin-approved court domains (court accounts only)."""
import hashlib
import os
import sys
import uuid

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
DOMAIN = "example-court.example.com"  # *.example.com addresses are fixture emails: no real mail is sent


def _admin():
    s = new_user(API, "professional", "Court Admin")
    MONGO.users.update_one({"email": s.email}, {"$set": {"role": "admin"}})
    return s


def _code_for(email: str) -> str:
    rec = MONGO.court_login_codes.find_one({"email": email, "used": False}, sort=[("created_at", -1)])
    assert rec, "no pending code"
    for n in range(1_000_000):  # codes are stored hashed; the test recovers the 6-digit value by brute force
        c = f"{n:06d}"
        if hashlib.sha256(f"{email}:{c}".encode()).hexdigest() == rec["code_hash"]:
            return c
    raise AssertionError("code not found")


def test_domain_admin_validation_and_listing():
    admin = _admin()
    assert admin.post(f"{API}/admin/court-domains", json={"domain": "gmail.com"}).status_code == 400
    assert admin.post(f"{API}/admin/court-domains", json={"domain": "not a domain"}).status_code == 400
    r = admin.post(f"{API}/admin/court-domains", json={"domain": f"@{DOMAIN.upper()}", "note": "Test County Courts"})
    assert r.status_code == 200 and r.json()["domain"] == DOMAIN
    assert any(d["domain"] == DOMAIN for d in admin.get(f"{API}/admin/court-domains").json())
    pro = new_user(API, "professional", "Not Admin")
    assert pro.get(f"{API}/admin/court-domains").status_code == 403


def test_code_signin_creates_auto_approved_court_account_on_approved_domain():
    _admin().post(f"{API}/admin/court-domains", json={"domain": DOMAIN, "note": "Test County Courts"})
    email = f"judge_{uuid.uuid4().hex[:8]}@{DOMAIN}"
    s = requests.Session()
    r = s.post(f"{API}/auth/court/code/request", json={"email": email})
    assert r.status_code == 200 and r.json()["new_account"] is True and r.json()["court_name"] == "Test County Courts"
    code = _code_for(email)
    wrong = s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": "000000" if code != "000000" else "000001", "name": "Judge Test", "agreements_accepted": True})
    assert wrong.status_code == 400 and "attempt" in wrong.json()["detail"]
    assert s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": code, "agreements_accepted": True}).status_code == 400  # name required for a new account
    assert s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": code, "name": "Judge Test"}).status_code == 400  # terms required
    ok = s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": code, "name": "Judge Test", "organization": "1st District Court", "pro_role": "Associate judge", "agreements_accepted": True})
    assert ok.status_code == 200, ok.text
    me = s.get(f"{API}/auth/me").json()
    assert me["role"] == "judge" and me["approved"] is True and me["credentials_verified"] is True
    assert me["profile"]["organization"] == "1st District Court" and me["profile"]["pro_role"] == "Associate judge"
    assert s.get(f"{API}/court-dashboard/referrals").status_code == 200
    # code is single use
    assert s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": code}).status_code == 400
    # the random placeholder password cannot be guessed; password login fails cleanly
    assert requests.post(f"{API}/auth/login", json={"email": email, "password": "anything123"}, timeout=10).status_code in (400, 401, 403)


def test_unknown_domain_rejected_and_rate_limited_and_existing_judge_allowed():
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"x_{uuid.uuid4().hex[:6]}@nowhere.example.org"}, timeout=10).status_code == 403
    pro = new_user(API, "professional", "Pro Not Court")
    assert requests.post(f"{API}/auth/court/code/request", json={"email": pro.email}, timeout=10).status_code == 403
    judge = new_user(API, "judge", "Password Judge")  # existing court account (password) can also use codes
    for _ in range(3):
        assert requests.post(f"{API}/auth/court/code/request", json={"email": judge.email}, timeout=10).status_code == 200
    assert requests.post(f"{API}/auth/court/code/request", json={"email": judge.email}, timeout=10).status_code == 429
    code = _code_for(judge.email)
    s = requests.Session()
    assert s.post(f"{API}/auth/court/code/verify", json={"email": judge.email, "code": code}).status_code == 200
    assert s.get(f"{API}/auth/me").json()["email"] == judge.email


def test_removing_domain_blocks_new_addresses_only():
    admin = _admin()
    dom = f"gone-{uuid.uuid4().hex[:5]}.example.com"
    admin.post(f"{API}/admin/court-domains", json={"domain": dom})
    email = f"clerk@{dom}"
    requests.post(f"{API}/auth/court/code/request", json={"email": email}, timeout=10)
    s = requests.Session()
    assert s.post(f"{API}/auth/court/code/verify", json={"email": email, "code": _code_for(email), "name": "Clerk", "agreements_accepted": True}).status_code == 200
    assert admin.delete(f"{API}/admin/court-domains/{dom}").status_code == 200
    assert admin.delete(f"{API}/admin/court-domains/{dom}").status_code == 404
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"new@{dom}"}, timeout=10).status_code == 403
    assert requests.post(f"{API}/auth/court/code/request", json={"email": email}, timeout=10).status_code == 200  # existing account keeps access


def test_subdomain_of_approved_domain_is_eligible():
    admin, dom = _admin(), f"sub{uuid.uuid4().hex[:6]}.example.org"
    admin.post(f"{API}/admin/court-domains", json={"domain": dom})
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"clerk@courts.{dom}"}, timeout=10).status_code == 200
    assert requests.post(f"{API}/auth/court/code/request", json={"email": f"clerk@not{dom}"}, timeout=10).status_code == 403
