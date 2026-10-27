"""Hourly Align live-site check + owner-only Align test send log (iteration 185)."""
import asyncio
import os
import time

import requests
from dotenv import dotenv_values

ENV = dotenv_values("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


class FakeColl:
    def __init__(self):
        self.doc, self.rows = None, []

    async def find_one(self, *_a, **_k):
        return dict(self.doc) if self.doc else None

    async def update_one(self, _q, upd, upsert=False):
        self.doc = {**(self.doc or {}), **upd["$set"]}

    async def insert_one(self, row):
        self.rows.append(row)


class FakeDb(dict):
    def __missing__(self, key):
        self[key] = FakeColl()
        return self[key]


def _login(email, password):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": password}, timeout=20)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_cron_needs_auth_and_records_a_check():
    assert requests.post(f"{BASE}/cron/align-live-check", timeout=20).status_code == 401
    r = requests.post(f"{BASE}/cron/align-live-check", headers={"Authorization": f"Bearer {ENV['WEBHOOK_CRON_SECRET']}"}, timeout=20)
    assert r.status_code == 200 and r.json()["enqueued"] == "align-live-check"
    admin = _login("mattsossi@bsossi.com", "AdminPass123!")
    for _ in range(15):
        state = requests.get(f"{BASE}/analytics/admin/align-test-log", headers=admin, timeout=20).json()["live_check"]
        if state.get("last_checked_at"):
            break
        time.sleep(2)
    assert state.get("last_checked_at") and "last_status" in state


def test_log_page_is_admin_only():
    parent = _login("parent1@test.com", "TestPass123!")
    assert requests.get(f"{BASE}/analytics/admin/align-test-log", headers=parent, timeout=20).status_code == 403
    admin = _login("mattsossi@bsossi.com", "AdminPass123!")
    d = requests.get(f"{BASE}/analytics/admin/align-test-log", headers=admin, timeout=20).json()
    assert set(d) == {"live_check", "sends"} and isinstance(d["sends"], list)


def test_emails_owner_once_when_site_answers(monkeypatch):
    import align_live_check as alc

    db, sent, replies = FakeDb(), [], iter([503, 404, 404])

    async def fake_probe():
        return next(replies)

    monkeypatch.setattr(alc, "probe", fake_probe)
    monkeypatch.setattr(alc, "_email_owner", lambda status: sent.append(status) or True)
    first = asyncio.run(alc.run_check(db))
    assert first["up"] is False and not sent and "notified_at" not in db[alc.STATE].doc
    asyncio.run(alc.run_check(db))
    assert sent == [404] and db[alc.STATE].doc["notified_at"] and db[alc.STATE].doc["back_at"]
    asyncio.run(alc.run_check(db))
    assert sent == [404]  # only the first time


def test_network_error_counts_as_down(monkeypatch):
    import align_live_check as alc

    db = FakeDb()

    async def fake_probe():
        return "ConnectTimeout"

    monkeypatch.setattr(alc, "probe", fake_probe)
    monkeypatch.setattr(alc, "_email_owner", lambda status: (_ for _ in ()).throw(AssertionError("no email")))
    assert asyncio.run(alc.run_check(db))["up"] is False


def test_send_log_keeps_only_time_sender_status_and_short_reply():
    import align_live_check as alc

    db = FakeDb()
    asyncio.run(alc.log_test_send(db, sender="Test mother", status=200,
                                  reply={"ok": True, "case_status": "foundation", "content": "SECRET STATEMENT", "token": "t"}))
    row = db[alc.SEND_LOG].rows[0]
    assert set(row) == {"at", "sender", "http_status", "reply"} and row["sender"] == "Test mother"
    assert row["reply"] == {"ok": "True", "case_status": "foundation"} and "SECRET" not in str(row)
