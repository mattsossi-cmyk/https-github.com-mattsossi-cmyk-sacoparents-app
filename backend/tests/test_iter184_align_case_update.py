"""Foundation Statement -> Align case-update (iteration 184): invitation code storage, OFF switch and the request shape."""
import asyncio
import os

import httpx
import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
CODE = "TESTALIGNtok_184-abc"
ALIGN_KEYS = {"child_name", "shared_purpose", "vision", "strengths", "child_may_need", "future", "parent_commitment",
              "priorities", "needs", "concerns", "wellness_tech", "commitments", "goals"}


def _session(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    assert r.status_code == 200
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


def _share_doc(uid):
    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        return await db.foundation_align_shares.find_one({"user_id": uid}, {"_id": 0})
    return asyncio.run(go())


@pytest.fixture()
def p1():
    s = _session("parent1@test.com")
    before = s.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    s.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER184 goals", "child_info": "A."}}, timeout=20)
    s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    yield s
    s.delete(f"{BASE}/foundation-share/align/token", timeout=20)
    s.put(f"{BASE}/foundation-builder/me", json={"fields": before.get("fields") or {}}, timeout=20)
    s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)


@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_code_is_saved_encrypted_never_returned_and_sending_stays_off(p1):
    uid = p1.get(f"{BASE}/auth/me", timeout=20).json().get("user_id")
    p1.delete(f"{BASE}/foundation-share/align/token", timeout=20)
    st = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert st["can_share"] is True and st["has_token"] is False and st["sending_on"] is False
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409 and "Nothing was sent" in r.json()["detail"]  # off wins, even without a code
    assert p1.put(f"{BASE}/foundation-share/align/token", json={"token": "bad code!!"}, timeout=20).status_code == 400
    assert p1.put(f"{BASE}/foundation-share/align/token", json={"token": "abc"}, timeout=20).status_code == 422
    assert p1.put(f"{BASE}/foundation-share/align/token", json={"token": CODE}, timeout=20).json() == {"has_token": True}
    st = p1.get(f"{BASE}/foundation-share/align", timeout=20)
    assert st.json()["has_token"] is True and CODE not in st.text
    if uid:
        doc = _share_doc(uid)
        assert doc.get("align_token_enc") and CODE not in str(doc)
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409 and "Nothing was sent" in r.json()["detail"]
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["shared_at"] is None
    assert p1.delete(f"{BASE}/foundation-share/align/token", timeout=20).json() == {"has_token": False}


def test_other_parent_cannot_see_or_use_my_code(p1):
    p1.put(f"{BASE}/foundation-share/align/token", json={"token": CODE}, timeout=20)
    p2 = _session("parent2@test.com")
    st = p2.get(f"{BASE}/foundation-share/align", timeout=20)
    assert st.json()["has_token"] is False and CODE not in st.text


def test_request_goes_to_case_update_with_integration_key_header(monkeypatch):
    import foundation_align_share as fas

    seen = {}

    def handler(request):
        seen.update(url=str(request.url), key=request.headers.get("x-integration-key"), body=request.read())
        return httpx.Response(200, json={"ok": True, "case_status": "foundation"})

    real = httpx.AsyncClient
    monkeypatch.setattr(fas.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setenv("ALIGN_CASE_UPDATE_URL", "https://align.example.test/api/integrations/case-update")
    monkeypatch.setenv("INTEGRATION_SHARED_SECRET", "unit-test-only")
    body = fas.case_update_body("tok", "father", {"child_info": "A.", "co_values": "Respect\nHonesty"}, "2026-10-27T15:04:05Z")
    r = asyncio.run(fas._post(body))
    assert r.status_code == 200
    assert seen["url"].endswith("/api/integrations/case-update") and seen["key"] == "unit-test-only"
    assert set(body["foundation_statement"]["fields"]) <= ALIGN_KEYS
    assert body["foundation_statement"]["fields"]["priorities"] == ["Respect", "Honesty"]
    assert body["foundation_statement"]["title"] == "Father's Foundation Statement"
