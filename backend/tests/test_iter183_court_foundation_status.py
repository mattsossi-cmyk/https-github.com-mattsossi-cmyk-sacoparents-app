# Iter183: court checklist card4 + requested assessment status for Foundation follow statement status (not_started/started/finished)
import os

import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = "TestPass123!"


@pytest.fixture(scope="module")
def s2():
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": "parent2@test.com", "password": PW}, timeout=20)
    assert r.status_code == 200
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    orig = s.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    orig_req = s.get(f"{BASE}/court-path/requested", timeout=20).json()
    yield s
    s.put(f"{BASE}/foundation-builder/me", json={"fields": orig.get("fields") or {}}, timeout=20)
    s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    keys = orig_req.get("keys") if isinstance(orig_req, dict) else None
    if keys is not None:
        s.put(f"{BASE}/court-path/requested", json={"keys": keys}, timeout=20)


def card4(s):
    r = s.post(f"{BASE}/court-path/checklist", timeout=20)
    assert r.status_code == 200
    data = r.json()
    found = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("key") == "card4" or o.get("id") == "card4":
                found.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(data)
    assert found, f"card4 not in checklist: {list(data.keys())}"
    return found[0]


def test_states(s2):
    s = s2
    s.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    c = card4(s)
    print("empty:", c)
    assert c["status"] == "todo"

    s.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_goal"}}, timeout=20)
    c = card4(s)
    print("started:", c)
    assert c["status"] == "in_progress"
    assert "not marked finished yet" in c.get("detail", "")

    r = s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    assert r.status_code == 200 and r.json()["finished_at"]
    c = card4(s)
    print("finished:", c)
    assert c["status"] == "done"
    assert c.get("detail", "").startswith("Finished")

    # clearing unfinishes
    r = s.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    assert r.status_code == 200
    assert not r.json().get("finished_at")
    c = card4(s)
    assert c["status"] == "todo"


@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_share_align_409(s2):
    s = s2
    s.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_goal"}}, timeout=20)
    s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    r = s.post(f"{BASE}/foundation-share/align", timeout=20)
    print(r.status_code, r.text[:200])
    assert r.status_code == 409
    assert "switched off" in r.text.lower()
