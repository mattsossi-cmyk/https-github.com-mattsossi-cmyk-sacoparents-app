# Iter214: managed email, red-case escalation (once per case, backups or owner), "Send me a test alert"
import asyncio
import os
import sys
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


def mdb():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def login(email, pw):
    s = requests.Session()
    assert s.post(f"{API}/auth/login", json={"email": email, "password": pw}).status_code == 200
    return s


@pytest.fixture(scope="module")
def admin():
    s = login(ADMIN, "AdminPass123!")
    s.post(f"{API}/admin/safety-reviewers", json={"email": ADMIN})
    yield s
    mdb().app_settings.update_one({"key": "safety_reviewers"}, {"$set": {"emails": [ADMIN]}})
    mdb().app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": False}})


def red_row(hours, status="open", tier="red"):
    rid = f"rev_TEST_esc_{uuid.uuid4().hex[:8]}"
    mdb().safety_reviews.insert_one({"review_id": rid, "user_id": f"test_esc_{rid}", "tier": tier, "answers": {}, "flags": {},
                                     "note": None, "contact": {}, "status": status,
                                     "created_at": (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()})
    return rid


def close(*rids):
    mdb().safety_reviews.update_many({"review_id": {"$in": list(rids)}}, {"$set": {"status": "test_closed"}})


def run_escalation(enabled=True):
    from motor.motor_asyncio import AsyncIOMotorClient
    from safety_review_alerts import escalate_red
    calls = []

    async def go():
        c = AsyncIOMotorClient(os.environ["MONGO_URL"])
        db = c[os.environ["DB_NAME"]]
        await db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": enabled}})
        out = await escalate_red(db, send=lambda **kw: calls.append(kw["to_email"]))
        await db.app_settings.update_one({"key": "journey"}, {"$set": {"review_emails": False}})
        c.close()
        return out
    return asyncio.run(go()), calls


class TestEscalation:
    def test_once_per_case_owner_when_no_backup(self, admin):
        run_escalation()  # drain older preview red cases first
        old, young, amber_old = red_row(30), red_row(5), red_row(30, status="pending", tier="amber")
        try:
            out, calls = run_escalation()
            assert out["cases"] == 1 and calls == [ADMIN]  # only the 30h red one; no backup -> owner
            doc = mdb().safety_reviews.find_one({"review_id": old})
            assert doc["escalated_at"]
            assert not mdb().safety_reviews.find_one({"review_id": young}).get("escalated_at")
            assert not mdb().safety_reviews.find_one({"review_id": amber_old}).get("escalated_at")
            out2, calls2 = run_escalation()
            assert out2["cases"] == 0 and calls2 == []  # once per case
            row = [r for r in admin.get(f"{API}/admin/safety/overview").json()["reviews"] if r["review_id"] == old][0]
            assert row["escalated_at"] == doc["escalated_at"]
        finally:
            close(old, young, amber_old)

    def test_backups_get_it_not_owner(self, admin):
        run_escalation()
        mdb().app_settings.update_one({"key": "safety_reviewers"}, {"$set": {"emails": [ADMIN, "test_backup_a@test.com", "test_backup_b@test.com"]}})
        rid = red_row(26)
        try:
            out, calls = run_escalation()
            assert out["cases"] == 1 and sorted(calls) == ["test_backup_a@test.com", "test_backup_b@test.com"]
            log = mdb().safety_review_alerts.find_one({"kind": "escalation"}, {"_id": 0}, sort=[("at", -1)])
            assert set(log) == {"at", "kind", "sent", "failed"} and log["sent"] == 2
        finally:
            mdb().app_settings.update_one({"key": "safety_reviewers"}, {"$set": {"emails": [ADMIN]}})
            close(rid)

    def test_switch_off_skips_and_does_not_claim(self, admin):
        run_escalation()
        rid = red_row(40)
        try:
            out, calls = run_escalation(enabled=False)
            assert out["skipped"] is True and calls == []
            assert not mdb().safety_reviews.find_one({"review_id": rid}).get("escalated_at")
        finally:
            close(rid)

    def test_cron_endpoint_auth(self):
        assert requests.post(f"{API}/cron/align-live-check").status_code == 401
        r = requests.post(f"{API}/cron/align-live-check", headers={"Authorization": f"Bearer {os.environ['WEBHOOK_CRON_SECRET']}",
                                                                   "X-Webhook-Id": "test-iter214"}, json={})
        assert r.status_code == 200 and r.json()["enqueued"] == "align-live-check"


class TestTestAlert:
    def test_parent_forbidden(self):
        assert login("parent3@test.com", PW).post(f"{API}/admin/safety/test-alert").status_code == 403

    def test_sends_to_own_inbox_and_rate_limits(self, admin):
        # A reviewer whose inbox is Resend's safe test inbox, so the owner's real inbox isn't used.
        email = f"delivered+sja{uuid.uuid4().hex[:6]}@resend.dev"
        s = requests.Session()
        r = s.post(f"{API}/auth/register", json={"email": email, "password": PW, "name": "TEST Reviewer",
                                                 "ack_privacy_notice": True, "consent_sensitive_info": True})
        assert r.status_code in (200, 201), r.text
        admin.post(f"{API}/admin/safety-reviewers", json={"email": email})
        try:
            r = s.post(f"{API}/admin/safety/test-alert")
            assert r.status_code == 200, r.text
            assert r.json() == {"sent_to": email}
            assert s.post(f"{API}/admin/safety/test-alert").status_code == 429
            log = mdb().safety_review_alerts.find_one({"kind": "test"}, {"_id": 0}, sort=[("at", -1)])
            assert log["sent"] == 1 and log["failed"] == 0
        finally:
            admin.delete(f"{API}/admin/safety-reviewers/{email}")


class TestManagedEmail:
    def test_gate_blocks_unsafe_html(self):
        import email_service
        with pytest.raises(email_service.EmailSendError):
            email_service._send(to_email="delivered@resend.dev", subject="x", html='<a href="http://evil.test">x</a>',
                                text="x", failure_message="blocked")
        with pytest.raises(email_service.EmailSendError):
            email_service._send(to_email="delivered@resend.dev", subject="x", html="<form><input></form>",
                                text="x", failure_message="blocked")

    def test_real_send_through_proxy(self):
        import email_service
        email_service.send_safety_review_waiting(to_email="delivered@resend.dev", link_url=BASE_URL + "/admin/safety")
        email_service.send_safety_review_still_waiting(to_email="delivered@resend.dev", link_url=BASE_URL + "/admin/safety")
