"""Joint-test helper (iteration 187). Prepares parent1 (test mother) and parent2 (test father) and saves each one's
own Align preview token, read from ALIGN_TEST_TOKEN_MOTHER / ALIGN_TEST_TOKEN_FATHER. Never prints a token.

  python tests/align_joint_test.py prepare   # roles, TEST answers, finished, codes saved
  python tests/align_joint_test.py send      # one Share with Align per test parent; prints status codes only
"""
import os
import sys

import requests
from dotenv import dotenv_values

ENV = dotenv_values("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PARENTS = (("parent1@test.com", "mother", "ALIGN_TEST_TOKEN_MOTHER"), ("parent2@test.com", "father", "ALIGN_TEST_TOKEN_FATHER"))
ANSWERS = {
    "mother": {"child_info": "A., age 7 (TEST CASE)", "statement": "TEST CASE. We both want A. to feel safe and loved in two homes.",
               "core_goals": "Calm handovers\nSteady school routine", "child_needs": "Predictable schedule\nTime with both parents",
               "co_values": "Respect\nHonesty", "commitments": "Be on time for handovers\nKeep messages brief and kind"},
    "father": {"child_info": "A., age 7 (TEST CASE)", "statement": "TEST CASE. A. comes first in every decision we make.",
               "core_goals": "Calm handovers\nShared school updates", "child_needs": "Routine\nEncouragement to love both parents",
               "co_values": "Respect\nPatience", "commitments": "Share school news within a day\nNo adult topics in front of A."},
}


def session(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    r.raise_for_status()
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


def prepare():
    for email, role, key in PARENTS:
        s = session(email)
        token = (ENV.get(key) or "").strip()
        print(email, role, "role:", s.put(f"{BASE}/case-role/me", json={"role": role}, timeout=20).status_code,
              "| answers:", s.put(f"{BASE}/foundation-builder/me", json={"fields": ANSWERS[role]}, timeout=20).status_code,
              "| finished:", s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code,
              "| code saved:", s.put(f"{BASE}/foundation-share/align/token", json={"token": token}, timeout=20).status_code if token else "missing")
        print("   status:", {k: v for k, v in s.get(f"{BASE}/foundation-share/align", timeout=20).json().items() if k != "who_sees"})


def send():
    for email, role, _ in PARENTS:
        r = session(email).post(f"{BASE}/foundation-share/align", timeout=30)
        print(email, role, "->", r.status_code, (r.json().get("detail") or r.json()) if r.headers.get("content-type", "").startswith("application/json") else "")


if __name__ == "__main__":
    {"prepare": prepare, "send": send}[sys.argv[1]]()
