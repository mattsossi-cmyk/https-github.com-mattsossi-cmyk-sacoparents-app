# Iter213 (testing agent): quick independent confirm of waiting counts, notes endpoint, parent config, C6 stricter rule
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
ADMIN = "mattsossi@bsossi.com"
ALL_NO = {f"C{i}": "no" for i in range(1, 10)} | {"C10": "not"}


def register():
    s = requests.Session()
    email = f"test_ui_{uuid.uuid4().hex[:8]}@test.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST UI Parent",
                                             "ack_privacy_notice": True, "consent_sensitive_info": True})
    assert r.status_code in (200, 201), r.text
    s.uid = r.json()["user"]["user_id"]
    return s


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    assert s.post(f"{API}/auth/login", json={"email": ADMIN, "password": "AdminPass123!"}).status_code == 200
    return s


@pytest.fixture(scope="module")
def amber_review(admin):
    p = register()
    r = p.post(f"{API}/self-journey/{p.uid}/safety-check", json={"answers": ALL_NO | {"C2": "yes", "X1": "yes"}})
    assert r.json()["safety"] == "review"
    rows = [x for x in admin.get(f"{API}/admin/safety/overview").json()["reviews"] if x["user_id"] == p.uid]
    assert rows and rows[0]["tier"] == "amber"
    p.review_id = rows[0]["review_id"]
    return p


# Waiting count shape
def test_waiting_shape(admin):
    d = admin.get(f"{API}/admin/safety/waiting").json()
    assert isinstance(d["amber_waiting"], int) and isinstance(d["over_24h"], int)
    assert d["over_24h"] <= d["amber_waiting"]


# Notes endpoint status codes
def test_notes_codes(admin, amber_review):
    rid = amber_review.review_id
    assert admin.post(f"{API}/admin/safety/reviews/{rid}/notes", json={"text": "abc"}).status_code == 400
    assert admin.post(f"{API}/admin/safety/reviews/rev_nope_x/notes", json={"text": "hello there"}).status_code == 404
    assert admin.post(f"{API}/admin/safety/reviews/{rid}/notes", json={"text": "TEST_ confirm note"}).status_code == 200
    assert amber_review.post(f"{API}/admin/safety/reviews/{rid}/notes", json={"text": "parent note"}).status_code == 403
    assert admin.put(f"{API}/admin/safety/reviews/{rid}/notes", json={"text": "edit it"}).status_code == 405
    assert admin.delete(f"{API}/admin/safety/reviews/{rid}/notes").status_code == 405
    row = [x for x in admin.get(f"{API}/admin/safety/overview").json()["reviews"] if x["review_id"] == rid][0]
    assert row["notes"][-1]["text"] == "TEST_ confirm note" and row["notes"][-1]["by"] == ADMIN
    # close it so the queue isn't left with test data
    assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST_ cleanup"}).status_code == 200


# Parent config only has the two parent-facing switches
def test_parent_config(amber_review):
    cfg = amber_review.get(f"{API}/self-journey/{amber_review.uid}").json()["config"]
    assert set(cfg) == {"branching_safety", "short_coparenting"}


# C6 stricter: C2 yes + C3 year + C6 yes (+X1 yes, W1 no, P1-3 no) => concern
def test_c6_stricter_red(admin):
    p = register()
    ans = ALL_NO | {"C2": "yes", "C3": "year", "C6": "yes", "W1": "no", "X1": "yes", "P1": "no", "P2": "no", "P3": "no"}
    r = p.post(f"{API}/self-journey/{p.uid}/safety-check", json={"answers": ans})
    assert r.json()["safety"] == "concern", r.text
    rows = [x for x in admin.get(f"{API}/admin/safety/overview").json()["reviews"] if x["user_id"] == p.uid]
    if rows:
        admin.post(f"{API}/admin/safety/reviews/{rows[0]['review_id']}/decide", json={"decision": "reviewed", "note": "TEST_ cleanup"})
