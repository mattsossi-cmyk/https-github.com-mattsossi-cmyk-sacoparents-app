# Download My Information: deep scan for any "safety" mention + normal data kept + no co-parent private data (iter 188)
import json
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
PW = "TestPass123!"
# Allowed: parenting assessment "Safety & Supervision" (child supervision) and the parent's own free text.
ALLOWED = re.compile(r"safety\s*&\s*supervision|safety_supervision|emotional safety|feel safe|child health/safety|safety gaps|"
                     r"safety practices|child's safety", re.I)
ALLOWED_PATHS = re.compile(r"guide_chats|_chats\[|consent_texts")


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def walk(v, path=""):
    if isinstance(v, dict):
        for k, x in v.items():
            p = f"{path}.{k}"
            if "safety" in k.lower():
                yield p, f"KEY:{k}"
            yield from walk(x, p)
    elif isinstance(v, list):
        for i, x in enumerate(v):
            yield from walk(x, f"{path}[{i}]")
    elif isinstance(v, str) and "safety" in v.lower():
        yield path, v[:160]


@pytest.mark.parametrize("email", ["parent1@test.com", "parent2@test.com", "parent3@test.com", "parent4@test.com"])
def test_no_safety_items(email):
    s = login(email)
    r = s.get(f"{BASE_URL}/api/me/information", timeout=60)
    assert r.status_code == 200, r.text[:200]
    body = r.json()
    hits = [(p, t) for p, t in walk(body) if not ALLOWED.search(t) and not ALLOWED_PATHS.search(p)]
    for coll in ("safety_assessments", "safety_held_emails", "safety_audit_log", "case_safety", "agreement_holds",
                 "agreement_hold_log"):
        assert coll not in body["sections"]
    print(email, "sections:", sorted(body["sections"].keys()))
    print(email, "safety hits:", json.dumps(hits[:40], indent=1))
    assert not hits, hits[:40]


def test_parent1_normal_data_kept():
    s = login("parent1@test.com")
    body = s.get(f"{BASE_URL}/api/me/information", timeout=60).json()
    assert body["account"].get("email") == "parent1@test.com"
    assert "hashed_password" not in json.dumps(body)
    assert len(body["sections"]) >= 3


def test_no_coparent_foundation_private_text():
    mom = login("parent3@test.com")
    dad = login("parent4@test.com")
    dad_fs = dad.get(f"{BASE_URL}/api/foundation-statement").json()
    mom_body = json.dumps(mom.get(f"{BASE_URL}/api/me/information", timeout=60).json())
    d = (dad_fs.get("data") or {})
    name = d.get("parent_name")
    sched = d.get("sched_regular")
    print("dad name/sched:", bool(name), bool(sched))
    if sched:
        assert sched not in mom_body
    r = mom.get(f"{BASE_URL}/api/my-information/foundation")
    print("my-information/foundation", r.status_code, r.text[:200])
    assert r.status_code == 200
