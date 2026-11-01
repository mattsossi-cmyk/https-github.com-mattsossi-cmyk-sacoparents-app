# Iter203: admin safety screen APIs, guest 403 on Self Journey, old journey count, export privacy
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
PW = "TestPass123!"


def login(email, pw=PW):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    tok = r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    me = s.get(f"{API}/auth/me").json()
    s.uid = me.get("user_id") or (me.get("user") or {}).get("user_id")
    return s


@pytest.fixture(scope="module")
def admin():
    return login("mattsossi@bsossi.com", "AdminPass123!")


@pytest.fixture(scope="module")
def parent1():
    return login("parent1@test.com")


@pytest.fixture(scope="module")
def concern():
    return login("sj30.concern@test.com")


@pytest.fixture(scope="module")
def guest():
    s = requests.Session()
    r = s.post(f"{API}/auth/guest", json={})
    assert r.status_code == 200, r.text
    tok = r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    me = s.get(f"{API}/auth/me").json()
    s.uid = me.get("user_id") or (me.get("user") or {}).get("user_id")
    return s


# Guest: self-journey read/write forbidden
class TestGuestJourney:
    def test_guest_get_403(self, guest):
        assert guest.uid
        assert guest.get(f"{API}/self-journey/{guest.uid}").status_code == 403

    def test_guest_put_403(self, guest):
        r = guest.put(f"{API}/self-journey/{guest.uid}", json={"state": {"step": 1}})
        assert r.status_code == 403


# Admin safety endpoints auth + validation
class TestAdminSafetyAuth:
    def test_overview_parent_403(self, parent1):
        assert parent1.get(f"{API}/admin/safety/overview").status_code == 403

    def test_overview_guest_403(self, guest):
        assert guest.get(f"{API}/admin/safety/overview").status_code == 403

    def test_lift_parent_403(self, parent1):
        r = parent1.post(f"{API}/admin/safety/flags/{parent1.uid}/lift", json={"reason": "trying to lift"})
        assert r.status_code == 403

    def test_lift_guest_403(self, guest):
        r = guest.post(f"{API}/admin/safety/flags/{guest.uid}/lift", json={"reason": "trying to lift"})
        assert r.status_code == 403

    def test_clear_hold_parent_403(self, parent1):
        r = parent1.post(f"{API}/coparenting-agreement/holds/SA-AGR-TEST01/clear", json={"reason": "trying here"})
        assert r.status_code == 403

    def test_lift_short_reason_400(self, admin):
        r = admin.post(f"{API}/admin/safety/flags/user_f3b9fcca9fa6/lift", json={"reason": "abc"})
        assert r.status_code == 400

    def test_lift_unflagged_404(self, admin):
        clear = login("sj30.clear@test.com")
        r = admin.post(f"{API}/admin/safety/flags/{clear.uid}/lift", json={"reason": "not flagged test"})
        assert r.status_code == 404

    def test_clear_hold_no_active_404_or_400(self, admin):
        r = admin.post(f"{API}/coparenting-agreement/holds/SA-NOPE-XYZ/clear", json={"reason": "no such hold"})
        assert r.status_code == 404
        r = admin.post(f"{API}/coparenting-agreement/holds/SA-NOPE-XYZ/clear", json={"reason": "ab"})
        assert r.status_code == 400

    def test_overview_shape(self, admin):
        r = admin.get(f"{API}/admin/safety/overview")
        assert r.status_code == 200
        d = r.json()
        assert isinstance(d["holds"], list) and isinstance(d["flagged"], list) and isinstance(d["log"], list)
        ids = [f["user_id"] for f in d["flagged"]]
        assert "user_f3b9fcca9fa6" in ids
        f = next(x for x in d["flagged"] if x["user_id"] == "user_f3b9fcca9fa6")
        assert f["email"] == "sj30.concern@test.com"
        assert "Self Journey safety check" in f["sources"]
        assert f["since"]
        assert "no-store" in r.headers.get("Cache-Control", "")


# Analytics count
def test_account_counts_old_journey(admin):
    r = admin.get(f"{API}/analytics/admin/account-counts")
    assert r.status_code == 200
    v = r.json().get("old_self_journey_progress")
    assert isinstance(v, int) and v >= 0


# Export privacy
def _walk_keys(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            out.add(k)
            _walk_keys(v, out)
    elif isinstance(o, list):
        for x in o:
            _walk_keys(x, out)
    return out


@pytest.mark.parametrize("path", ["/me/information", "/me/export"])
def test_export_privacy(concern, path):
    r = concern.get(f"{API}{path}")
    assert r.status_code == 200, r.text[:200]
    txt = r.text
    assert "safety_flag_lifts" not in txt
    assert "concern_at" not in txt
    try:
        body = r.json()
    except Exception:
        return
    sj = None
    for k in ("self_journeys", "self_journey"):
        if isinstance(body, dict) and k in body:
            sj = body[k]
        elif isinstance(body, dict) and isinstance(body.get("data"), dict) and k in body["data"]:
            sj = body["data"][k]
    if sj is not None:
        keys = _walk_keys(sj, set())
        assert "safety" not in keys and "concern_at" not in keys
