# Iter209: branching safety check (tiers, review enforcement, admin reviews/settings, privacy), short co-parenting APIs
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PW = "TestPass123!"
ALL_NO = {f"C{i}": "no" for i in range(1, 10)} | {"C10": "not"}


def register():
    s = requests.Session()
    email = f"test_sjb_{uuid.uuid4().hex[:8]}@test.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": PW, "name": "TEST SJB",
                                             "ack_privacy_notice": True, "consent_sensitive_info": True})
    assert r.status_code in (200, 201), r.text
    s.uid = r.json()["user"]["user_id"]
    s.email = email
    return s


def submit(s, answers, note=None, contact=None):
    return s.post(f"{API}/self-journey/{s.uid}/safety-check", json={"answers": answers, "note": note, "contact": contact})


def journey(s):
    r = s.get(f"{API}/self-journey/{s.uid}")
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": "mattsossi@bsossi.com", "password": "AdminPass123!"})
    assert r.status_code == 200, r.text
    return s


def reviews_for(admin, uid):
    ov = admin.get(f"{API}/admin/safety/overview").json()
    return [r for r in ov["reviews"] if r["user_id"] == uid], ov


# Questions endpoint + config
class TestQuestions:
    def test_questions(self):
        s = register()
        d = s.get(f"{API}/self-journey/safety-check/questions").json()
        ids = [q["id"] for q in d["questions"]]
        assert ids[:10] == [f"C{i}" for i in range(1, 11)]
        assert len(ids) == 22 and d["skip"] == "skip"
        assert d["openers"] == {"physical": "C3", "weapons": "C6", "control": "C7", "children": "C9"}
        cfg = journey(s)["config"]
        assert set(cfg) == {"branching_safety", "short_coparenting"}
        print("config", cfg)


# Tiers
class TestTiers:
    def test_green_not_stored(self, admin):
        s = register()
        r = submit(s, ALL_NO)
        assert r.status_code == 200 and r.json() == {"safety": "clear", "locked": False}
        j = journey(s)
        assert j["state"]["safety"] == "clear" and j["locked"] is False
        assert reviews_for(admin, s.uid)[0] == []

    def test_empty_answers_422(self):
        s = register()
        assert submit(s, {}).status_code == 422
        assert submit(s, {"ZZ": "yes"}).status_code == 422

    def test_amber_c2_review(self, admin):
        s = register()
        r = submit(s, ALL_NO | {"C2": "sometimes", "X1": "yes", "X2": "no", "X3": "no"},
                   note="TEST note", contact={"channel": "Text message", "best_times": "mornings", "voicemail": False})
        assert r.json() == {"safety": "review", "locked": False}
        rv, _ = reviews_for(admin, s.uid)
        assert len(rv) == 1 and rv[0]["tier"] == "amber" and rv[0]["status"] == "pending"
        assert rv[0]["note"] == "TEST note" and rv[0]["contact"]["channel"] == "Text message"
        assert rv[0]["contact"]["voicemail"] is False
        items = {i["id"]: i for i in rv[0]["items"]}
        assert items["C2"]["answer"] == "Sometimes" and items["C2"]["flag"] == "amber"
        assert "X1" in items

    def test_c3_old_history_green(self, admin):
        s = register()
        r = submit(s, ALL_NO | {"C3": "old", "P1": "no", "P2": "no", "P3": "no", "X1": "yes"})
        assert r.json()["safety"] == "clear"
        assert reviews_for(admin, s.uid)[0] == []

    def test_red_c4(self, admin):
        s = register()
        r = submit(s, ALL_NO | {"C4": "old", "X1": "yes"})
        assert r.json() == {"safety": "concern", "locked": True}
        rv, _ = reviews_for(admin, s.uid)
        assert rv[0]["tier"] == "red" and rv[0]["status"] == "open"
        assert journey(s)["locked"] is True

    def test_red_x1_no(self):
        s = register()
        r = submit(s, ALL_NO | {"C2": "yes", "X1": "no"})
        assert r.json()["safety"] == "concern"

    def test_p2_red(self):
        s = register()
        r = submit(s, ALL_NO | {"C3": "old", "P1": "no", "P2": "yes", "P3": "no"})
        assert r.json()["safety"] == "concern"

    def test_combo_red(self, admin):
        s = register()
        a = ALL_NO | {"C3": "year", "C7": "month", "C9": "year", "C10": "year", "P1": "no", "P2": "no", "P3": "no",
                      "K1": "no", "K2": "no", "CH1": "no", "CH2": "no", "CH3": "no", "X1": "yes", "X2": "no", "X3": "no"}
        r = submit(s, a)
        assert r.json()["safety"] == "concern"
        rv, _ = reviews_for(admin, s.uid)
        assert rv[0]["combo_red"] is True

    def test_three_amber_no_combo_is_amber(self):
        s = register()
        a = ALL_NO | {"C3": "year", "C7": "month", "C9": "year", "C10": "older", "P1": "no", "P2": "no", "P3": "no",
                      "K1": "no", "K2": "no", "CH1": "no", "CH2": "no", "CH3": "no", "X1": "yes"}
        assert submit(s, a).json()["safety"] == "review"

    def test_skipped_red_amber(self):
        s = register()
        assert submit(s, ALL_NO | {"C5": "skip", "X1": "yes"}).json()["safety"] == "review"

    def test_hidden_answers_ignored(self, admin):
        # P2 'yes' sent though C3 is 'no' -> not shown -> dropped -> green
        s = register()
        assert submit(s, ALL_NO | {"P2": "yes", "W1": "month"}).json()["safety"] == "clear"


