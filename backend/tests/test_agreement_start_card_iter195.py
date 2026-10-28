# Iter 195: readiness fields for the "From Alignment to Agreement" start card (both / first / hold / not_ready).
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
def seeded():
    t.reseed()
    yield
    t.reseed()


@pytest.fixture(scope="module")
def mom():
    return t.login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return t.login("parent4@test.com")


# readiness keys: no 'waiting' state; co-parent's private signing state never exposed (only coParentShared)
def test_01_fresh_readiness_shape(mom):
    d = mom.get(R).json()
    assert d["state"] == "ready"
    assert "coParentSigned" not in d and d["coParentShared"] is False
    assert d["mySigned"] is False and d["hasAgreement"] is False and d["step"] == "finish_statement"
    assert "iShared" not in d


# both signed, no agreement → 'both' state inputs
def test_02_both_signed(mom, dad):
    assert mom.put(STMT, json={"data": t.data("Morgan Mother", "Week on week off", "60")}).json()["signed"]
    assert dad.put(STMT, json={"data": t.data("Casey Father", "2-2-3 rotation", "90")}).json()["signed"]
    d = mom.get(R).json()
    assert d["mySigned"] is True and "coParentSigned" not in d and d["hasAgreement"] is False
    assert d["state"] == "ready" and d["step"] == "create" and d["coParentShared"] is False


# my own Self Journey missing → not_ready + share 409
def test_03_own_sj_missing_blocks(mom):
    mom_id = t.db.users.find_one({"email": "parent3@test.com"})["user_id"]
    t.db[CELEBRATIONS].delete_one({"user_id": mom_id})
    d = mom.get(R).json()
    assert d["state"] == "not_ready" and d["mySelfJourney"] is False
    r = mom.post(SHARE)
    assert r.status_code == 409 and "your Self Journey" in r.text
    t.reseed()


# hold returns exactly {state:'hold'} and share 403 (parent2 on SA-DEMO01)
def test_04_hold_exact():
    p2 = t.login("parent2@test.com")
    r = p2.get(R)
    assert r.status_code == 200 and r.json() == {"state": "hold"}
    assert p2.post(SHARE).status_code in (400, 403)


def test_05_no_private_leak(mom, dad):
    for s in (mom, dad):
        assert "TEST_PRIVATE_purpose" not in s.get(R).text
