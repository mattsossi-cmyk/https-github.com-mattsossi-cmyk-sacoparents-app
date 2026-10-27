"""Statement card Save / Save and share (iteration 190): saved only on Save, own account only, exact Align preview, OFF switch."""
import asyncio
import os

import httpx
import pytest
import requests
from dotenv import load_dotenv
from foundation_share_env import OFF_ONLY, SENDING_ON

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
ALIGN_KEYS = {"child_name", "shared_purpose", "vision", "strengths", "child_may_need", "future", "parent_commitment",
              "priorities", "needs", "concerns", "wellness_tech", "commitments", "goals"}
CARD = {"child": "A.", "needs": "TEST_ITER190 calm mornings\nSteady bedtimes", "values": "Kindness\nHonesty",
        "commit": "to be on time", "wellness": "keep the counselor in the loop", "classes": "a co-parenting class",
        "support": "encourage calls", "communicate": "brief and friendly"}


def _session(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    assert r.status_code == 200
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


@pytest.fixture()
def pair():
    p1, p2 = _session("parent1@test.com"), _session("parent2@test.com")
    r1 = p1.get(f"{BASE}/foundation-status/me", timeout=20).json()["my_role"]
    r2 = p2.get(f"{BASE}/foundation-status/me", timeout=20).json()["my_role"]
    before = p1.get(f"{BASE}/foundation-card/me", timeout=20).json()
    if r2 == "mother":
        p2.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20)
    p1.put(f"{BASE}/case-role/me", json={"role": "mother"}, timeout=20)
    yield p1, p2
    p1.delete(f"{BASE}/foundation-card/me", timeout=20)
    if before.get("saved_at"):
        p1.put(f"{BASE}/foundation-card/me", json={"values": before["values"]}, timeout=20)
    p1.put(f"{BASE}/case-role/me", json={"role": r1}, timeout=20)
    p2.put(f"{BASE}/case-role/me", json={"role": r2}, timeout=20)


def test_needs_sign_in():
    assert requests.get(f"{BASE}/foundation-card/me", timeout=20).status_code == 401
    assert requests.get(f"{BASE}/foundation-card/me/align-preview", timeout=20).status_code == 401
    assert requests.post(f"{BASE}/foundation-card/me/share", timeout=20).status_code == 401


def test_saved_only_on_save_own_account_only_and_clear_deletes(pair):
    p1, p2 = pair
    p1.delete(f"{BASE}/foundation-card/me", timeout=20)
    assert p1.get(f"{BASE}/foundation-card/me", timeout=20).json()["saved_at"] is None
    long = {**CARD, "child": "x" * 200, "needs": "y" * 900, "unknown": "dropped"}
    r = p1.put(f"{BASE}/foundation-card/me", json={"values": long}, timeout=20)
    assert r.status_code == 200 and r.json()["saved_at"]
    got = p1.get(f"{BASE}/foundation-card/me", timeout=20)
    assert "no-store" in got.headers.get("cache-control", "")
    v = got.json()["values"]
    assert len(v["child"]) == 80 and len(v["needs"]) == 400 and "unknown" not in v
    assert "TEST_ITER190" not in p2.get(f"{BASE}/foundation-card/me", timeout=20).text
    empty = {k: "" for k in CARD}
    assert p1.put(f"{BASE}/foundation-card/me", json={"values": empty}, timeout=20).json()["saved_at"] is None
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    assert p1.delete(f"{BASE}/foundation-card/me", timeout=20).json() == {"deleted": True}
    assert p1.get(f"{BASE}/foundation-card/me", timeout=20).json()["saved_at"] is None


def test_preview_is_exactly_what_would_be_sent_without_personal_details(pair):
    p1, _ = pair
    p1.delete(f"{BASE}/foundation-card/me", timeout=20)
    assert p1.get(f"{BASE}/foundation-card/me/align-preview", timeout=20).status_code == 400
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    r = p1.get(f"{BASE}/foundation-card/me/align-preview", timeout=20)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["title"].endswith("Mother's Foundation Statement")
    assert "Steady bedtimes" in d["content"] and "relationship with their dad" in d["content"]
    assert set(d["fields"]) <= ALIGN_KEYS
    assert d["fields"]["needs"][-1].endswith("Steady bedtimes") and len(d["fields"]["commitments"]) == 4
    assert "parent1@test.com" not in r.text and "case_id" not in r.text and "token" not in d


@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_share_marks_finished_but_sends_nothing_while_off(pair):
    p1, _ = pair
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    assert p1.get(f"{BASE}/foundation-card/me/align-preview", timeout=20).json()["sending_on"] is False
    before = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["shared_at"]
    r = p1.post(f"{BASE}/foundation-card/me/share", timeout=20)
    assert r.status_code == 409 and "Nothing was sent" in r.json()["detail"]
    assert p1.get(f"{BASE}/foundation-card/me", timeout=20).json()["finished_at"]
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["shared_at"] == before


def test_card_body_mapping_and_test_marking(monkeypatch):
    import foundation_align_share as fas
    import foundation_card_routes as fcr

    body = fcr.card_body("tok", "father", CARD, "2026-10-27T15:04:05Z", test=False)
    fs = body["foundation_statement"]
    assert body["token"] == "tok" and body["status"] == "foundation" and set(body) == {"token", "status", "foundation_statement"}
    assert fs["title"] == "Father's Foundation Statement" and "relationship with their mom" in fs["content"]
    assert set(fs["fields"]) <= ALIGN_KEYS and fs["fields"]["priorities"] == ["Kindness", "Honesty"]
    test = fcr.card_body("tok", "father", CARD, None, test=True)["foundation_statement"]
    assert test["title"].startswith("TEST") and test["content"].startswith("TEST CASE")
    assert all(x.startswith("TEST: ") for v in test["fields"].values() for x in (v if isinstance(v, list) else [v]))

    seen = {}

    def handler(request):
        seen.update(url=str(request.url), key=request.headers.get("x-integration-key"))
        return httpx.Response(200, json={"ok": True})

    real = httpx.AsyncClient
    monkeypatch.setattr(fas.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setenv("ALIGN_CASE_UPDATE_URL", "https://align.example.test")
    monkeypatch.setenv("INTEGRATION_SHARED_SECRET", "unit-test-only")
    assert asyncio.run(fas._post(body)).status_code == 200
    assert seen == {"url": "https://align.example.test/api/integrations/case-update", "key": "unit-test-only"}
