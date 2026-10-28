# Agreement safety hold follow-ups (iter 184): latch on save, date compare, atomic latch, admin clear, privacy
import asyncio
import os
import subprocess
import sys
import threading
from datetime import datetime, timedelta, timezone

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
A = f"{BASE_URL}/api/coparenting-agreement"
CASE = "SA-AGR-TEST01"
PW = "TestPass123!"
ENV = dict(ln.strip().split("=", 1) for ln in open("/app/backend/.env") if "=" in ln)
db = MongoClient(ENV["MONGO_URL"].strip('"'))[ENV["DB_NAME"].strip('"')]


def login(email, pw=PW):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("token") or (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def uid(email):
    return db.users.find_one({"email": email}, {"_id": 0, "user_id": 1})["user_id"]


MOM, DAD = uid("parent3@test.com"), uid("parent4@test.com")
QUICK_ACK = {"cleared": True, "flagged": False, "date": "2026-10-21"}


def reset():
    subprocess.run(["python", "seed_agreement_pair.py"], cwd="/app/backend", check=True, capture_output=True)
    db.safety_assessments.delete_many({"user_id": {"$in": [MOM, DAD]}})
    db.agreement_holds.delete_many({"case_id": CASE})
    db.agreement_hold_log.delete_many({"case_id": CASE})
    db.portal_state.update_many({"user_id": {"$in": [MOM, DAD]}}, {"$set": {"safety_ack": QUICK_ACK}})


@pytest.fixture(scope="module", autouse=True)
def clean():
    reset()
    yield
    reset()


@pytest.fixture(scope="module")
def mom():
    return login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return login("parent4@test.com")


@pytest.fixture(scope="module")
def admin():
    return login("mattsossi@bsossi.com", "AdminPass123!")


def save_assessment(user_id, flagged):
    """What the (currently unmounted) safety-assessment save handler does: save the row, latch when flagged."""
    db.safety_assessments.insert_one({"assessment_id": f"sa_TEST_{datetime.now(timezone.utc).timestamp()}",
                                      "user_id": user_id, "result": {"level": 1 if flagged else 4},
                                      "created_at": datetime.now(timezone.utc).isoformat()})
    if flagged:
        sys.path.insert(0, "/app/backend")
        from dotenv import load_dotenv
        load_dotenv("/app/backend/.env")
        from motor.motor_asyncio import AsyncIOMotorClient
        from foundation_hookup import latch_holds_for

        async def go():
            await latch_holds_for(AsyncIOMotorClient(ENV["MONGO_URL"].strip('"'))[ENV["DB_NAME"].strip('"')], user_id)
        asyncio.run(go())


def held_logs():
    return db.agreement_hold_log.count_documents({"case_id": CASE, "action": "held"})


def state(s):
    r = s.get(f"{A}/readiness")
    assert r.status_code == 200 and "no-store" in r.headers.get("cache-control", ""), r.headers
    return r.json()["state"]


def clear(admin, reason="TEST cleared by tester"):
    r = admin.post(f"{A}/holds/{CASE}/clear", json={"reason": reason})
    assert r.status_code == 200, r.text


class TestHoldFollowups:
    def test_1_flag_then_retake_without_readiness(self, mom, dad):
        assert state(mom) == "ready"
        db.agreement_holds.delete_many({"case_id": CASE})
        db.agreement_hold_log.delete_many({"case_id": CASE})
        save_assessment(MOM, True)
        h = db.agreement_holds.find_one({"case_id": CASE}, {"_id": 0})
        assert h and h["active"] is True, "hold not latched when the flag was saved"
        save_assessment(MOM, False)
        assert mom.get(f"{A}/readiness").json() == {"state": "hold"}
        assert dad.get(f"{A}/readiness").json() == {"state": "hold"}
        assert held_logs() == 1

    def test_2_admin_only_and_reason(self, mom, admin):
        for path in ("/holds",):
            assert mom.get(f"{A}{path}").status_code in (401, 403)
        assert requests.get(f"{A}/holds", timeout=30).status_code in (401, 403)
        assert mom.post(f"{A}/holds/{CASE}/clear", json={"reason": "long enough"}).status_code in (401, 403)
        assert admin.post(f"{A}/holds/{CASE}/clear", json={"reason": "abcd"}).status_code == 400
        body = admin.get(f"{A}/holds").json()
        assert body["truncated"] is False and any(x["case_id"] == CASE for x in body["holds"])

    def test_3_clear_and_old_flag_does_not_rehold(self, mom, dad, admin):
        clear(admin)
        assert state(mom) == "ready" and state(dad) == "ready"
        assert db.agreement_holds.find_one({"case_id": CASE})["active"] is False

    def test_4_flag_again_same_day_reholds(self, mom, dad, admin):
        save_assessment(MOM, True)
        assert db.agreement_holds.find_one({"case_id": CASE})["active"] is True
        assert state(dad) == "hold" and state(mom) == "hold"
        assert held_logs() == 2
        clear(admin)

    def test_5_two_simultaneous_readiness_one_log(self, mom, dad):
        db.safety_assessments.insert_one({"assessment_id": "sa_TEST_race", "user_id": DAD, "result": {"level": 1},
                                          "created_at": (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat()})
        before = held_logs()
        out = []
        ts = [threading.Thread(target=lambda s=s: out.append(state(s))) for s in (mom, dad, mom, dad)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        assert out == ["hold"] * 4
        assert held_logs() == before + 1
        assert db.agreement_holds.count_documents({"case_id": CASE}) == 1

    def test_6_quick_check_dates(self, dad, admin):
        db.safety_assessments.delete_many({"user_id": {"$in": [MOM, DAD]}})
        clear(admin)
        cleared = datetime.fromisoformat(db.agreement_holds.find_one({"case_id": CASE})["cleared_at"])
        # Same day, earlier than the clear: doesn't re-hold.
        earlier = (cleared - timedelta(seconds=30)).isoformat()
        db.portal_state.update_one({"user_id": DAD}, {"$set": {"safety_ack": {"flagged": True, "date": earlier}}})
        assert state(dad) == "ready"
        # Same day, after the clear: re-holds.
        later = (cleared + timedelta(seconds=30)).isoformat()
        db.portal_state.update_one({"user_id": DAD}, {"$set": {"safety_ack": {"flagged": True, "date": later}}})
        assert state(dad) == "hold"
        clear(admin)
        # No date: counts (fail closed).
        db.portal_state.update_one({"user_id": DAD}, {"$set": {"safety_ack": {"flagged": True}}})
        assert state(dad) == "hold"
        db.portal_state.update_one({"user_id": DAD}, {"$set": {"safety_ack": QUICK_ACK}})
        clear(admin)
        assert state(dad) == "ready"

    def test_7_records_never_name_a_parent(self):
        ids = {MOM, DAD}
        docs = list(db.agreement_holds.find({"case_id": CASE}, {"_id": 0})) + \
            list(db.agreement_hold_log.find({"case_id": CASE}, {"_id": 0}))
        assert docs
        for d in docs:
            assert not ids & {str(v) for v in d.values()}, d
            assert not any("user" in k or "parent" in k or "flag" in k for k in d), d

    def test_8_unique_index(self):
        idx = db.agreement_holds.index_information()
        assert any(v.get("unique") and v["key"] == [("case_id", 1)] for v in idx.values()), idx
