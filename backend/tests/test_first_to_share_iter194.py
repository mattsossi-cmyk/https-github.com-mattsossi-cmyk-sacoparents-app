# "From Alignment to Agreement" (iter 194): the first parent can start before the co-parent has shared.
import sys

import pytest
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import test_signing_amendments_iter186 as t  # noqa: E402
from journey_summary_routes import CELEBRATIONS  # noqa: E402

R = f"{t.A}/readiness"
SHARE = f"{t.BASE_URL}/api/foundation-statement/share"
STMT = f"{t.BASE_URL}/api/foundation-statement"


@pytest.fixture(scope="module", autouse=True)
def dad_not_done():
    t.reseed()
    dad_id = t.db.users.find_one({"email": "parent4@test.com"})["user_id"]
    t.db[CELEBRATIONS].delete_one({"user_id": dad_id})  # test pair only; reseed puts it back
    yield dad_id
    t.reseed()


@pytest.fixture(scope="module")
def mom():
    return t.login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return t.login("parent4@test.com")


def test_01_mom_ready_without_coparent(mom):
    d = mom.get(R).json()
    assert d["state"] == "ready", d
    assert d["coParentSelfJourney"] is False and d["coParentSigned"] is False
    assert d["mySigned"] is False and d["hasAgreement"] is False


def test_02_mom_starts_first(mom, dad):
    assert mom.put(STMT, json={"data": t.data("Morgan Mother", "Week on week off", "60")}).json()["signed"]
    assert mom.post(SHARE).status_code == 200
    d = mom.get(R).json()
    assert d["hasAgreement"] is True and d["iShared"] is True
    n = dad.get(f"{t.BASE_URL}/api/notifications/me").json()["items"]
    assert any("started your Co-Parenting Agreement" in i["message"] for i in n)


def test_03_dad_sees_add_state_but_must_finish_own_steps(dad):
    d = dad.get(R).json()
    assert d["state"] == "not_ready" and d["hasAgreement"] is True and d["iShared"] is False
    assert d["coParentSigned"] is True
    assert dad.put(STMT, json={"data": t.data("Casey Father", "2-2-3 rotation", "90")}).json()["signed"]
    r = dad.post(SHARE)
    assert r.status_code == 409 and "your Self Journey" in r.text


def test_04_dad_adds_proposals_once_ready(dad, dad_not_done):
    t.db[CELEBRATIONS].update_one({"user_id": dad_not_done}, {"$set": {"celebrated_at": "2026-01-10T10:00:00Z"}}, upsert=True)
    assert dad.get(R).json()["state"] == "ready"
    assert dad.post(SHARE).status_code == 200
    d = dad.get(R).json()
    assert d["iShared"] is True
    shared = t.db.coparenting_agreements.find_one({"family_id": t.CASE})["state"]["sharedBy"]
    assert shared == {"mother": True, "father": True}


def test_05_readiness_never_leaks_statement(mom):
    assert "TEST_PRIVATE_purpose" not in mom.get(R).text