# Review enforcement on retake + PUT
class TestReviewEnforcement:
    def test_green_retake_and_put(self, admin):
        s = register()
        assert submit(s, ALL_NO | {"C2": "yes", "X1": "yes"}).json()["safety"] == "review"
        assert submit(s, ALL_NO).json()["safety"] == "review"
        r = s.put(f"{API}/self-journey/{s.uid}", json={"state": {"step": 3, "safety": "clear", "approach": "coop"}})
        assert r.status_code == 200
        # Iter210: amber == green, so "Working together" (coop) is kept for an amber parent
        assert r.json()["state"]["safety"] == "review" and r.json()["state"]["approach"] == "coop"
        assert journey(s)["state"]["safety"] == "review"

    def test_put_review_without_pending_becomes_clear(self):
        s = register()
        r = s.put(f"{API}/self-journey/{s.uid}", json={"state": {"safety": "review"}})
        assert r.json()["state"]["safety"] == "clear"


# Admin decide
class TestAdminDecide:
    def test_keep(self, admin):
        s = register()
        submit(s, ALL_NO | {"C2": "yes", "X1": "yes"})
        rid = reviews_for(admin, s.uid)[0][0]["review_id"]
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "abc"}).status_code == 400
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "reviewed", "note": "TEST wrong"}).status_code == 409
        r = admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST keep ok"})
        assert r.status_code == 200 and r.json()["status"] == "kept"
        j = journey(s)
        assert j["state"]["safety"] == "clear" and j["locked"] is False
        rv, ov = reviews_for(admin, s.uid)
        assert rv == []
        assert any(l["action"] == "Amber review: kept on standard path" and l["reason"] == "TEST keep ok" for l in ov["log"])
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "kept", "note": "TEST again"}).status_code == 409

    def test_move(self, admin):
        s = register()
        submit(s, ALL_NO | {"C3": "year", "P1": "no", "P2": "no", "P3": "no", "X1": "yes"})
        rid = reviews_for(admin, s.uid)[0][0]["review_id"]
        r = admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "moved", "note": "TEST move"})
        assert r.status_code == 200
        j = journey(s)
        assert j["state"]["safety"] == "concern" and j["locked"] is True

    def test_red_reviewed(self, admin):
        s = register()
        submit(s, ALL_NO | {"C8": "old", "X1": "yes"})
        rid = reviews_for(admin, s.uid)[0][0]["review_id"]
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "moved", "note": "TEST nope"}).status_code == 409
        assert admin.post(f"{API}/admin/safety/reviews/{rid}/decide", json={"decision": "reviewed", "note": "TEST called"}).status_code == 200
        assert reviews_for(admin, s.uid)[0] == []
        assert journey(s)["locked"] is True

    def test_404(self, admin):
        assert admin.post(f"{API}/admin/safety/reviews/rev_nope/decide", json={"decision": "kept", "note": "TEST xx"}).status_code == 404

    def test_non_admin_403(self):
        s = register()
        assert s.get(f"{API}/admin/safety/overview").status_code == 403
        assert s.put(f"{API}/admin/safety/settings", json={"name": "branching_safety", "value": False}).status_code == 403
        assert s.post(f"{API}/admin/safety/reviews/x/decide", json={"decision": "kept", "note": "TEST xx"}).status_code == 403


# Settings
class TestSettings:
    def test_toggle_and_restore(self, admin):
        bad = admin.put(f"{API}/admin/safety/settings", json={"name": "nope", "value": True})
        assert bad.status_code == 400
        assert admin.put(f"{API}/admin/safety/settings", json={"name": "short_coparenting", "value": "yes"}).status_code == 400
        r = admin.put(f"{API}/admin/safety/settings", json={"name": "short_coparenting", "value": False})
        assert r.json()["short_coparenting"] is False
        s = register()
        assert journey(s)["config"]["short_coparenting"] is False
        r = admin.put(f"{API}/admin/safety/settings", json={"name": "short_coparenting", "value": True})
        assert r.json()["branching_safety"] is True and r.json()["short_coparenting"] is True
        log = admin.get(f"{API}/admin/safety/overview").json()["log"]
        assert any(l["action"] == "Short co-parenting check turned on" for l in log)
        # Iter210: founder wants the short check OFF in preview - restore
        r = admin.put(f"{API}/admin/safety/settings", json={"name": "short_coparenting", "value": False})
        assert r.json()["short_coparenting"] is False


# Privacy
class TestPrivacy:
    def test_export(self):
        s = register()
        submit(s, ALL_NO | {"C4": "month", "X1": "yes"}, note="TEST secret")
        r = s.get(f"{API}/me/export")
        assert r.status_code == 200
        d = r.json()
        txt = r.text
        cols = d.get("collections", {})
        assert "safety_reviews" not in cols and "safety_assessments" not in cols
        for j in cols.get("self_journeys", []):
            assert "concern_at" not in j and "safety" not in (j.get("state") or {})
        assert "TEST secret" not in txt


# Short co-parenting: 10 answers -> complete
class TestShortCoparenting:
    def test_short_complete(self):
        s = register()
        ids = ["s1q3", "s2q1", "s3q1", "s4q7", "s5q5", "s6q5", "s7q6", "s8q1", "s9q3", "s10q6"]
        sch = s.get(f"{API}/coparenting/schema").json()
        all_ids = {q["id"] for sec in sch["sections"] for q in sec["questions"]}
        assert set(ids) <= all_ids
        assert s.post(f"{API}/coparenting/answers/bulk", json={"answers": {i: 2 for i in ids}}).status_code == 200
        assert s.post(f"{API}/coparenting/complete").status_code == 200
        g = s.post(f"{API}/coparenting/report/generate")
        print("report generate", g.status_code)
        me = s.get(f"{API}/coparenting/me").json()
        assert me["completed"] is True
