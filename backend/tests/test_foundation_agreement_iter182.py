# Foundation Statement + Co-Parenting Agreement + readiness/hold + notifications + preview-submit (iter 182)
import json
import os
import subprocess

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
PW = "TestPass123!"
SECRET = "TEST_PRIVATE_SECRET_PURPOSE_xyz"


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code} {r.text[:200]}")
    tok = (r.json() or {}).get("token") or (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def reseed():
    subprocess.run(["python", "seed_agreement_pair.py"], cwd="/app/backend", check=True, capture_output=True)


@pytest.fixture(scope="module", autouse=True)
def seeded():
    reseed()
    yield
    reseed()
    # leave parent2 (hold account) with an empty statement
    s = requests.Session()
    if s.post(f"{BASE_URL}/api/auth/login", json={"email": "parent2@test.com", "password": PW}).status_code == 200:
        s.put(f"{BASE_URL}/api/foundation-statement", json={"data": {}})


@pytest.fixture(scope="module")
def mom():
    return login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return login("parent4@test.com")


def signed_data(name, child="AB"):
    return {
        "parent_name": name, "child1_init": child, "child1_age": "7",
        "purpose": SECRET, "vision": SECRET, "observed_stressors": SECRET, "bullying_concerns": SECRET,
        "rate_joy": "4", "commit_no_badmouth": True, "phone_age": "13",
        "unknown_field_zzz": "drop me", "sig_typed": name, "signed_at": "2026-01-10T10:00:00Z",
    }


# ---------- readiness
class TestReadiness:
    def test_ready_pair(self, mom, dad):
        for s in (mom, dad):
            r = s.get(f"{BASE_URL}/api/coparenting-agreement/readiness")
            assert r.status_code == 200, r.text
            d = r.json()
            assert d["state"] == "ready", d
            for k in ("safetyCheck", "mySelfJourney", "coParentLinked", "mySigned", "hasAgreement", "step", "coParentShared"):
                assert k in d
            # never tells whether the co-parent started, finished or signed their private statement
            assert "coParentSigned" not in d and "coParentSelfJourney" not in d
            for k in ():
                assert k in d
            assert d["mySigned"] is False and d["hasAgreement"] is False

    def test_hold_parent2_only_state(self):
        d = login("parent2@test.com").get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
        assert d == {"state": "hold"}, d

    def test_not_set_up_parent1(self):
        d = login("parent1@test.com").get(f"{BASE_URL}/api/coparenting-agreement/readiness").json()
        assert d == {"state": "not_set_up"}, d


# ---------- statement + sharing + agreement
class TestStatementAndAgreement:
    def test_unsigned_share_400(self, dad):
        r = dad.put(f"{BASE_URL}/api/foundation-statement", json={"data": {"child1_init": "AB"}})
        assert r.status_code == 200 and r.json()["signed"] is False
        r = dad.post(f"{BASE_URL}/api/foundation-statement/share")
        assert r.status_code == 400, r.text

    def test_get_agreement_none(self, dad):
        d = dad.get(f"{BASE_URL}/api/coparenting-agreement").json()
        assert d["agreement"] is None and d["viewer"] == "father" and d["rev"] == 0

    def test_put_drops_unknown_and_signed(self, dad):
        r = dad.put(f"{BASE_URL}/api/foundation-statement", json={"data": signed_data("Casey Father")})
        assert r.status_code == 200 and r.json()["signed"] is True
        g = dad.get(f"{BASE_URL}/api/foundation-statement").json()
        assert g["role"] == "father"
        assert "unknown_field_zzz" not in g["data"]
        assert g["data"]["purpose"] == SECRET

    def test_share_preview(self, dad):
        d = dad.get(f"{BASE_URL}/api/foundation-statement/share-preview").json()
        assert d["signed"] is True and d["answersToShare"] >= 3
        assert "purpose" not in d["fields"] and "bullying_concerns" not in d["fields"]

    def test_mother_cannot_see_father_statement(self, mom):
        g = mom.get(f"{BASE_URL}/api/foundation-statement").json()
        assert g["role"] == "mother"
        assert SECRET not in json.dumps(g)
        assert SECRET not in mom.get(f"{BASE_URL}/api/foundation-statement/share-preview").text
        assert SECRET not in mom.get(f"{BASE_URL}/api/my-information/foundation").text

    def test_father_shares_creates_agreement_and_notifies(self, dad, mom):
        mom.post(f"{BASE_URL}/api/notifications/me/read")
        r = dad.post(f"{BASE_URL}/api/foundation-statement/share")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["agreement"]["status"] == "draft" and d["rev"] == 1 and d["viewer"] == "father"
        n = mom.get(f"{BASE_URL}/api/notifications/me").json()
        assert n["unread"] >= 1
        assert any("started your Co-Parenting Agreement" in i["message"] and i["link"] == "/coparenting-agreement" for i in n["items"])
        # father does NOT get his own notification
        assert not any("started your Co-Parenting Agreement" in i["message"] for i in dad.get(f"{BASE_URL}/api/notifications/me").json()["items"])
        assert mom.post(f"{BASE_URL}/api/notifications/me/read").json()["unread"] == 0
        assert mom.get(f"{BASE_URL}/api/notifications/me").json()["unread"] == 0

    def test_agreement_has_no_private_fields(self, mom):
        d = mom.get(f"{BASE_URL}/api/coparenting-agreement").json()
        txt = json.dumps(d)
        assert SECRET not in txt
        for k in ("purpose", "vision", "needs", "rate_joy", "bullying_concerns", "observed_stressors"):
            assert f'"{k}"' not in txt, k
        assert d["viewer"] == "mother" and d["needsResponse"] >= 1

    def test_cannot_accept_own_proposal(self, dad):
        r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "propose", "id": "phone_age", "value": "14"})
        assert r.status_code == 200, r.text
        r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "accept", "id": "phone_age"})
        assert r.status_code == 400

    def test_sign_blocked_until_all_agreed(self, dad):
        r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "sign", "name": "Casey Father"})
        assert r.status_code == 400

    def test_note_and_accept(self, mom, dad):
        r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "note", "id": "phone_age", "text": "ok"})
        assert r.status_code == 200
        r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "accept", "id": "phone_age"})
        assert r.status_code == 200
        assert r.json()["agreement"]["items"]["phone_age"]["value"] == "14"

    def test_resolve_all_sign_in_effect_start_change(self, mom, dad):
        st = dad.get(f"{BASE_URL}/api/coparenting-agreement").json()["agreement"]
        for iid, it in st["items"].items():
            a = it["accepted"]
            if a["mother"] and a["father"]:
                continue
            if a["father"] and not a["mother"]:
                r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "accept", "id": iid})
            elif a["mother"] and not a["father"]:
                r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "accept", "id": iid})
            else:
                r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "propose", "id": iid, "leaveOut": True})
                assert r.status_code == 200, (iid, r.text)
                r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "accept", "id": iid})
            assert r.status_code == 200, (iid, r.text)
        v = dad.get(f"{BASE_URL}/api/coparenting-agreement").json()["agreement"]["version"]
        r = dad.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "sign", "name": "Casey Father", "version": v})
        assert r.status_code == 200, r.text
        # mom signs -> but mom's readiness? gate 'start' for sign requires ready
        r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "sign", "name": "Morgan Mother", "version": v})
        assert r.status_code == 200, r.text
        assert r.json()["agreement"]["status"] == "in_effect"
        # delete not allowed once signed
        assert dad.delete(f"{BASE_URL}/api/coparenting-agreement").status_code == 409
        approved = r.json()["agreement"]["version"]
        r = mom.post(f"{BASE_URL}/api/coparenting-agreement/actions", json={"action": "start_change"})
        assert r.status_code == 400  # a signed agreement stays locked; open topics come by amendment
        exp = dad.get(f"{BASE_URL}/api/my-information/foundation").json()
        assert set(exp.keys()) == {"foundationStatement", "coParentingAgreement"}
        assert exp["coParentingAgreement"]["version"] == approved


