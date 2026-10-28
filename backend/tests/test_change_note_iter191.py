# Iter 191: Statement Change Note backend — lastSigned snapshot in GET/PUT /api/foundation-statement + co-parent privacy.
import sys

sys.path.insert(0, "/app/backend/tests")
import pytest  # noqa: E402
import test_signing_amendments_iter186 as t  # noqa: E402

ST = f"{t.BASE_URL}/api/foundation-statement"


@pytest.fixture(scope="module")
def mom():
    return t.login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return t.login("parent4@test.com")


def _signed(name):
    return {"parent_name": name, "child1_init": "AB", "purpose": "TEST base purpose", "phone_age": "13",
            "prio_routines": True, "confirm_sign": True, "sig_typed": name, "signed_at": "2026-10-20T10:00:00+00:00"}


# Signing stores last_signed; unlocking/editing keeps the old snapshot; re-signing replaces it.
def test_last_signed_lifecycle(mom):
    base = _signed("Jordan Parent")
    assert mom.put(ST, json={"data": base}).status_code in (200, 409)
    cur = mom.get(ST).json()
    if cur["data"].get("signed_at") and cur["data"] != base:
        mom.put(ST, json={"data": dict(cur["data"], signed_at="", confirm_sign=False)})
        mom.put(ST, json={"data": base})
    j = mom.get(ST).json()
    assert j["lastSigned"]["purpose"] == "TEST base purpose"
    # unlock
    r = mom.put(ST, json={"data": dict(base, signed_at="", confirm_sign=False)})
    assert r.status_code == 200 and r.json()["signed"] is False
    j = mom.get(ST).json()
    assert j["lastSigned"]["purpose"] == "TEST base purpose"
    # edit while unsigned — snapshot unchanged
    mom.put(ST, json={"data": dict(base, signed_at="", confirm_sign=False, purpose="TEST edited", phone_age="14")})
    j = mom.get(ST).json()
    assert j["data"]["purpose"] == "TEST edited"
    assert j["lastSigned"]["purpose"] == "TEST base purpose"
    assert j["lastSigned"]["phone_age"] == "13"
    # re-sign → snapshot = new answers
    new = dict(base, purpose="TEST edited", phone_age="14", signed_at="2026-10-21T10:00:00+00:00")
    assert mom.put(ST, json={"data": new}).json()["signed"] is True
    j = mom.get(ST).json()
    assert j["lastSigned"]["purpose"] == "TEST edited"
    assert j["lastSigned"]["signed_at"] == "2026-10-21T10:00:00+00:00"


# Signed + changed answers in one PUT is rejected (lock).
def test_locked_put_rejected(mom):
    cur = mom.get(ST).json()["data"]
    r = mom.put(ST, json={"data": dict(cur, purpose="TEST sneaky")})
    assert r.status_code == 409


# Father only ever sees his own statement and snapshot.
def test_coparent_privacy(mom, dad):
    m = mom.get(ST).json()
    d = dad.get(ST).json()
    assert d["role"] == "father" and m["role"] == "mother"
    blob = str(d)
    assert "TEST edited" not in blob and "Jordan Parent" not in blob
    assert set(d.keys()) == {"role", "data", "lastSigned", "updatedAt", "sharedAt"}
