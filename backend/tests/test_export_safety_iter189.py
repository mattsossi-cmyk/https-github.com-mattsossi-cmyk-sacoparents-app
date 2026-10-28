# Iter 189: Download My Information must contain no safety items (hotline turns, flagged coach msgs, ND risk data).
import os, json, re
import pytest, requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")


@pytest.fixture(scope="module")
def export():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "parent1@test.com", "password": "TestPass123!"})
    if r.status_code != 200:
        pytest.skip("login failed")
    r = s.get(f"{BASE_URL}/api/me/information")
    assert r.status_code == 200
    return r.json()


def test_no_hotline_anywhere(export):
    assert not re.search(r"799[\s\-.]?7233", json.dumps(export))


def test_no_nd_assessments_or_flags(export):
    t = json.dumps(export)
    assert "nd_assessments" not in export["sections"]
    assert '"safety_flag": true' not in t


def test_no_nd_risk_alerts(export):
    # ND coordinator alerts carry the ND risk tier/score (derived from nd_assessments)
    assert "nd_coordinator_alerts" not in export["sections"]


def test_no_nd_risk_interventions(export):
    rows = export["sections"].get("intervention_compliance", [])
    assert not [r for r in rows if r.get("source") == "nd_risk"]


def test_other_guide_turns_kept(export):
    chats = export["sections"].get("self_journey_read_guide_chats", [])
    assert sum(len(c.get("messages", [])) for c in chats) > 0
    assert export["sections"].get("coach_messages")
