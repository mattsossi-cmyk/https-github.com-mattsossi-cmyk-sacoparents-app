# Iter211: owner-only reviewer management (non-owner admin path, run only when OWNER_MODE=nonowner), waiting count == DB pending
import os

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = "mattsossi@bsossi.com"
MODE = os.environ.get("OWNER_MODE", "owner")


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": ADMIN, "password": "AdminPass123!"})
    assert r.status_code == 200, r.text
    return s


# Waiting count equals pending safety_reviews in DB
def test_waiting_matches_db(admin):
    if MODE != "owner":
        pytest.skip("owner mode only")
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    n = db.safety_reviews.count_documents({"status": "pending"})
    r = admin.get(f"{API}/admin/safety/waiting")
    assert r.status_code == 200 and r.json() == {"amber_waiting": n}
    assert "no-store" in r.headers.get("cache-control", "")


def test_owner_can_manage(admin):
    if MODE != "owner":
        pytest.skip("owner mode only")
    assert admin.get(f"{API}/admin/safety-reviewers").json()["can_manage"] is True


# Non-owner admin (SAFETY_REVIEWER_OWNER temporarily changed)
def test_non_owner_admin_blocked(admin):
    if MODE != "nonowner":
        pytest.skip("nonowner mode only")
    r = admin.get(f"{API}/admin/safety-reviewers")
    assert r.status_code == 200 and r.json()["can_manage"] is False
    assert any(x["email"] == ADMIN for x in r.json()["reviewers"])
    for resp in (admin.post(f"{API}/admin/safety-reviewers", json={"email": "test_nonowner@test.com"}),
                 admin.delete(f"{API}/admin/safety-reviewers/{ADMIN}")):
        assert resp.status_code == 403
        assert resp.json()["detail"] == "Only the app owner can add or remove safety reviewers."
    # still a reviewer: safety pages work
    assert admin.get(f"{API}/admin/safety/waiting").status_code == 200
