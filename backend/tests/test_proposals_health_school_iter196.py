# Health & school points (iter 196) + one-time proposal reminder to the co-parent who hasn't added proposals.
import asyncio
import sys
from datetime import datetime, timedelta, timezone

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import agreement_logic as L  # noqa: E402
import test_signing_amendments_iter186 as t  # noqa: E402
from amendment_reminders import PROPOSALS_MESSAGE, send_proposal_reminders  # noqa: E402

NEW = ("med_doctors", "med_medicines", "school_messages", "school_conferences", "school_iep504")
STMT = f"{t.BASE_URL}/api/foundation-statement"
SHARE = f"{STMT}/share"


def run(sent):
    async def go():
        client = AsyncIOMotorClient(t.ENV["MONGO_URL"].strip('"'))
        try:
            return await send_proposal_reminders(client[t.ENV["DB_NAME"].strip('"')], send_email=lambda **kw: sent.append(kw))
        finally:
            client.close()
    return asyncio.run(go())


def reminders(s):
    return [i for i in s.get(f"{t.BASE_URL}/api/notifications/me").json()["items"] if i["message"] == PROPOSALS_MESSAGE]


def backdate(days=8):
    t.db.coparenting_agreements.update_one({"family_id": t.CASE},
                                           {"$set": {"started_at": datetime.now(timezone.utc) - timedelta(days=days)}})


@pytest.fixture(scope="module", autouse=True)
def mom_started():
    t.reseed()
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    data = {**t.data("Morgan Mother", "Week on week off", "60"), **{f: True for f in NEW}}
    assert mom.put(STMT, json={"data": data}).json()["signed"]
    assert mom.post(SHARE).status_code == 200
    yield mom, dad
    t.db.agreement_holds.delete_many({"case_id": t.CASE})
    t.reseed()


def test_01_new_points_are_shared_and_in_the_agreement(mom_started):
    mom, _ = mom_started
    assert set(NEW) <= set(L.SHARED_FIELDS) and set(NEW) <= L.STATEMENT_FIELDS
    assert set(NEW) <= set(mom.get(f"{STMT}/share-preview").json()["fields"])
    view = mom.get(t.A).json()
    secs = {s["id"]: [d.get("id") for d in s["items"]] for s in view["sections"]}
    assert {"med_doctors", "med_medicines"} <= set(secs["healthcare"])
    assert {"school_messages", "school_conferences", "school_iep504"} <= set(secs["education"])
    items = view["agreement"]["items"]
    for f in NEW:
        assert items[f]["accepted"]["mother"] is True and items[f]["accepted"]["father"] is False


def test_02_agreement_records_start_time():
    assert isinstance(t.db.coparenting_agreements.find_one({"family_id": t.CASE})["started_at"], datetime)


def test_03_no_reminder_before_a_week(mom_started):
    sent = []
    assert run(sent)["reminded"] == 0 and not sent
    assert not reminders(mom_started[1])


def test_04_no_reminder_on_hold(mom_started):
    backdate()
    t.db.agreement_holds.update_one({"case_id": t.CASE}, {"$set": {"case_id": t.CASE, "active": True}}, upsert=True)
    try:
        sent = []
        stats = run(sent)
        assert stats["held"] >= 1 and stats["reminded"] == 0 and not sent
    finally:
        t.db.agreement_holds.delete_many({"case_id": t.CASE})


def test_05_father_reminded_once_in_app_and_email(mom_started):
    mom, dad = mom_started
    backdate()
    sent = []
    assert run(sent)["reminded"] == 1
    assert [kw["to_email"] for kw in sent] == ["parent4@test.com"]
    assert sent[0]["link_url"].endswith("/alignment-to-agreement")
    assert len(reminders(dad)) == 1 and not reminders(mom)
    again = []
    assert run(again)["reminded"] == 0 and not again
    assert len(reminders(dad)) == 1


def test_06_reminder_is_neutral():
    for bad in ("Morgan", "Schedule", "medicine", "IEP"):
        assert bad not in PROPOSALS_MESSAGE


def test_07_no_reminder_once_both_shared(mom_started):
    _, dad = mom_started
    data = {**t.data("Casey Father", "2-2-3 rotation", "90"), **{f: True for f in NEW}}
    assert dad.put(STMT, json={"data": data}).json()["signed"]
    assert dad.post(SHARE).status_code == 200
    items = dad.get(t.A).json()["agreement"]["items"]
    for f in NEW:
        assert items[f]["accepted"] == {"mother": True, "father": True}
    t.db.coparenting_agreements.update_one({"family_id": t.CASE}, {"$unset": {"proposals_reminded": ""}})
    sent = []
    assert run(sent)["reminded"] == 0 and not sent
