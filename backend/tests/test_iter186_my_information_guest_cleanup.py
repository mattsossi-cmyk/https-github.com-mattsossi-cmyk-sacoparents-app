"""Download my information (GET /api/me/information) and the daily guest cleanup (iteration 186)."""
import asyncio
import os
import uuid
from datetime import datetime, timedelta, timezone

import requests
from dotenv import dotenv_values, load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _login(email, password="TestPass123!"):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": password}, timeout=20)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _db():
    return AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def test_information_needs_sign_in_and_has_no_secrets():
    assert requests.get(f"{BASE}/me/information", timeout=20).status_code in (401, 403)
    h = _login("parent1@test.com")
    r = requests.get(f"{BASE}/me/information", headers=h, timeout=30)
    assert r.status_code == 200 and "no-store" in r.headers.get("cache-control", "")
    d = r.json()
    assert set(d) == {"exported_at", "account", "sections"} and d["account"]["email"] == "parent1@test.com"
    text = r.text
    for bad in ('"hashed_password"', '"align_token_enc"', '"session_token"', '"_id"'):
        assert bad not in text, bad
    assert "user_sessions" not in d["sections"] and "users" not in d["sections"]


def test_information_is_only_my_own():
    me = requests.get(f"{BASE}/me/information", headers=_login("parent1@test.com"), timeout=30).json()
    other = requests.get(f"{BASE}/me/information", headers=_login("parent2@test.com"), timeout=30).json()
    assert other["account"]["email"] == "parent2@test.com"
    assert "parent1@test.com" not in str(other["account"])
    assert me["account"]["user_id"] != other["account"]["user_id"]


def test_clean_drops_secret_fields():
    from account_export import clean

    out = clean({"_id": 1, "name": "A", "hashed_password": "x", "align_token_enc": "y", "nested": {"reset_token": "z", "ok": 1},
                 "when": datetime(2026, 10, 27, tzinfo=timezone.utc), "file": b"abc"})
    assert out == {"name": "A", "nested": {"ok": 1}, "when": "2026-10-27T00:00:00+00:00", "file": "(file)"}


def test_expired_guests_are_deleted_and_others_kept():
    from guest_cleanup import purge_expired_guests

    now = datetime.now(timezone.utc)
    old, fresh, real = (f"guest_t186{uuid.uuid4().hex[:6]}" for _ in range(3))

    async def go():
        db = _db()
        await db.users.insert_many([
            {"user_id": old, "email": f"{old}@demo.local", "is_guest": True, "guest_expires_at": (now - timedelta(days=1)).isoformat()},
            {"user_id": fresh, "email": f"{fresh}@demo.local", "is_guest": True, "guest_expires_at": (now + timedelta(days=300)).isoformat()},
            {"user_id": real, "email": f"{real}@example.test", "guest_expires_at": (now - timedelta(days=1)).isoformat()},
        ])
        await db.journal_entries.insert_one({"user_id": old, "text": "TEST_ITER186 guest note"})
        try:
            n = await purge_expired_guests(db)
            left = {u["user_id"] async for u in db.users.find({"user_id": {"$in": [old, fresh, real]}}, {"user_id": 1})}
            notes = await db.journal_entries.count_documents({"user_id": old})
            return n, left, notes
        finally:
            await db.users.delete_many({"user_id": {"$in": [old, fresh, real]}})
            await db.journal_entries.delete_many({"user_id": old})

    n, left, notes = asyncio.run(go())
    assert n >= 1 and left == {fresh, real} and notes == 0
