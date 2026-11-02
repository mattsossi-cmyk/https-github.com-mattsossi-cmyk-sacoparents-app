# Iter210: C6 combo rule, amber==green coop, named safety reviewers, support export PDF, log immutability, deletion de-identify
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PW = "TestPass123!"
ADMIN = "mattsossi@bsossi.com"
ALL_NO = {f"C{i}": "no" for i in range(1, 10)} | {"C10": "not"}


def login(email, pw):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return s


def register():
    s = requests.Session()
    email = f"test_sjr_{uuid.uuid4().hex[:8]}@test.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": PW, "name": "TEST SJR",
                                             "ack_privacy_notice": True, "consent_sensitive_info": True})
    assert r.status_code in (200, 201), r.text
    s.uid = r.json()["user"]["user_id"]
    s.email = email
    return s


def submit(s, answers, **kw):
    return s.post(f"{API}/self-journey/{s.uid}/safety-check", json={"answers": answers, **kw})


@pytest.fixture(scope="module")
def admin():
    s = login(ADMIN, "AdminPass123!")
    # make sure the admin is a reviewer
    s.post(f"{API}/admin/safety-reviewers", json={"email": ADMIN})
    yield s
    s.post(f"{API}/admin/safety-reviewers", json={"email": ADMIN})


# C6 combo rule
class TestC6Rule:
    @pytest.mark.parametrize("extra,expected", [
        # C6 doesn't count toward the three: C6 + 2 others stays amber, C6 + 3 others is red
        ({"C2": "yes", "C3": "year", "C6": "yes", "W1": "no", "X1": "yes", "P1": "no", "P2": "no", "P3": "no"}, "review"),
        ({"C2": "yes", "C3": "year", "C7": "month", "C6": "yes", "W1": "no", "X1": "yes", "P1": "no", "P2": "no", "P3": "no",
          "K1": "no", "K2": "no"}, "concern"),
        ({"C2": "yes", "C3": "year", "C6": "yes", "C10": "year", "W1": "no", "X1": "yes", "P1": "no", "P2": "no", "P3": "no"}, "review"),
        ({"C2": "yes", "C6": "yes", "W1": "no", "X1": "yes"}, "review"),
        ({"C2": "yes", "C3": "year", "C7": "month", "C10": "year", "P1": "no", "P2": "no", "P3": "no",
          "K1": "no", "K2": "no", "X1": "yes"}, "concern"),
        ({"C2": "yes", "C3": "year", "C10": "year", "P1": "no", "P2": "no", "P3": "no", "X1": "yes"}, "review"),
    ])
    def test_tiers(self, extra, expected):
        s = register()
        r = submit(s, ALL_NO | extra)
        assert r.status_code == 200, r.text
        assert r.json()["safety"] == expected


# Amber keeps coop; red loses it
class TestAmberCoop:
    def test_amber_coop_kept(self):
        s = register()
        assert submit(s, ALL_NO | {"C2": "sometimes", "X1": "yes"}).json() == {"safety": "review", "locked": False}
        r = s.put(f"{API}/self-journey/{s.uid}", json={"state": {"step": 3, "safety": "review", "approach": "coop"}})
        assert r.status_code == 200 and r.json()["state"]["approach"] == "coop"
        j = s.get(f"{API}/self-journey/{s.uid}").json()
        assert j["state"]["approach"] == "coop" and j["state"]["safety"] == "review" and j["locked"] is False
        assert j["config"]["short_coparenting"] is False

    def test_red_coop_stripped(self):
        s = register()
        assert submit(s, ALL_NO | {"C4": "old", "X1": "yes"}).json()["safety"] == "concern"
        r = s.put(f"{API}/self-journey/{s.uid}", json={"state": {"step": 3, "safety": "concern", "approach": "coop"}})
        assert r.json()["state"]["approach"] is None


# Reviewer role
class TestReviewers:
    def test_add_remove_reviewer(self, admin):
        d = admin.get(f"{API}/admin/safety-reviewers").json()
        assert any(r["email"] == ADMIN for r in d["reviewers"])
        assert d["can_manage"] is True
        d = admin.post(f"{API}/admin/safety-reviewers", json={"email": "Reviewer.Test@test.com"}).json()
        assert any(r["email"] == "reviewer.test@test.com" for r in d["reviewers"])
        assert d["log"][0]["action"] == "added" and d["log"][0]["email"] == "reviewer.test@test.com"
        d = admin.delete(f"{API}/admin/safety-reviewers/reviewer.test@test.com").json()
        assert not any(r["email"] == "reviewer.test@test.com" for r in d["reviewers"])
        assert admin.post(f"{API}/admin/safety-reviewers", json={"email": "bad"}).status_code == 400

    def test_admin_not_reviewer_403(self, admin):
        try:
            admin.delete(f"{API}/admin/safety-reviewers/{ADMIN}")
            assert admin.get(f"{API}/admin/safety/overview").status_code == 403
            assert admin.get(f"{API}/admin/safety/waiting").status_code == 403
            assert admin.get(f"{API}/coparenting-agreement/holds").status_code == 403
            assert admin.post(f"{API}/coparenting-agreement/holds/SA-NOPE/clear", json={"reason": "TEST reason"}).status_code == 403
            assert admin.post(f"{API}/admin/safety/export", json={"email": "x@test.com", "verified": True, "how": "phone call"}).status_code == 403
            assert admin.get(f"{API}/admin/safety-reviewers").status_code == 200
        finally:
            r = admin.post(f"{API}/admin/safety-reviewers", json={"email": ADMIN})
            assert r.status_code == 200
        assert admin.get(f"{API}/admin/safety/overview").status_code == 200
        assert admin.get(f"{API}/coparenting-agreement/holds").status_code == 200

    def test_non_admin_403(self):
        p = login("parent3@test.com", PW)
        assert p.get(f"{API}/admin/safety-reviewers").status_code == 403
        assert p.post(f"{API}/admin/safety-reviewers", json={"email": "parent3@test.com"}).status_code == 403
        assert p.delete(f"{API}/admin/safety-reviewers/{ADMIN}").status_code == 403
        assert p.get(f"{API}/admin/safety/overview").status_code == 403
        assert p.get(f"{API}/admin/safety/waiting").status_code == 403
        assert p.post(f"{API}/admin/safety/export", json={"email": "x@test.com", "verified": True, "how": "phone"}).status_code == 403