class TestWithdraw:
    def test_delete_draft_before_signed(self, mom, dad):
        reseed()
        dad.put(f"{BASE_URL}/api/foundation-statement", json={"data": signed_data("Casey Father")})
        assert dad.post(f"{BASE_URL}/api/foundation-statement/share").status_code == 200
        mom.post(f"{BASE_URL}/api/notifications/me/read")
        r = dad.delete(f"{BASE_URL}/api/coparenting-agreement")
        assert r.status_code == 200 and r.json()["deleted"] is True
        assert dad.get(f"{BASE_URL}/api/coparenting-agreement").json()["agreement"] is None
        assert dad.get(f"{BASE_URL}/api/foundation-statement").json()["sharedAt"] is None
        n = mom.get(f"{BASE_URL}/api/notifications/me").json()
        assert any("stopped sharing" in i["message"] for i in n["items"] if not i["read"])


# ---------- hold / not set up / preview
class TestHoldAndPreview:
    def test_hold_share_403_neutral(self):
        s = login("parent2@test.com")
        s.put(f"{BASE_URL}/api/foundation-statement", json={"data": signed_data("Riley Parent")})
        r = s.post(f"{BASE_URL}/api/foundation-statement/share")
        assert r.status_code == 403, r.text
        assert r.json().get("detail") == "This case can't continue in the self-guided path."
        assert s.get(f"{BASE_URL}/api/coparenting-agreement").status_code == 403

    def test_not_set_up_403(self):
        s = login("parent1@test.com")
        assert s.get(f"{BASE_URL}/api/foundation-statement").status_code == 403

    def test_preview_unavailable_pair(self, mom, dad):
        for s in (mom, dad):
            assert s.get(f"{BASE_URL}/api/preview-submit/me").json() == {"available": False}
            assert s.post(f"{BASE_URL}/api/preview-submit/me").status_code == 403

    def test_preview_parent2(self):
        s = login("parent2@test.com")
        d = s.get(f"{BASE_URL}/api/preview-submit/me").json()
        assert d["available"] is True and d["configured"] is False
        assert SECRET not in json.dumps(d)
        assert set(d["preview"]["statement"]["answers"].keys()) <= set(
            s.get(f"{BASE_URL}/api/foundation-statement/share-preview").json()["fields"])
        r = s.post(f"{BASE_URL}/api/preview-submit/me")
        assert r.status_code in (400, 503), r.text

    def test_unauth(self):
        for p in ("/api/foundation-statement", "/api/coparenting-agreement", "/api/notifications/me",
                  "/api/coparenting-agreement/readiness", "/api/preview-submit/me"):
            assert requests.get(f"{BASE_URL}{p}").status_code == 401, p
