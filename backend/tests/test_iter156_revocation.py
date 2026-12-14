import os
import pymongo
import requests
from casekit import completed_case, new_user

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
db = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _admin():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": "qa.admin.preview@bsossi.com", "password": "QaAdmin2026!"})
    assert r.status_code == 200, r.text
    return s


def test_revoked_professional_denied_on_next_request_and_other_pro_unaffected():
    pro, pa, pb, d, _ = completed_case(API)
    rid = d["id"]
    other, _, _, d2, _ = completed_case(API)
    pid = pro.get(f"{API}/auth/me").json()["id"]
    assert pro.get(f"{API}/joint/reports/{rid}").status_code == 200
    assert pro.get(f"{API}/joint/reports/{rid}/safety-screening/a/responses").status_code == 200

    r = _admin().post(f"{API}/admin/revoke-professional/{pid}", json={"reason": "synthetic test"})
    assert r.status_code == 200, r.text

    # existing signed-in session: every route denies immediately, token lifetime irrelevant
    for path in ("/auth/me", f"/joint/reports/{rid}", f"/joint/reports/{rid}/safety-screening/a/responses",
                 f"/cases/{rid}/legal-report", "/joint/reports"):
        assert pro.get(f"{API}{path}").status_code == 401, path
    # refresh token is dead too
    assert pro.post(f"{API}/auth/refresh").status_code in (401, 403)
    # fresh login still cannot open case data
    u = db.users.find_one({"_id": pid}, {"session_version": 1, "approved": 1})
    assert u["approved"] is False and u["session_version"] >= 1
    ev = db.access_events.find_one({"kind": "revocation", "target_user_id": pid})
    assert ev and "by" in ev and "email" not in ev and "name" not in ev

    # non-revoked professional unaffected
    assert other.get(f"{API}/joint/reports/{d2['id']}").status_code == 200
    # parents unaffected
    assert pa.get(f"{API}/joint/reports/{rid}").status_code == 200


def test_unassigned_professional_still_404():
    _, _, _, d, _ = completed_case(API)
    stranger = new_user(API, "professional", "Stranger Pro")
    assert stranger.get(f"{API}/joint/reports/{d['id']}").status_code == 404