# Support export
class TestExport:
    def test_export_validation(self, admin):
        assert admin.post(f"{API}/admin/safety/export", json={"email": "sj30.branch@test.com", "verified": False, "how": "phone call"}).status_code == 400
        assert admin.post(f"{API}/admin/safety/export", json={"email": "sj30.branch@test.com", "verified": True, "how": "abc"}).status_code == 400
        assert admin.post(f"{API}/admin/safety/export", json={"email": "nobody_x@test.com", "verified": True, "how": "phone call"}).status_code == 404

    def test_export_pdf_and_log(self, admin):
        r = admin.post(f"{API}/admin/safety/export", json={"email": "sj30.branch@test.com", "verified": True, "how": "TEST called back on file number"})
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("application/pdf") and r.content[:4] == b"%PDF"
        assert len(r.content) > 1500
        log = admin.get(f"{API}/admin/safety/overview").json()["log"]
        assert any(l["action"] == "Safety answers exported for the parent" and l["reason"] == "Identity checked: TEST called back on file number"
                   and l["target"] == "sj30.branch@test.com" for l in log)

    def test_parent_download_my_data_excludes_safety(self):
        p = login("sj30.branch@test.com", PW)
        r = p.get(f"{API}/me/export")
        assert r.status_code == 200
        cols = r.json().get("collections", {})
        assert "safety_reviews" not in cols and "safety_assessments" not in cols
        for j in cols.get("self_journeys", []):
            assert "concern_at" not in j and "safety" not in (j.get("state") or {})


# Owner-only reviewer list + waiting count
class TestOwnerAndWaiting:
    def test_is_owner_rule(self, monkeypatch):
        import sys
        from types import SimpleNamespace as U
        sys.path.insert(0, "/app/backend")
        from safety_reviewers import is_owner
        monkeypatch.setenv("SAFETY_REVIEWER_OWNER", "Owner@Test.com")
        assert is_owner(U(email="owner@test.com", is_guest=False))
        assert not is_owner(U(email="other.admin@test.com", is_guest=False))
        assert not is_owner(U(email="owner@test.com", is_guest=True))
        monkeypatch.delenv("SAFETY_REVIEWER_OWNER")
        assert not is_owner(U(email="owner@test.com", is_guest=False))

    def test_waiting_count(self, admin):
        before = admin.get(f"{API}/admin/safety/waiting").json()["amber_waiting"]
        s = register()
        assert submit(s, ALL_NO | {"C2": "yes", "X1": "yes"}).json()["safety"] == "review"
        assert admin.get(f"{API}/admin/safety/waiting").json() == {"amber_waiting": before + 1}


# Log immutability + deletion
class TestImmutability:
    def test_redecide_409_and_delete_deidentifies(self, admin):
        s = register()
        submit(s, ALL_NO | {"C2": "yes", "X1": "yes"}, note="TEST private note",
               contact={"channel": "Email", "best_times": "eve", "voicemail": True})
        ov = admin.get(f"{API}/admin/safety/overview").json()
        rid = [r for r in ov["reviews"] if r["user_id"] == s.uid][0]["review_id"]
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST keep note"}).status_code == 200
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST again"}).status_code == 409
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "moved", "note": "TEST again"}).status_code == 409
        d = s.delete(f"{API}/me")
        assert d.status_code == 200, d.text
        tomb = d.json()["tombstone_id"]
        assert d.json()["record_counts"]["safety_reviews"] == 1
        import asyncio
        from motor.motor_asyncio import AsyncIOMotorClient

        async def fetch():
            c = AsyncIOMotorClient(os.environ["MONGO_URL"])
            doc = await c[os.environ["DB_NAME"]].safety_reviews.find_one({"review_id": rid}, {"_id": 0})
            c.close()
            return doc
        doc = asyncio.run(fetch())
        assert doc["status"] == "kept" and doc["decision_note"] == "TEST keep note"
        assert doc["user_id"] == tomb and doc["user_id"].startswith("deleted_")
        assert doc["answers"] == {} and doc["note"] is None and doc["contact"] == {}
        log = admin.get(f"{API}/admin/safety/overview").json()["log"]
        assert any(l["action"] == "Amber review: kept on standard path" and l["reason"] == "TEST keep note" for l in log)
