# Iter212: reviewer email alerts, follow-up notes, 24-hour waiting count, backup reviewer labels
import asyncio
import io
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PW = "TestPass123!"
ADMIN = "mattsossi@bsossi.com"
ALL_NO = {f"C{i}": "no" for i in range(1, 10)} | {"C10": "not"}
SAFE_INBOX = "delivered@resend.dev"


def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def login(email, pw):
    s = requests.Session()
    assert s.post(f"{API}/auth/login", json={"email": email, "password": pw}).status_code == 200
    return s


def register():
    s = requests.Session()
    email = f"test_sja_{uuid.uuid4().hex[:8]}@test.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": PW, "name": "TEST SJA",
                                             "ack_privacy_notice": True, "consent_sensitive_info": True})
    assert r.status_code in (200, 201), r.text
    s.uid, s.email = r.json()["user"]["user_id"], email
    return s


def amber(s, **kw):
    r = s.post(f"{API}/self-journey/{s.uid}/safety-check", json={"answers": ALL_NO | {"C2": "yes", "X1": "yes"}, **kw})
    assert r.json()["safety"] == "review"


@pytest.fixture(scope="module")
def admin():
    s = login(ADMIN, "AdminPass123!")
    s.post(f"{API}/admin/safety-reviewers", json={"email": ADMIN})
    # Keep the owner's real inbox quiet during tests.
    assert s.put(f"{API}/admin/safety/settings", json={"name": "review_emails", "value": False}).status_code == 200
    yield s
    s.put(f"{API}/admin/safety/settings", json={"name": "review_emails", "value": False})


def review_id_for(admin, uid):
    return [r for r in admin.get(f"{API}/admin/safety/overview").json()["reviews"] if r["user_id"] == uid][0]["review_id"]


class TestAlerts:
    def test_parent_config_hides_reviewer_switch(self, admin):
        s = register()
        cfg = s.get(f"{API}/self-journey/{s.uid}").json()["config"]
        assert set(cfg) == {"branching_safety", "short_coparenting"}
        assert "review_emails" in admin.get(f"{API}/admin/safety/overview").json()["settings"]

    def test_notify_reviewers_unit(self, admin):
        from motor.motor_asyncio import AsyncIOMotorClient
        from safety_review_alerts import notify_reviewers
        calls = []

        async def run(enabled):
            c = AsyncIOMotorClient(os.environ["MONGO_URL"])
            db = c[os.environ["DB_NAME"]]
            await db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": enabled}})
            out = await notify_reviewers(db, send=lambda **kw: calls.append(kw))
            await db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": False}})
            c.close()
            return out
        assert asyncio.run(run(True)) == {"sent": 1, "failed": 0, "skipped": False}
        assert calls == [{"to_email": ADMIN, "link_url": os.environ["PUBLIC_APP_URL"].rstrip("/") + "/admin/safety"}]
        assert asyncio.run(run(False))["skipped"] is True and len(calls) == 1

    def test_email_template_has_no_details(self, monkeypatch):
        import email_service
        sent = {}
        monkeypatch.setattr(email_service, "_send", lambda **kw: sent.update(kw))
        email_service.send_safety_review_waiting(to_email=SAFE_INBOX, link_url="https://x.test/admin/safety")
        assert sent["subject"] == "A safety review is waiting"
        assert sent["text"].startswith("A safety review is waiting.")
        for word in ("amber", "red", "Amber", "Red", "TEST"):
            assert word not in sent["text"]

    def test_end_to_end_amber_and_red_send(self, admin):
        db = mdb()
        before = db.safety_review_alerts.count_documents({})
        db.app_settings.update_one({"key": "safety_reviewers"}, {"$set": {"emails": [SAFE_INBOX]}})
        db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": True}})
        try:
            amber(register())
            red = register()
            assert red.post(f"{API}/self-journey/{red.uid}/safety-check",
                            json={"answers": ALL_NO | {"C4": "old", "X1": "yes"}}).json()["safety"] == "concern"
            green = register()
            assert green.post(f"{API}/self-journey/{green.uid}/safety-check", json={"answers": ALL_NO}).json()["safety"] == "clear"
            for _ in range(20):
                if db.safety_review_alerts.count_documents({}) >= before + 2:
                    break
                time.sleep(0.5)
            time.sleep(1)
            rows = list(db.safety_review_alerts.find({}, {"_id": 0}).sort("at", -1).limit(3))
            assert db.safety_review_alerts.count_documents({}) == before + 2  # amber + red, not green
            assert set(rows[0]) == {"at", "kind", "sent", "failed"} and rows[0]["kind"] == "new"
            # One attempt per reviewer per new review, delivered by managed email.
            assert all(r["sent"] == 1 and r["failed"] == 0 for r in rows[:2])
        finally:
            db.app_settings.update_one({"key": "safety_reviewers"}, {"$set": {"emails": [ADMIN]}})
            db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": False}})


