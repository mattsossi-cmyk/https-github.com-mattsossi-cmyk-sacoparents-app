"""Helper: set case roles for parent1/parent2. Usage: python iter183_roles.py <role1|none> <role2|none>"""
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
for email, role in zip(("parent1@test.com", "parent2@test.com"), sys.argv[1:3]):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    r = s.put(f"{BASE}/case-role/me", json={"role": None if role == "none" else role}, timeout=20)
    print(email, role, r.status_code, s.get(f"{BASE}/foundation-status/me", timeout=20).json())
