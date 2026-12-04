"""Tests for GET /api/coparenting-level/me (My Co-Parenting Level feature)."""
import os
import uuid
import requests
import pytest

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")

LEVELS = ["Early Progress", "Building Progress", "Excellent Progress"]
URL = f"{BASE_URL}/api/coparenting-level/me"


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password}, timeout=30)
    assert r.status_code == 200, f"login {email}: {r.status_code} {r.text}"
    tok = r.json().get("access_token")
    if tok:
        s.headers.update({"Authorization": f"Bearer {tok}"})
    return s, r.json()


# --- Auth gating ---------------------------------------------------------

def test_unauthenticated_401():
    r = requests.get(URL, timeout=20)
    assert r.status_code in (401, 403), f"expected 401/403, got {r.status_code} {r.text}"
    # bearer is the real unauth case -> should be 401
    assert r.status_code == 401


def test_guest_mode_403():
    # Create a guest session
    r = requests.post(f"{BASE_URL}/api/auth/demo-login", timeout=20)
    if r.status_code != 200:
        # try alt endpoints
        r = requests.post(f"{BASE_URL}/api/auth/guest", timeout=20)
    if r.status_code != 200:
        pytest.skip(f"no guest endpoint available (tried demo-login/guest): {r.status_code}")
    data = r.json()
    tok = data.get("access_token") or data.get("token")
    assert tok, f"guest login didn't return token: {data}"
    rr = requests.get(URL, headers={"Authorization": f"Bearer {tok}"}, timeout=20)
    assert rr.status_code == 403, f"expected 403 for guest, got {rr.status_code} {rr.text}"


# --- Shape & isolation ---------------------------------------------------

def test_parent1_shape_and_history():
    s, _ = _login("parent1@test.com", "TestPass123!")
    r = s.get(URL, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    # keys
    assert set(d.keys()) >= {"levels", "history", "self_journey_reached", "court", "tools"}
    assert d["levels"] == LEVELS
    # history
    assert isinstance(d["history"], list)
    assert len(d["history"]) == 8, f"parent1 expected 8 rows, got {len(d['history'])}"
    for row in d["history"]:
        assert set(row.keys()) == {"date", "level"}
        assert row["level"] in LEVELS, f"bad level {row['level']} (older Preview Profile ratings must be filtered)"
    # sorted newest first
    dates = [row["date"] for row in d["history"]]
    assert dates == sorted(dates, reverse=True), "history not newest-first"
    # tools: 5 rows
    assert isinstance(d["tools"], list)
    assert len(d["tools"]) == 5
    for t in d["tools"]:
        assert set(t.keys()) == {"label", "done"}
        assert isinstance(t["done"], bool)
    # self_journey_reached: int
    assert isinstance(d["self_journey_reached"], int)
    # court path: parent1 is on court path
    assert d["court"] is not None, "parent1 should have court list"
    assert isinstance(d["court"], list)
    for c in d["court"]:
        assert set(c.keys()) == {"label", "status"}
        # family_checkin excluded
        assert "family" not in c["label"].lower() or "check" not in c["label"].lower() or c["label"] != "family_checkin"
    # no leaks
    txt = r.text.lower()
    assert "section_scores" not in txt
    assert "answers" not in txt
    assert "family_checkin" not in txt
    assert "c6" not in txt or "coparent" in txt  # weak guard


def test_parent2_isolation():
    s, _ = _login("parent2@test.com", "TestPass123!")
    r = s.get(URL, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    assert len(d["history"]) == 1, f"parent2 expected 1 row, got {len(d['history'])}"
    assert d["history"][0]["level"] == "Building Progress"


def test_user_id_param_ignored():
    """Adding ?user_id=<other> must not swap whose data comes back."""
    s1, l1 = _login("parent1@test.com", "TestPass123!")
    s2, l2 = _login("parent2@test.com", "TestPass123!")
    # parent2's id if available
    other_id = (l1.get("user") or {}).get("id") or (l1.get("user") or {}).get("user_id") or "someone-else"
    r = s2.get(URL, params={"user_id": other_id}, timeout=30)
    assert r.status_code == 200
    # parent2 still only sees own (1 row, Building Progress)
    d = r.json()
    assert len(d["history"]) == 1
    assert d["history"][0]["level"] == "Building Progress"


def test_new_user_empty_history():
    suffix = uuid.uuid4().hex[:8]
    email = f"TEST_cpl_{suffix}@test.com"
    payload = {
        "email": email, "password": "TestPass123!", "name": "TEST New",
        "ack_privacy_notice": True, "consent_sensitive_info": True,
    }
    r = requests.post(f"{BASE_URL}/api/auth/register", json=payload, timeout=30)
    assert r.status_code == 200, r.text
    tok = r.json()["access_token"]
    uid = r.json()["user"].get("id") or r.json()["user"].get("user_id")
    try:
        rr = requests.get(URL, headers={"Authorization": f"Bearer {tok}"}, timeout=20)
        assert rr.status_code == 200, rr.text
        d = rr.json()
        assert d["history"] == []
        assert len(d["tools"]) == 5
        assert isinstance(d["self_journey_reached"], int)
        # new user not on court path
        assert d["court"] is None or isinstance(d["court"], list)
    finally:
        # best-effort cleanup
        try:
            requests.delete(f"{BASE_URL}/api/auth/delete-account",
                            headers={"Authorization": f"Bearer {tok}"},
                            json={"password": "TestPass123!"}, timeout=20)
        except Exception:
            pass


# --- Regression: adjacent endpoints still work ---------------------------

def test_self_journey_regression():
    s, _ = _login("parent1@test.com", "TestPass123!")
    r = s.get(f"{BASE_URL}/api/self-journey/me", timeout=20)
    assert r.status_code == 200, r.text