class TestWaiting:
    def test_over_24h(self, admin):
        db = mdb()
        w = admin.get(f"{API}/admin/safety/waiting").json()
        rid = f"rev_TEST_{uuid.uuid4().hex[:8]}"
        db.safety_reviews.insert_one({"review_id": rid, "user_id": f"test_old_{rid}", "tier": "amber", "answers": {},
                                      "flags": {}, "note": None, "contact": {}, "status": "pending",
                                      "created_at": (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()})
        try:
            w2 = admin.get(f"{API}/admin/safety/waiting").json()
            assert w2["amber_waiting"] == w["amber_waiting"] + 1 and w2["over_24h"] == w["over_24h"] + 1
            assert w2["over_24h"] == db.safety_reviews.count_documents({"status": "pending", "created_at": {
                "$lt": (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()}})
        finally:
            # Soft-close the synthetic row so it drops out of every list (no hard delete).
            db.safety_reviews.update_one({"review_id": rid}, {"$set": {"status": "test_closed"}})
        s = register()
        amber(s)
        w3 = admin.get(f"{API}/admin/safety/waiting").json()
        assert w3["over_24h"] == w["over_24h"] and w3["amber_waiting"] == w["amber_waiting"] + 1


class TestNotes:
    def test_notes_on_waiting_and_decided(self, admin):
        s = register()
        amber(s, note="TEST parent note", contact={"channel": "Email", "best_times": "eve", "voicemail": True})
        rid = review_id_for(admin, s.uid)
        url = f"{API}/admin/safety/reviews/{rid}/notes"
        assert admin.post(url, json={"text": "abc"}).status_code == 400
        assert admin.post(f"{API}/admin/safety/reviews/rev_nope/notes", json={"text": "TEST note here"}).status_code == 404
        assert admin.post(url, json={"text": "TEST first follow-up note"}).status_code == 200
        ov = admin.get(f"{API}/admin/safety/overview").json()
        row = [r for r in ov["reviews"] if r["review_id"] == rid][0]
        assert [n["text"] for n in row["notes"]] == ["TEST first follow-up note"] and row["notes"][0]["by"] == ADMIN
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST keep"}).status_code == 200
        assert admin.post(url, json={"text": "TEST note after decision"}).status_code == 200
        ov = admin.get(f"{API}/admin/safety/overview").json()
        assert not any(r["review_id"] == rid for r in ov["reviews"])
        d = [r for r in ov["decided"] if r["review_id"] == rid][0]
        assert d["decision"] == "Amber review: kept on standard path" and d["decision_note"] == "TEST keep" and d["decided_by"] == ADMIN
        assert [n["text"] for n in d["notes"]] == ["TEST first follow-up note", "TEST note after decision"]
        assert any(r["action"] == "Follow-up note added" and r["reason"] == "TEST note after decision" for r in ov["log"])
        # No edit / delete routes
        assert admin.put(url, json={"text": "TEST edit"}).status_code == 405
        assert admin.delete(url).status_code == 405
        # Parents never see notes
        mine = s.get(f"{API}/me/export").json()
        assert "safety_review_notes" not in mine.get("collections", {}) and "TEST first follow-up note" not in str(mine)
        r = admin.post(f"{API}/admin/safety/export", json={"email": s.email, "verified": True, "how": "TEST phone call back"})
        from pypdf import PdfReader
        text = "".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r.content)).pages)
        assert "TEST first follow-up note" not in text and "TEST note after decision" not in text and "TEST keep" not in text

    def test_non_reviewer_cannot_note(self, admin):
        p = login("parent3@test.com", PW)
        assert p.post(f"{API}/admin/safety/reviews/rev_x/notes", json={"text": "TEST hello there"}).status_code == 403


class TestBackupReviewer:
    def test_owner_and_backup_labels(self, admin):
        d = admin.post(f"{API}/admin/safety-reviewers", json={"email": "test_backup@test.com"}).json()
        try:
            roles = {r["email"]: r["is_owner"] for r in d["reviewers"]}
            assert roles[ADMIN] is True and roles["test_backup@test.com"] is False
        finally:
            admin.delete(f"{API}/admin/safety-reviewers/test_backup@test.com")
