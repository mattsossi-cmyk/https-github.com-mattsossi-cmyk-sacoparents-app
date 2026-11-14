"""Iter 135 review (testing agent): orders portal progress %, read receipts, unread badges, finish, reply templates,
authorization isolation, court-ordered video assets. Uses non-@example.com fixtures and cleans up by id."""
import os
import sys
import uuid

import pymongo
import pytest
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import court_case, new_user

load_dotenv("/app/backend/.env")
ROOT = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
API = ROOT + "/api"
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
DOM = "sacoparentsalign.com"
CREATED_EMAILS: list = []
CREATED_REFS: list = []


def _email(tag):
    e = f"tst135_{tag}_{uuid.uuid4().hex[:6]}@{DOM}"
    CREATED_EMAILS.append(e)
    return e


def _user(role, name):
    return new_user(API, role, name, email=_email(role[:3]))


def _parents():
    return {"parent_a_name": "Ann TEST", "parent_a_email": _email("pa"), "parent_b_name": "Ben TEST", "parent_b_email": _email("pb")}


def _order(judge, pro):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-T{uuid.uuid4().hex[:4]}", "requested_reports": ["co_parenting"]})
    assert r.status_code == 200, r.text
    CREATED_REFS.append(r.json())
    return r.json()


@pytest.fixture(scope="module")
def world():
    judge, pro = _user("judge", "TEST Judge"), _user("professional", "TEST Pro")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    si = pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites")
    assert si.status_code == 200, si.text
    case = court_case(API, pro, ref).json()
    sess = {}
    for inv in case["invitations"]:
        tok = inv["link"].split("invite=")[-1]
        s = new_user(API, "parent", f"{'Ann' if inv['role']=='a' else 'Ben'} TEST", email=inv["invitee_email"], invite=tok)
        assert s.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
        sess[inv["role"]] = s
    yield {"judge": judge, "pro": pro, "ref": ref, "cid": case["id"], "pa": sess["a"], "pb": sess["b"]}
    # cleanup only what we created
    ids = [u["_id"] for u in MONGO.users.find({"email": {"$in": [e.lower() for e in CREATED_EMAILS]}}, {"_id": 1})]
    for r in CREATED_REFS:
        MONGO.parent_messages.delete_many({"case_id": r.get("case_id")})
        MONGO.joint_reports.delete_many({"id": r.get("case_id")})
        MONGO.invitations.delete_many({"report_id": r.get("case_id")})
        MONGO.court_referrals.delete_many({"id": r["id"]})
    MONGO.foundation_statements.delete_many({"user_id": {"$in": ids}})
    MONGO.users.delete_many({"_id": {"$in": ids}})


# Orders list shape: progress + parent_seen
def test_orders_list_shape(world):
    d = world["pro"].get(f"{API}/professional/orders").json()
    o = next(i for i in d["items"] if i["id"] == world["ref"]["id"])
    assert o["stage"] == "in_progress"
    for r in ("a", "b"):
        p = o["case"]["participants"][r]["progress"]
        assert set(["assessment", "assessment_label", "foundation", "foundation_shared"]) <= set(p)
        assert o["parent_seen"][r] == {"last_seen_at": None, "unseen": 0, "sent": 0}


# Progress percentages (counts only)
def test_progress_percentages(world):
    pa, pro, cid, rid = world["pa"], world["pro"], world["cid"], world["ref"]["id"]
    r = pa.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 7, "total": 12})
    assert r.status_code == 200 and r.json()["percent"] == 58
    pa.put(f"{API}/foundation/mine", json={"fields": {"child_name": "Jo", "shared_purpose": "x", "vision": "y", "strengths": "z", "priorities": ["school"], "goals": ["calm"]}})
    o = pro.get(f"{API}/professional/orders/{rid}").json()
    a, b = o["case"]["participants"]["a"]["progress"], o["case"]["participants"]["b"]["progress"]
    assert a["assessment"] == 58 and a["foundation"] == 46, a
    assert b["assessment"] == 0 and b["foundation"] == 0
    assert pro.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 1, "total": 2}).status_code == 404
    outsider = _user("professional", "Outsider")
    assert outsider.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 1, "total": 2}).status_code in (403, 404)
    stored = MONGO.joint_reports.find_one({"id": cid})["progress"]["a"]
    assert set(stored) == {"answered", "total", "updated_at"}


