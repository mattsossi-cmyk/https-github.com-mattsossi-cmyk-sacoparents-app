"""Self Journey Foundation Statement banner, finished status and "Share with Align" (iteration 180).

HTTP tests run against the preview with the two parents on case SA-DEMO01 and restore their data afterwards.
"""
import os

import pytest
import requests
from foundation_share_env import OFF_ONLY, SENDING_ON
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PASSWORD = "TestPass123!"


def _session(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": PASSWORD}, timeout=20)
    assert r.status_code == 200, r.text[:200]
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def parents():
    p1, p2 = _session("parent1@test.com"), _session("parent2@test.com")
    saved = []
    for s in (p1, p2):
        fb = s.get(f"{BASE}/foundation-builder/me", timeout=20).json()
        saved.append((s, fb, s.get(f"{BASE}/foundation-status/me", timeout=20).json()["my_role"]))
    yield p1, p2
    for s, fb, role in saved:
        if fb.get("updated_at") or any((v or "").strip() for v in fb["fields"].values()):
            s.put(f"{BASE}/foundation-builder/me", json={"fields": fb["fields"]}, timeout=20)
        if fb["fields"] and any(v.strip() for v in fb["fields"].values()):
            s.post(f"{BASE}/foundation-builder/me/finished", json={"finished": bool(fb.get("finished_at"))}, timeout=20)
        s.put(f"{BASE}/case-role/me", json={"role": role}, timeout=20)


def status(s):
    r = s.get(f"{BASE}/foundation-status/me", timeout=20)
    assert r.status_code == 200
    return r.json()


def set_role(s, role):
    assert s.put(f"{BASE}/case-role/me", json={"role": role}, timeout=20).status_code == 200


def test_requires_sign_in():
    assert requests.get(f"{BASE}/foundation-status/me", timeout=20).status_code in (401, 403)
    assert requests.get(f"{BASE}/foundation-share/align", timeout=20).status_code in (401, 403)


def test_each_parent_sees_only_their_own_label(parents):
    p1, p2 = parents
    set_role(p1, "mother")
    set_role(p2, "father")
    s1, s2 = status(p1), status(p2)
    assert (s1["label"], s1["my_role"]) == ("mother", "mother")
    assert (s2["label"], s2["my_role"]) == ("father", "father")
    assert set(s1) == set(s2) == {"label", "my_role", "has_case", "status"}  # nothing about the other parent


def test_same_or_missing_role_falls_back_to_your(parents):
    p1, p2 = parents
    set_role(p1, "mother")
    set_role(p2, "mother")
    assert status(p1)["label"] == status(p2)["label"] == "your"
    set_role(p1, None)
    set_role(p2, "father")
    assert status(p1)["label"] == "your" and status(p2)["label"] == "father"


def test_button_progress_not_started_started_finished(parents):
    p1, _ = parents
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {}}, timeout=20)
    assert status(p1)["status"] == "not_started"
    assert p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20).status_code == 400
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER180 calm weeks"}}, timeout=20)
    assert status(p1)["status"] == "started"
    r = p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    assert r.status_code == 200 and r.json()["finished_at"]
    assert status(p1)["status"] == "finished"
    # Editing keeps it finished until the parent un-marks it.
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER180 calm weeks, edited"}}, timeout=20)
    assert status(p1)["status"] == "finished"
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    assert status(p1)["status"] == "started"


def test_cannot_open_other_parents_statement_by_changing_the_address(parents):
    p1, p2 = parents
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER180 mine"}}, timeout=20)
    p2.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER180 other parent"}}, timeout=20)
    other_id = p2.get(f"{BASE}/auth/me", timeout=20).json()["user_id"]
    for path in (f"/foundation-builder/{other_id}", f"/foundation-status/{other_id}", f"/foundation-share/align/{other_id}"):
        assert p1.get(f"{BASE}{path}", timeout=20).status_code in (404, 405)
    for path in (f"/foundation-builder/me?user_id={other_id}", f"/foundation-status/me?user_id={other_id}"):
        assert "other parent" not in p1.get(f"{BASE}{path}", timeout=20).text
    assert p1.get(f"{BASE}/foundation-builder/me?user_id={other_id}", timeout=20).json()["fields"]["core_goals"] == "TEST_ITER180 mine"


@pytest.mark.skipif(SENDING_ON, reason=OFF_ONLY)
def test_share_with_align_is_off_and_sends_nothing(parents):
    p1, _ = parents
    p1.put(f"{BASE}/foundation-builder/me", json={"fields": {"core_goals": "TEST_ITER180 share"}}, timeout=20)
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": False}, timeout=20)
    assert p1.post(f"{BASE}/foundation-share/align", timeout=20).status_code == 400  # not finished yet
    p1.post(f"{BASE}/foundation-builder/me/finished", json={"finished": True}, timeout=20)
    st = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert st["can_share"] is True and st["sending_on"] is False
    assert st["who_sees"].startswith("Only you will see it on SA CoParents Align")
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code == 409 and "Nothing was sent" in r.json()["detail"]
    assert p1.get(f"{BASE}/foundation-share/align", timeout=20).json()["shared_at"] is None


def test_switch_stays_off_and_body_matches_align_contract(monkeypatch):
    import foundation_align_share as fas

    monkeypatch.setenv("ALIGN_CASE_UPDATE_ENABLED", "false")
    monkeypatch.setenv("WEBHOOKS_ENABLED", "true")
    assert fas.sending_on() is False  # the Foundation switch alone decides; the old webhook switch doesn't turn it on
    monkeypatch.delenv("WEBHOOKS_ENABLED")
    monkeypatch.setenv("ALIGN_CASE_UPDATE_ENABLED", "true")
    monkeypatch.setenv("ALIGN_CASE_UPDATE_URL", "https://align.example.test/api/integrations/case-update")
    monkeypatch.setenv("INTEGRATION_SHARED_SECRET", "unit-test-only")
    assert fas.sending_on() is True
    monkeypatch.delenv("INTEGRATION_SHARED_SECRET")
    assert fas.sending_on() is False
    fields = {"parent_names": "PRIVATE NAME", "child_info": "A., 7", "statement": "Our purpose",
              "core_goals": "- Feel safe\n- Do well at school", "child_needs": "Routine", "commitments": "Be on time"}
    body = fas.case_update_body("tok-123", "mother", fields, "2026-10-27T15:04:05Z")
    assert body["token"] == "tok-123" and body["status"] == "foundation"
    fs = body["foundation_statement"]
    assert fs["title"] == "Mother's Foundation Statement" and fs["completed_at"] == "2026-10-27T15:04:05Z"
    assert fs["fields"] == {"child_name": "A., 7", "shared_purpose": "Our purpose", "vision": "- Feel safe\n- Do well at school",
                            "goals": ["Feel safe", "Do well at school"], "needs": ["Routine"],
                            "parent_commitment": "Be on time", "commitments": ["Be on time"]}
    assert "PRIVATE NAME" not in str(body) and len(fs["content"]) <= 5000
    assert not {"parent", "role", "author", "parent_email", "case_id"} & set(body)
    assert fas.case_update_body("t", "your", {"statement": "x" * 9000}, "d")["foundation_statement"]["title"] == "Foundation Statement"
    assert len(fas.case_update_body("t", "your", {"statement": "x" * 9000}, "d")["foundation_statement"]["content"]) == 5000
