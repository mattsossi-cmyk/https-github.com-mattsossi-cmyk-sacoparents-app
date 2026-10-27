"""Iteration 182 retest: un-finish on clear, duplicate roles, Align share off (restores state)."""
import os

import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _s(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    assert r.status_code == 200
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def p():
    p1, p2 = _s("parent1@test.com"), _s("parent2@test.com")
    fb1 = p1.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    yield p1, p2
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": fb1["fields"]}, timeout=20)
    for s in (p1, p2):
        s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
        s.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20)


# Clearing every answer after finished -> not_started, can_share false, finished_at None
def test_clear_unfinishes_exactly(p):
    p1, _ = p
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER182"}}, timeout=20)
    assert p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code == 200
    assert p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"] == "finished"
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["can_share"] is True
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    assert p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"] == "not_started"
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["can_share"] is False
    assert p1.get(f"{BASE}/foundation-builder/me", timeout=20).json().get("finished_at") is None


# Whitespace-only answers count as empty
def test_whitespace_only_unfinishes(p):
    p1, _ = p
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER182"}}, timeout=20)
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "   "}}, timeout=20)
    assert p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"] == "not_started"
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["can_share"] is False


# Refilling after clear stays "started" (does not silently re-finish)
def test_refill_after_clear_is_started(p):
    p1, _ = p
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_again"}}, timeout=20)
    assert p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"] == "started"


# Cannot mark an empty statement finished
def test_cannot_finish_empty(p):
    _, p2 = p
    p2.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    r = p2.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    assert r.status_code in (400, 409, 422)
    assert p2.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"] == "not_started"


# Both parents mother -> both get neutral "your", each sees only own role
def test_duplicate_role_neutral(p):
    p1, p2 = p
    for s in (p1, p2):
        assert s.put(f"{BASE}/case-role/me", json={"role": "mother"}, timeout=20).status_code == 200
    for s in (p1, p2):
        st = s.get(f"{BASE}/foundation-status/me", timeout=20).json()
        assert st["label"] == "your" and st["my_role"] == "mother"
        assert set(st) == {"label", "my_role", "has_case", "status"}


# Distinct roles -> own labels
def test_distinct_roles_labels(p):
    p1, p2 = p
    p1.put(f"{BASE}/case-role/me", json={"role": "mother"}, timeout=20)
    p2.put(f"{BASE}/case-role/me", json={"role": "father"}, timeout=20)
    assert p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["label"] == "mother"
    assert p2.get(f"{BASE}/foundation-status/me", timeout=20).json()["label"] == "father"


# Share POST stays off: 409 even when finished
@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_share_post_409_when_finished(p):
    p1, _ = p
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER182"}}, timeout=20)
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409
    assert "switched off" in r.text.lower()
    sh = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert sh["sending_on"] is False and sh["shared_at"] is None


def test_unauthenticated_rejected():
    assert requests.get(f"{BASE}/foundation-status/me", timeout=20).status_code == 401
    assert requests.put(f"{BASE}/case-role/me", json={"role": "mother"}, timeout=20).status_code == 401
