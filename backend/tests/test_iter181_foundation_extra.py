"""Iteration 181: extra checks for Foundation banner status / case-role / Align share (restores state)."""
import os

import pytest
import requests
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
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    for s in (p1, p2):
        s.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20)


# Case role validation
def test_invalid_role_rejected(p):
    p1, _ = p
    assert p1.put(f"{BASE}/case-role/me", json={"role": "grandma"}, timeout=20).status_code == 422


def test_role_none_shows_your_and_null(p):
    p1, p2 = p
    for s in (p1, p2):
        assert s.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20).status_code == 200
    st = p1.get(f"{BASE}/foundation-status/me", timeout=20).json()
    assert st["label"] == "your" and st["my_role"] is None and st["has_case"] is True


def test_other_parent_finished_does_not_leak(p):
    p1, p2 = p
    st = p2.get(f"{BASE}/foundation-status/me", timeout=20).json()
    assert set(st) == {"label", "my_role", "has_case", "status"}
    sh = p2.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert set(sh) == {"can_share", "sending_on", "shared_at", "has_token", "who_sees"}


# Edge: clearing every answer after "Mark as finished" -> status should not stay "finished" with an empty statement
def test_cleared_statement_not_finished(p):
    p1, _ = p
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER181"}}, timeout=20)
    assert p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code == 200
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    st = p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["status"]
    share = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert st != "finished", f"empty statement still '{st}', can_share={share['can_share']}"
