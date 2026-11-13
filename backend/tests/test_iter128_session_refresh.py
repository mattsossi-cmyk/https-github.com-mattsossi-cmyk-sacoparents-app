"""Session refresh: the 30-minute access cookie can be renewed from the 7-day refresh cookie, so a judge who spends
40 minutes on the referral form is not met with "Not authenticated" (prod bug reported 2026-11-01)."""
import os
import sys

import requests
from dotenv import dotenv_values

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"


def _drop_access_cookie(s: requests.Session) -> None:
    for c in list(s.cookies):
        if c.name == "access_token":
            s.cookies.clear(c.domain, c.path, c.name)


def test_refresh_cookie_renews_access_after_access_cookie_expires():
    s = new_user(API, "professional", "Refresh Pro")
    assert s.get(f"{API}/auth/me").status_code == 200
    assert "refresh_token" in s.cookies.get_dict()
    _drop_access_cookie(s)
    assert "access_token" not in s.cookies.get_dict()
    r = s.get(f"{API}/auth/me")
    assert r.status_code == 401 and r.json()["detail"] == "Not authenticated"
    assert s.post(f"{API}/auth/refresh").status_code == 200
    assert "access_token" in s.cookies.get_dict()
    assert s.get(f"{API}/auth/me").status_code == 200


def test_refresh_without_cookie_is_rejected_and_quick_exit_ends_refresh():
    assert requests.post(f"{API}/auth/refresh", timeout=10).status_code == 401
    s = new_user(API, "professional", "Refresh Logout")
    refresh_cookie = s.cookies.get("refresh_token")
    assert s.post(f"{API}/auth/logout?everywhere=true").status_code in (200, 204)
    # a copy of the old refresh cookie must no longer mint access tokens after Quick Exit
    assert requests.post(f"{API}/auth/refresh", cookies={"refresh_token": refresh_cookie}, timeout=10).status_code == 401
