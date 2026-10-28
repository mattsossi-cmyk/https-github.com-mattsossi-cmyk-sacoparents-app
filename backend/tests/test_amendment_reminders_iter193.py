# One-week amendment reminders (iter 193): in-app + email to both parents, once per amendment, never on Hold.
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import test_signing_amendments_iter186 as t  # noqa: E402
from amendment_reminders import MESSAGE, send_amendment_reminders  # noqa: E402

CASE = t.CASE


def run(sent, now=None):
    async def go():
        client = AsyncIOMotorClient(t.ENV["MONGO_URL"].strip('"'))
        try:
            return await send_amendment_reminders(client[t.ENV["DB_NAME"].strip('"')],
                                                  send_email=lambda **kw: sent.append(kw), now=now)
        finally:
            client.close()
    return asyncio.run(go())


def reminders(s):
    return [i for i in s.get(f"{t.BASE_URL}/api/notifications/me").json()["items"] if i["message"] == MESSAGE]


def backdate(days=8):
    t.db.coparenting_agreements.update_one(
        {"family_id": CASE}, {"$set": {"amend_ready.at": datetime.now(timezone.utc) - timedelta(days=days)}})


@pytest.fixture(scope="module", autouse=True)
def amendment_waiting():
    t.reseed()
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    T = t.TestSigningAmendments()
    T.test_01_share_and_settle_all_but_two_topics(mom, dad)
    T.test_02_mark_two_for_mediator_ready(mom, dad)
    T.test_04_sign_with_two_mediator_topics_pdf_count_only(mom, dad)
    assert t.act(mom, action="outcome", section="schedule", text=t.OUTCOME).status_code == 200
    yield mom, dad
    t.db.agreement_holds.delete_many({"case_id": CASE})
    t.reseed()


def test_01_amendment_start_is_recorded(amendment_waiting):
    doc = t.db.coparenting_agreements.find_one({"family_id": CASE})
    assert doc["amend_ready"]["number"] == 1
    assert isinstance(doc["amend_ready"]["at"], datetime)


def test_02_nothing_before_a_week(amendment_waiting):
    sent = []
    stats = run(sent)
    assert stats["reminded"] == 0 and not sent
    mom, dad = amendment_waiting
    assert not reminders(mom) and not reminders(dad)


def test_03_hold_blocks_reminder(amendment_waiting):
    backdate()
    t.db.agreement_holds.update_one({"case_id": CASE}, {"$set": {"case_id": CASE, "active": True}}, upsert=True)
    try:
        sent = []
        stats = run(sent)
        assert stats["held"] >= 1 and stats["reminded"] == 0 and not sent
    finally:
        t.db.agreement_holds.delete_many({"case_id": CASE})
    assert t.db.coparenting_agreements.find_one({"family_id": CASE}).get("amend_reminded") is None


def test_04_after_a_week_both_parents_reminded_once(amendment_waiting):
    mom, dad = amendment_waiting
    backdate()
    sent = []
    stats = run(sent)
    assert stats["reminded"] == 1
    assert len(sent) == 2
    assert {kw["to_email"] for kw in sent} == {"parent3@test.com", "parent4@test.com"}
    assert all(kw["link_url"].endswith("/coparenting-agreement") for kw in sent)
    assert len(reminders(mom)) == 1 and len(reminders(dad)) == 1
    again = []
    assert run(again)["reminded"] == 0 and not again
    assert len(reminders(mom)) == 1 and len(reminders(dad)) == 1


def test_05_reminder_is_neutral():
    for bad in ("Schedule", "Relocation", "Morgan", "Casey", t.OUTCOME[:20]):
        assert bad not in MESSAGE
    from email_service import send_amendment_reminder
    import inspect
    src = inspect.getsource(send_amendment_reminder)
    assert "topic" not in src.split('"""')[2].lower()


def test_06_no_reminder_once_signed(amendment_waiting):
    mom, dad = amendment_waiting
    g = mom.get(t.A).json()["signing"]
    assert t.act(mom, action="sign_amendment", name="Morgan Mother", version=g["version"]).status_code == 200
    assert t.act(dad, action="sign_amendment", name="Casey Father", version=g["version"]).status_code == 200
    doc = t.db.coparenting_agreements.find_one({"family_id": CASE})
    assert doc.get("amend_ready") is None