# Read receipts + unread badges
def test_read_receipts_and_unread(world):
    pa, pro, cid, rid = world["pa"], world["pro"], world["cid"], world["ref"]["id"]
    assert pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Hello Ann TEST"}).status_code == 200
    o = pro.get(f"{API}/professional/orders/{rid}").json()
    assert o["parent_seen"]["a"] == {"last_seen_at": None, "unseen": 1, "sent": 1}
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 1
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 1
    assert next(x for x in pa.get(f"{API}/joint/reports").json() if x["id"] == cid)["unread_messages"] == 1
    th = pa.get(f"{API}/joint/reports/{cid}/threads").json()
    assert th["new_count"] == 1 and sum(1 for m in th["messages"] if m.get("new")) == 1
    for m in th["messages"]:
        assert "triage" not in m and "flag_alert_sent_at" not in m
    assert next(x for x in pa.get(f"{API}/joint/reports").json() if x["id"] == cid)["unread_messages"] == 0
    o = pro.get(f"{API}/professional/orders/{rid}").json()
    assert o["parent_seen"]["a"]["unseen"] == 0 and o["parent_seen"]["a"]["last_seen_at"]
    t = pro.get(f"{API}/joint/reports/{cid}/threads").json()["threads"]["a"]
    assert t["last_seen_at"] and t["unseen"] == 0


# Authorization isolation
def test_authorization(world):
    pa, pb, cid, rid = world["pa"], world["pb"], world["cid"], world["ref"]["id"]
    pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "TEST reply from A"})
    th = pb.get(f"{API}/joint/reports/{cid}/threads").json()
    assert th["thread"] == "b" and all(m["thread"] == "b" for m in th["messages"])
    assert "TEST reply from A" not in str(th) and "Hello Ann TEST" not in str(th)
    assert pb.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "sneaky"}).status_code in (403, 404)
    assert pa.get(f"{API}/joint/reports/{cid}/threads").json()["messages"][-1].get("triage") is None
    assert "triage" not in pa.get(f"{API}/joint/reports/{cid}/threads").json()["messages"][-1]
    other = _user("professional", "Other Pro")
    assert other.get(f"{API}/professional/orders/{rid}").status_code == 404
    assert other.post(f"{API}/professional/orders/{rid}/finish", json={"note": "not mine at all"}).status_code == 404
    assert other.get(f"{API}/joint/reports/{cid}/threads").status_code in (403, 404)


# Reply templates
def test_reply_templates(world):
    pro = _user("professional", "Tmpl Pro")
    d = pro.get(f"{API}/me/reply-templates").json()["templates"]
    assert [t["key"] for t in d] == ["welcome", "reminder", "next_steps"] and not any(t["custom"] for t in d)
    s = pro.put(f"{API}/me/reply-templates", json={"welcome": "Hi {parent}, TEST.", "reminder": "", "next_steps": ""}).json()["templates"]
    assert s[0]["custom"] and s[0]["text"] == "Hi {parent}, TEST." and not s[1]["custom"] and not s[2]["custom"]
    assert pro.get(f"{API}/me/reply-templates").json()["templates"][0]["text"] == "Hi {parent}, TEST."
    r = pro.put(f"{API}/me/reply-templates", json={"welcome": "", "reminder": "", "next_steps": ""}).json()["templates"]
    assert not any(t["custom"] for t in r) and r[0]["text"] == d[0]["text"]
    assert world["pa"].get(f"{API}/me/reply-templates").status_code == 403


# Finish order
def test_finish(world):
    judge, pro = world["judge"], world["pro"]
    pending = _order(judge, pro)
    assert pro.post(f"{API}/professional/orders/{pending['id']}/finish", json={"note": "Parents settled."}).status_code == 400
    rid = world["ref"]["id"]
    assert pro.post(f"{API}/professional/orders/{rid}/finish", json={"note": "abc"}).status_code == 400
    r = pro.post(f"{API}/professional/orders/{rid}/finish", json={"note": "TEST closing note for the court."})
    assert r.status_code == 200, r.text
    o = r.json()
    assert o["stage"] == "finished" and o["closed"] and o["closing_note"] == "TEST closing note for the court." and o["closed_at"]
    lst = pro.get(f"{API}/professional/orders").json()
    assert lst["counts"]["finished"] >= 1 and next(i for i in lst["items"] if i["id"] == rid)["stage"] == "finished"
    again = pro.post(f"{API}/professional/orders/{rid}/finish", json={"note": "again please"})
    assert again.status_code == 400 and "already finished" in again.text
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == rid)
    assert row["stage"]["label"] == "Closed by professional" and row["stage"]["closed"] and row["status"] == "closed" and row["closing_note"]


# Video assets + stats
@pytest.mark.parametrize("path,ctype", [("/court-ordered-parents.mp4", "video/mp4"), ("/court-ordered-parents.vtt", "text/vtt"),
                                        ("/api/media/captions/court-ordered-parents.vtt", "text/vtt"), ("/court-ordered-parents-poster.jpg", "image/jpeg")])
def test_assets(path, ctype):
    r = requests.get(f"{ROOT}{path}", timeout=30, headers={"Range": "bytes=0-100"}, stream=True)
    assert r.status_code in (200, 206) and ctype in r.headers.get("content-type", ""), (path, r.status_code, r.headers.get("content-type"))


def test_video_stat_event():
    r = requests.post(f"{API}/video-stats/event", json={"video": "court-ordered-parents", "page": "court-ordered", "event": "play"}, timeout=10)
    assert r.status_code == 200, r.text
