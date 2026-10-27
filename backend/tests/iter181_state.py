"""Helper: print/restore parents' Foundation state (no secrets). Usage: python iter181_state.py [restore]"""
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def sess(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


for email in ("parent1@test.com", "parent2@test.com"):
    s = sess(email)
    if len(sys.argv) > 1 and sys.argv[1] == "restore":
        s.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20)
        s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    if len(sys.argv) > 1 and sys.argv[1] == "unfinish":
        s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    fb = s.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    st = s.get(f"{BASE}/foundation-status/me", timeout=20).json()
    me = s.get(f"{BASE}/auth/me", timeout=20).json()
    filled = [k for k, v in (fb.get("fields") or {}).items() if (v or "").strip()]
    print(email, me.get("user_id"), "status:", st, "filled:", filled, "finished_at:", fb.get("finished_at"))
