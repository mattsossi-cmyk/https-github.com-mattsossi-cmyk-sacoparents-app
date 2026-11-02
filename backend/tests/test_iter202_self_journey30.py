# 30-minute Self Journey backend: owner isolation, validation, locked/concern latch, export privacy, Safety Hold latch.
import os
import time
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "TestPass123!"


def login(email, pw=PW):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return s, r.json()["user"]["user_id"]


def register():
    s = requests.Session()
    email = f"test_sj30_{uuid.uuid4().hex[:8]}@test.com"
    r = s.post(f"{BASE_URL}/api/auth/register", json={"email": email, "password": PW, "name": "TEST SJ30",
                                                       "ack_privacy_notice": True, "consent_sensitive_info": True})
    assert r.status_code in (200, 201), r.text
    return s, r.json()["user"]["user_id"], email


@pytest.fixture(scope="module")
def fresh():
    return register()


# Owner isolation + auth
class TestOwner:
    def test_no_cookie_401(self, fresh):
        _, uid, _ = fresh
        assert requests.get(f"{BASE_URL}/api/self-journey/{uid}").status_code == 401
        assert requests.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": {}}).status_code == 401

    def test_other_parent_403(self, fresh):
        _, uid, _ = fresh
        s2, _ = login("parent2@test.com")
        assert s2.get(f"{BASE_URL}/api/self-journey/{uid}").status_code == 403
        assert s2.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": {"step": 1}}).status_code == 403

    def test_fresh_get_empty(self, fresh):
        s, uid, _ = fresh
        r = s.get(f"{BASE_URL}/api/self-journey/{uid}")
        assert r.status_code == 200
        d = r.json()
        assert d["state"] is None and d["locked"] is False

    def test_bogus_safety_422(self, fresh):
        s, uid, _ = fresh
        r = s.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": {"safety": "bogus"}})
        assert r.status_code == 422

    def test_clear_save_persist(self, fresh):
        s, uid, _ = fresh
        st = {"step": 2, "max": 2, "safety": "clear", "approach": "coop", "tags": {"q2": ["School", "Safety"]},
              "text": {"q3": "TEST_ok"}, "ratings": {"0": 3}}
        r = s.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": st})
        assert r.status_code == 200
        assert r.json()["locked"] is False and r.json()["state"]["approach"] == "coop"
        g = s.get(f"{BASE_URL}/api/self-journey/{uid}").json()
        assert g["state"]["step"] == 2 and g["state"]["text"]["q3"] == "TEST_ok" and g["locked"] is False


# Export privacy: no safety / concern_at / Safety tag
class TestExportPrivacy:
    def test_information_and_export(self, fresh):
        s, uid, _ = fresh
        info = s.get(f"{BASE_URL}/api/me/information")
        assert info.status_code == 200, info.text
        exp = s.get(f"{BASE_URL}/api/me/export")
        assert exp.status_code == 200, exp.text
        for name, rows in (("information", (info.json().get("sections") or {}).get("self_journeys")),
                           ("export", (exp.json().get("collections") or {}).get("self_journeys"))):
            assert rows, f"{name}: self_journeys missing: {str(info.json())[:300] if name=='information' else ''}"
            row = rows[0] if isinstance(rows, list) else rows
            st = row.get("state") or {}
            assert "safety" not in st, name
            assert "concern_at" not in row, name
            assert "Safety" not in st["tags"]["q2"] and "School" in st["tags"]["q2"], name
            assert st["text"]["q3"] == "TEST_ok", name


# Concern latch: approach coop dropped, locked, retake does not unlock
class TestConcern:
    def test_concern_then_retake(self, fresh):
        s, uid, _ = fresh
        r = s.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": {"step": 3, "safety": "concern", "approach": "coop"}})
        assert r.status_code == 200
        assert r.json()["locked"] is True and r.json()["state"]["approach"] is None
        assert s.get(f"{BASE_URL}/api/self-journey/{uid}").json()["locked"] is True
        r = s.put(f"{BASE_URL}/api/self-journey/{uid}", json={"state": {"step": 3, "safety": "clear", "approach": "coop"}})
        assert r.json()["locked"] is True and r.json()["state"]["approach"] is None
        assert s.get(f"{BASE_URL}/api/self-journey/{uid}").json()["locked"] is True
        # export after concern still hides concern_at
        exp = s.get(f"{BASE_URL}/api/me/export").json()["collections"]["self_journeys"][0]
        assert "concern_at" not in exp and "safety" not in (exp.get("state") or {})

    def test_locked_accounts(self):
        for e in ("sj30.concern@test.com", "parent1@test.com"):
            s, uid = login(e)
            r = s.get(f"{BASE_URL}/api/self-journey/{uid}")
            assert r.status_code == 200 and r.json()["locked"] is True, e


# Old endpoints not shadowed
class TestOldEndpoints:
    def test_old(self):
        s, _ = login("parent1@test.com")
        for p in ("me", "pdf", "certificate"):
            r = s.get(f"{BASE_URL}/api/self-journey/{p}")
            print(p, r.status_code, r.headers.get("content-type"))
            assert r.status_code != 403, f"/{p} shadowed by new owner route"
            assert r.status_code < 500


# Safety Hold latch on SA-AGR-TEST01 (restored by admin at the end)
class TestHoldLatch:
    def test_latch_and_restore(self):
        s3, u3 = login("parent3@test.com")
        s4, u4 = login("parent4@test.com")
        before3 = s3.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
        before4 = s4.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
        print("before", before3.get("state"), before4.get("state"))
        prev = s3.get(f"{BASE_URL}/api/self-journey/{u3}").json()
        print("parent3 prev state", (prev.get("state") or {}).get("safety"), prev.get("locked"))
        admin = requests.Session()
        try:
            # reset first so the next PUT is a *new* concern (parent3 may already be 'concern' from earlier runs)
            s3.put(f"{BASE_URL}/api/self-journey/{u3}", json={"state": {"safety": "none"}})
            r = s3.put(f"{BASE_URL}/api/self-journey/{u3}", json={"state": {"safety": "concern"}})
            assert r.status_code == 200 and r.json()["locked"] is True
            r3 = s3.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
            r4 = s4.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
            print("after", r3, r4)
            assert r3 == {"state": "hold"} and r4 == {"state": "hold"}
            assert s4.get(f"{BASE_URL}/api/self-journey/{u4}").json()["locked"] is True
        finally:
            a = admin.post(f"{BASE_URL}/api/auth/login", json={"email": "mattsossi@bsossi.com", "password": "AdminPass123!"})
            assert a.status_code == 200
            c = admin.post(f"{BASE_URL}/api/coparenting-agreement/holds/SA-AGR-TEST01/clear",
                           json={"reason": "test cleanup after sj30 test"})
            print("clear", c.status_code, c.text[:200])
            final3 = s3.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
            final4 = s4.get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
            print("final", final3.get("state"), final4.get("state"))
            print("parent4 locked after clear", s4.get(f"{BASE_URL}/api/self-journey/{u4}").json()["locked"])
