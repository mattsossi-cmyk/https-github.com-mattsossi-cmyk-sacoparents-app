"""Iter 78 (testing agent): gaps not covered by test_iter134 — judge/outsider 404 on threads, input validation,
nudge de-dup + content-free subject, unread counter drop, captions route."""
import os
import sys
import uuid

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import court_case, new_user, ref_parents  # noqa: E402

load_dotenv("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _setup():
    judge, pro = new_user(API, "judge", "G Judge"), new_user(API, "professional", "G Pro")
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"TEST-G-{uuid.uuid4().hex[:4]}", "requested_reports": ["family_violence", "co_parenting"]})
    assert r.status_code == 200, r.text
    ref = r.json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    case = court_case(API, pro, ref).json()
    sess = {}
    for inv in case["invitations"]:
        tok = inv["link"].split("invite=")[-1]
        s = new_user(API, "parent", f"P{inv['role']}", email=inv["invitee_email"], invite=tok)
        assert s.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
        sess[inv["role"]] = s
    return judge, pro, sess["a"], sess["b"], ref, case["id"]


def test_outsiders_and_validation():
    judge, pro, pa, pb, ref, cid = _setup()
    # judge (who ordered the case) never sees parent threads
    assert judge.get(f"{API}/joint/reports/{cid}/threads").status_code == 404
    assert judge.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "hi"}).status_code == 404
    # unrelated parent → 404
    stranger = _setup()[2]  # parent of a different case (parents can only register by invitation)
    assert stranger.get(f"{API}/joint/reports/{cid}/threads").status_code == 404
    assert stranger.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "hi"}).status_code == 404
    # other pro → 404 on threads
    other = new_user(API, "professional", "Other")
    assert other.get(f"{API}/joint/reports/{cid}/threads").status_code == 404
    assert other.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": "hi"}).status_code == 404
    # validation
    assert pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "   "}).status_code == 400
    assert pro.post(f"{API}/joint/reports/{cid}/threads/c/messages", json={"text": "hi"}).status_code == 404
    assert pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={}).status_code == 422
    # unauthenticated
    assert requests.get(f"{API}/joint/reports/{cid}/threads").status_code == 401
    assert requests.get(f"{API}/professional/orders").status_code == 401
    # parent cannot list orders
    assert pa.get(f"{API}/professional/orders").status_code == 403


def test_nudge_dedup_and_unread_counts():
    judge, pro, pa, pb, ref, cid = _setup()
    secret = f"SECRET_{uuid.uuid4().hex[:6]}"
    assert pro.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": f"first {secret}"}).status_code == 200
    assert pro.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": f"second {secret}"}).status_code == 200
    nudges = list(MONGO.communications.find({"case_id": cid, "kind": "parent_message_nudge"}, {"_id": 0}))
    assert len(nudges) == 1 and nudges[0]["to_role"] == "Parent B"
    assert secret not in nudges[0].get("subject", "") and secret not in (nudges[0].get("html") or nudges[0].get("body") or "")
    assert pb.get(f"{API}/me/unread-messages").json()["unread"] == 2
    assert pa.get(f"{API}/me/unread-messages").json()["unread"] == 0  # A never counts B's thread
    t = pb.get(f"{API}/joint/reports/{cid}/threads").json()
    assert t["side"] == "parent" and t["thread"] == "b" and len(t["messages"]) == 2 and all("triage" not in m for m in t["messages"])
    assert pb.get(f"{API}/me/unread-messages").json()["unread"] == 0
    # after B read, a new pro message nudges again
    assert pro.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": "third"}).status_code == 200
    assert MONGO.communications.count_documents({"case_id": cid, "kind": "parent_message_nudge"}) == 2
    # parent → pro unread counter + order unread
    assert pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "question about schedule"}).status_code == 200
    assert pro.get(f"{API}/me/unread-messages").json()["unread"] == 1
    assert pro.get(f"{API}/professional/orders/{ref['id']}").json()["unread"] == {"a": 1, "b": 0}
    pt = pro.get(f"{API}/joint/reports/{cid}/threads").json()
    assert pt["side"] == "professional" and set(pt["threads"]) == {"a", "b"} and pt["threads"]["a"]["joined"] is True
    assert pro.get(f"{API}/me/unread-messages").json()["unread"] == 0


def test_captions_route():
    r = requests.get(f"{API}/media/captions/judge-walkthrough.vtt")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/vtt") and r.text.startswith("WEBVTT")
    assert requests.get(f"{API}/media/captions/does-not-exist.vtt").status_code == 404
