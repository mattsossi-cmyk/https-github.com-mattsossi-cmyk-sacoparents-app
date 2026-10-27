"""Iteration 179 (testing agent): Align share status/token/POST checks, who_sees wording, auth, body contract."""
import asyncio
import os

import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
CODE = "TESTALIGNtok_179-xyz"
WHO = ("Only you will see it on SA CoParents Align until you choose to include it in your case there; "
       "the professionals on your case and your co-parent won't see it before then.")
FORBIDDEN = {"parent", "role", "author", "parent_email", "case_id"}
ALIGN_KEYS = {"child_name", "shared_purpose", "vision", "strengths", "child_may_need", "future", "parent_commitment",
              "priorities", "needs", "concerns", "wellness_tech", "commitments", "goals"}


def _session(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    assert r.status_code == 200
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


def _doc(uid):
    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        return await db.foundation_align_shares.find_one({"user_id": uid}, {"_id": 0})
    return asyncio.run(go())


@pytest.fixture()
def p1():
    s = _session("parent1@test.com")
    before = s.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    yield s
    s.delete(f"{BASE}/foundation-share/align/token", timeout=20)
    s.put(f"{BASE}/foundation-builder/me", json={"fields": before.get("fields") or {}}, timeout=20)
    s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)


# Auth
@pytest.mark.parametrize("method,path", [("get", "/foundation-share/align"), ("post", "/foundation-share/align"),
                                         ("put", "/foundation-share/align/token"), ("delete", "/foundation-share/align/token")])
def test_auth_required(method, path):
    r = getattr(requests, method)(f"{BASE}{path}", json={"token": CODE}, timeout=20)
    assert r.status_code == 401


# Status shape + wording
@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_status_shape_and_who_sees(p1):
    r = p1.get(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 200 and "no-store" in r.headers.get("cache-control", "")
    d = r.json()
    assert set(d) == {"can_share", "sending_on", "shared_at", "has_token", "who_sees"}
    assert d["sending_on"] is False and d["who_sees"] == WHO


# Not finished -> 400
def test_not_finished_is_400(p1):
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 400 and "finished" in r.json()["detail"]


# Token validation edge cases
@pytest.mark.parametrize("tok,code", [("bad code!!", 400), ("abc", 422), ("a" * 201, 422), ("abc/def", 400),
                                      ("abcdef", 200), ("A.b_c~d-9", 200), ("x" * 200, 200)])
def test_token_validation(p1, tok, code):
    r = p1.put(f"{BASE}/foundation-share/align/token", json={"token": tok}, timeout=20)
    assert r.status_code == code
    if code == 200:
        assert r.json() == {"has_token": True} and tok not in r.text


# Finished + code -> 409 off, shared_at null, raw code nowhere
@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_finished_with_code_409_and_never_returned(p1):
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER179 goals"}}, timeout=20)
    assert p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code == 200
    assert p1.put(f"{BASE}/foundation-share/align/token", json={"token": CODE}, timeout=20).status_code == 200
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409 and r.json()["detail"] == "Sharing with Align is switched off right now. Nothing was sent."
    for path in ("/foundation-share/align", "/foundation-builder/me", "/foundation-status/me", "/auth/me"):
        assert CODE not in p1.get(f"{BASE}{path}", timeout=20).text
    st = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert st["has_token"] is True and st["shared_at"] is None and st["can_share"] is True
    uid = p1.get(f"{BASE}/auth/me", timeout=20).json()["user_id"]
    doc = _doc(uid)
    assert doc.get("align_token_enc") and CODE not in str(doc) and "shared_at" not in doc
    # parent2 isolation
    p2 = _session("parent2@test.com")
    assert p2.get(f"{BASE}/foundation-share/align", timeout=20).json()["has_token"] is False
    # delete
    assert p1.delete(f"{BASE}/foundation-share/align/token", timeout=20).json() == {"has_token": False}
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["has_token"] is False
    assert not (_doc(uid) or {}).get("align_token_enc")


# Contract body: no identity keys, allowed fields only, content <= 5000
def test_case_update_body_contract():
    import sys
    sys.path.insert(0, "/app/backend")
    import foundation_align_share as fas
    fields = {"child_info": "A.", "statement": "S", "core_goals": "- one\n2) two", "child_needs": "x" * 6000,
              "co_values": "Respect", "commitments": "I will"}
    body = fas.case_update_body("tok", "mother", fields, "2026-01-01T00:00:00Z")
    assert set(body) == {"token", "status", "foundation_statement"} and body["status"] == "foundation"
    fs = body["foundation_statement"]
    assert set(fs) == {"completed_at", "title", "content", "fields"}
    assert len(fs["content"]) <= 5000 and fs["title"] == "Mother's Foundation Statement"
    assert set(fs["fields"]) <= ALIGN_KEYS and not (FORBIDDEN & set(fs["fields"]))
    assert fs["fields"]["goals"] == ["one", "two"]
    assert not FORBIDDEN & set(str(body).split("'"))
