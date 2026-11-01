# How it works video: watched tick, send to co-parent, safety hold, static assets
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "TestPass123!"
NOTICE = "Your co-parent sent you the SA CoParents \u201cHow it works\u201d video. Tap to watch."


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


# --- auth gating
def test_me_requires_auth():
    assert requests.get(f"{BASE_URL}/api/how-it-works/me").status_code == 401
    assert requests.post(f"{BASE_URL}/api/how-it-works/watched").status_code == 401
    assert requests.post(f"{BASE_URL}/api/how-it-works/send").status_code == 401


# --- /me shape for linked, cleared parents
@pytest.mark.parametrize("email", ["parent3@test.com", "parent4@test.com"])
def test_me_shape_cleared(email):
    r = login(email).get(f"{BASE_URL}/api/how-it-works/me")
    assert r.status_code == 200
    d = r.json()
    assert set(d) == {"watched_at", "sent_at", "coparent_linked", "can_send"}
    assert d["can_send"] is True and d["coparent_linked"] is True
    assert "no-store" in r.headers.get("cache-control", "")


# --- watched saves once
def test_watched_idempotent():
    s = login("parent1@test.com")
    a = s.post(f"{BASE_URL}/api/how-it-works/watched")
    assert a.status_code == 200
    b = s.post(f"{BASE_URL}/api/how-it-works/watched")
    assert b.json()["watched_at"] == a.json()["watched_at"]
    assert s.get(f"{BASE_URL}/api/how-it-works/me").json()["watched_at"] == a.json()["watched_at"]


# --- send parent4 -> parent3 notification, then 429
def test_send_and_notification_then_429():
    p4 = login("parent4@test.com")
    before = p4.get(f"{BASE_URL}/api/how-it-works/me").json()
    r = p4.post(f"{BASE_URL}/api/how-it-works/send")
    if before["sent_at"] is None:
        assert r.status_code == 200, r.text
        assert isinstance(r.json()["sent_at"], str)
        p3 = login("parent3@test.com")
        items = p3.get(f"{BASE_URL}/api/notifications/me").json()["items"]
        assert any(i["message"] == NOTICE and i["link"] == "/how-it-works" for i in items)
        r = p4.post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 429
    assert "Already sent today" in r.json()["detail"]


def test_parent3_send_again_429():
    r = login("parent3@test.com").post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 429


# --- safety hold
def test_parent1_hold():
    s = login("parent1@test.com")
    d = s.get(f"{BASE_URL}/api/how-it-works/me").json()
    assert d["can_send"] is False and d["coparent_linked"] is False and d["sent_at"] is None
    r = s.post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 403
    assert r.json()["detail"] == "Sending isn't available right now."


def test_parent2_on_hold_case():
    # parent2's co-parent (parent1) is flagged: should also be neutral hold
    s = login("parent2@test.com")
    d = s.get(f"{BASE_URL}/api/how-it-works/me").json()
    print("parent2", d)
    assert d["can_send"] is False


# --- static assets
def test_static_assets():
    r = requests.get(f"{BASE_URL}/videos/how-it-works.mp4", headers={"Range": "bytes=0-100"})
    assert r.status_code in (200, 206) and "video/mp4" in r.headers.get("content-type", "")
    v = requests.get(f"{BASE_URL}/videos/how-it-works.vtt")
    assert v.status_code == 200 and v.text.startswith("WEBVTT")
    assert "00:00:00.900" in v.text.split("\n\n")[1] and "Welcome to SA CoParents." in v.text.split("\n\n")[1]
    p = requests.get(f"{BASE_URL}/videos/how-it-works-poster.jpg")
    assert p.status_code == 200 and "image/jpeg" in p.headers.get("content-type", "")
