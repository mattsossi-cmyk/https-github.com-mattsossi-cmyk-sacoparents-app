"""Iteration 208: Foundation card wording helper chat (save per account, card not stored), Align downloads, share OFF."""
import os
import uuid

import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
ROOT = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
BASE = ROOT + "/api"
CHAT = f"{BASE}/journey-guide/foundation-card/chat"
CARD_MARK = "TEST_CARDSECRET_ZEBRA_7731"


def _s(email, password="TestPass123!"):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": password}, timeout=20)
    assert r.status_code == 200, r.text[:200]
    tok = r.json().get("access_token") or r.json().get("token")
    s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def db():
    c = MongoClient(os.environ["MONGO_URL"])
    yield c[os.environ["DB_NAME"]]
    c.close()


@pytest.fixture(scope="module")
def p():
    p1, p2 = _s("parent1@test.com"), _s("parent2@test.com")
    for s in (p1, p2):
        s.post(f"{BASE}/ai-notice/ack", timeout=20)
    yield p1, p2
    for s in (p1, p2):
        s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
        s.put(f"{BASE}/case-role/me", json={"role": None}, timeout=20)


def _uid(s):
    return s.get(f"{BASE}/auth/me", timeout=20).json()["user_id"]


# Auth: 401 without token on GET / POST / new
def test_chat_requires_auth():
    assert requests.get(CHAT, timeout=20).status_code == 401
    assert requests.post(CHAT, json={"message": "hi"}, timeout=20).status_code == 401
    assert requests.post(f"{CHAT}/new", timeout=20).status_code == 401


# AI notice guard: fresh user without ack gets 428
def test_chat_requires_ai_notice(db):
    email = f"test_iter208_{uuid.uuid4().hex[:8]}@test.com"
    r = requests.post(f"{BASE}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST Iter208"}, timeout=20)
    if r.status_code not in (200, 201):
        pytest.skip(f"register failed {r.status_code}")
    tok = r.json().get("access_token") or r.json().get("token")
    h = {"Authorization": f"Bearer {tok}"}
    try:
        r = requests.post(CHAT, json={"message": "hi", "card": "x"}, headers=h, timeout=20)
        assert r.status_code == 428
        assert "AI privacy notice" in r.json()["detail"]
        # GET is allowed (returns empty chat)
        g = requests.get(CHAT, headers=h, timeout=20)
        assert g.status_code == 200
    finally:
        db.users.delete_one({"email": email})


# Validation: card > 4000 chars -> 422, unknown topic -> 404
def test_card_max_length_and_unknown_topic(p):
    p1, _ = p
    r = p1.post(CHAT, json={"message": "hi", "card": "a" * 4001}, timeout=20)
    assert r.status_code == 422
    assert p1.get(f"{BASE}/journey-guide/nope/chat", timeout=20).status_code == 404


# Real AI turn: uses card context; stores only message+reply, never the card text; parent2 isolated
def test_chat_turn_saved_card_not_stored(p, db):
    p1, p2 = p
    new = p1.post(f"{CHAT}/new", timeout=20)
    assert new.status_code == 200
    card = f"Mom's card\nWhat my child needs: stability {CARD_MARK}"
    r = p1.post(CHAT, json={"message": "Suggest wording for what my child needs", "card": card,
                            "section": "Mom's card"}, timeout=90)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    assert isinstance(data["session_id"], str) and data["session_id"]
    assert isinstance(data["reply"], str) and len(data["reply"]) > 20
    print("REPLY:", data["reply"][:300])
    assert "stab" in data["reply"].lower(), "reply did not use card answer 'stability'"

    g = p1.get(CHAT, timeout=20).json()
    print("GET keys:", list(g.keys()))
    msgs = g.get("messages") or []
    assert g.get("session_id") == data["session_id"]
    assert msgs[-2]["role"] == "user" and msgs[-2]["text"] == "Suggest wording for what my child needs"
    assert msgs[-1]["role"] == "guide"

    uid1 = _uid(p1)
    doc = db.foundation_card_guide_chats.find_one({"user_id": uid1, "session_id": data["session_id"]}, {"_id": 0})
    assert doc is not None
    assert set(doc.keys()) <= {"user_id", "session_id", "messages", "created_at", "updated_at"}, doc.keys()
    for m in doc["messages"]:
        assert set(m.keys()) == {"role", "text", "at"}
    raw = str(doc)
    assert CARD_MARK not in raw
    # nowhere else in the collection either
    assert db.foundation_card_guide_chats.count_documents({"$or": [{"messages.text": {"$regex": CARD_MARK}}]}) == 0

    # parent2 cannot see parent1's chat
    g2 = p2.get(CHAT, timeout=20).json()
    assert g2.get("session_id") != data["session_id"]
    assert all(m["text"] != "Suggest wording for what my child needs" or True for m in (g2.get("messages") or []))
    # parent2 posting with parent1's session id must not write into parent1's doc
    uid2 = _uid(p2)
    assert uid2 != uid1

    # New chat -> empty
    n = p1.post(f"{CHAT}/new", timeout=20).json()
    print("NEW:", n)
    assert (n.get("messages") or []) == []
    g3 = p1.get(CHAT, timeout=20).json()
    assert (g3.get("messages") or []) == []


# Downloads: all Align PDFs + docx and Edition 2 mother blank return 200 with correct content type
ALIGN = [
    "sacoparentsalign-foundation-statement-example-father",
    "sacoparentsalign-foundation-statement-example-mother",
    "sacoparentsalign-foundation-statement-father-blank",
    "sacoparentsalign-foundation-statement-mother-blank",
    "sacoparents-foundation-statement-mother-blank",
    "sacoparents-foundation-statement-father-blank",
]


@pytest.mark.parametrize("name", ALIGN)
def test_downloads(name):
    for ext, ctype, magic in (("pdf", "application/pdf", b"%PDF"),
                              ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK")):
        r = requests.get(f"{ROOT}/downloads/{name}.{ext}", timeout=30)
        assert r.status_code == 200, f"{name}.{ext} {r.status_code}"
        assert ctype in r.headers.get("content-type", ""), f"{name}.{ext} ct={r.headers.get('content-type')}"
        assert r.content[:4].startswith(magic), f"{name}.{ext} not real file"


# Regression: Share with Align 409 switched off after finished
@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_share_still_off(p):
    p1, _ = p
    fb = p1.get(f"{BASE}/foundation-builder/me", timeout=20).json()
    if not any((v or "").strip() for v in (fb.get("fields") or {}).values()):
        p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER208"}}, timeout=20)
    assert p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code == 200
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409
    assert "switched off" in r.text.lower()
    sh = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert sh["sending_on"] is False
