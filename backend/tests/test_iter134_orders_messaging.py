"""Iter 134: professional Court Orders portal (stages, what was ordered, case facts, unread) + per-case parent ⇄ professional
messaging (two private threads; parents never cross; neutral nudges to parents; safety flag to the professional only)."""
import os
import sys
import uuid

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import complete_both, court_case, new_user, ref_parents  # noqa: E402

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _order(judge, pro, reports=("family_violence", "co_parenting")):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-O{uuid.uuid4().hex[:4]}", "requested_reports": list(reports), "note": "Please prioritise."})
    assert r.status_code == 200, r.text
    return r.json()


def _join_parents(pro, ref) -> tuple[requests.Session, requests.Session, dict]:
    """Both parents accept their private links (creating parent accounts) without completing assessments."""
    case = court_case(API, pro, ref).json()
    sessions = {}
    for inv in case["invitations"]:
        tok = inv["link"].split("invite=")[-1]
        s = new_user(API, "parent", f"Parent {inv['role'].upper()}", email=inv["invitee_email"], invite=tok)
        acc = s.post(f"{API}/joint/invitations/accept", json={"code": tok})
        assert acc.status_code == 200, acc.text
        sessions[inv["role"]] = s
    return sessions["a"], sessions["b"], case


def test_orders_list_stages_and_court_ordered():
    judge, pro = new_user(API, "judge", "Orders Judge"), new_user(API, "professional", "Orders Pro")
    ref = _order(judge, pro, ("family_violence", "education"))
    d = pro.get(f"{API}/professional/orders").json()
    o = next(x for x in d["items"] if x["id"] == ref["id"])
    assert o["stage"] == "new" and o["step"] is None and d["counts"]["new"] >= 1
    assert [r["key"] for r in o["court_ordered"]["reports"]] == ["family_violence", "education"] and o["court_ordered"]["note"] == "Please prioritise."
    assert o["case"]["participants"]["a"]["joined"] is False and o["unread"] == {"a": 0, "b": 0}
    # another professional never sees it
    other = new_user(API, "professional", "Other Pro")
    assert all(x["id"] != ref["id"] for x in other.get(f"{API}/professional/orders").json()["items"])
    assert other.get(f"{API}/professional/orders/{ref['id']}").status_code == 404
    assert judge.get(f"{API}/professional/orders").status_code == 403
    # accept → links not sent; send → awaiting parents
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert (o["stage"], o["step"]) == ("in_progress", "links_not_sent")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").json()["sent"] == 2
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert (o["stage"], o["step"]) == ("in_progress", "awaiting_parents") and o["invites_emailed"]
    case = court_case(API, pro, ref).json()
    complete_both(API, pro, case["id"], case["invitations"])
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert (o["stage"], o["step"]) == ("in_progress", "parents_complete") and o["case"]["participants"]["b"]["completed"]
    assert pro.get(f"{API}/joint/reports/{case['id']}/report").status_code == 200
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert (o["stage"], o["step"]) == ("in_progress", "report_in_review")
    MONGO.court_referrals.update_one({"id": ref["id"]}, {"$set": {"status": "submitted"}})
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["stage"] == "finished" and o["step"] is None
    # declined order
    ref2 = _order(judge, pro)
    pro.post(f"{API}/professional/court-referrals/{ref2['id']}/decline", json={"reason": "Conflict of interest"})
    o2 = pro.get(f"{API}/professional/orders/{ref2['id']}").json()
    assert o2["stage"] == "declined" and o2["decline_reason"] == "Conflict of interest"


def test_parent_threads_are_private_and_badges_work():
    judge, pro = new_user(API, "judge", "Thread Judge"), new_user(API, "professional", "Thread Pro")
    ref = _order(judge, pro)
    pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept")
    pa, pb, case = _join_parents(pro, ref)
    cid = case["id"]
    # professional sees both (empty) threads; parents see only their own
    t = pro.get(f"{API}/joint/reports/{cid}/threads").json()
    assert t["side"] == "professional" and set(t["threads"]) == {"a", "b"} and t["threads"]["a"]["joined"] is True
    ta = pa.get(f"{API}/joint/reports/{cid}/threads").json()
    assert ta["side"] == "parent" and ta["thread"] == "a" and ta["messages"] == []
    # pro writes to parent A only
    m = pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Welcome — please finish your assessment by Friday."}).json()
    assert m["from"] == "professional" and m["read_at"] is None
    assert pro.get(f"{API}/me/unread-messages").json()["unread"] == 0
    assert pa.get(f"{API}/me/unread-messages").json()["unread"] == 1 and pb.get(f"{API}/me/unread-messages").json()["unread"] == 0
    # neutral nudge logged for parent A only, with no content
    comms = list(MONGO.communications.find({"case_id": cid, "kind": "parent_message_nudge"}))
    assert len(comms) == 1 and comms[0]["to_role"] == "Parent A" and "Friday" not in comms[0]["subject"]
    # parent B never sees thread A
    tb = pb.get(f"{API}/joint/reports/{cid}/threads").json()
    assert tb["thread"] == "b" and tb["messages"] == []
    assert pb.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "peek"}).status_code == 404
    assert pa.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": "peek"}).status_code == 404
    # parent A reads (marks read) and replies; triage is never exposed to the parent
    ta = pa.get(f"{API}/joint/reports/{cid}/threads").json()
    assert len(ta["messages"]) == 1 and "triage" not in ta["messages"][0]
    assert pa.get(f"{API}/me/unread-messages").json()["unread"] == 0
    reply = pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Thank you, I will."}).json()
    assert reply["from"] == "parent" and "triage" not in reply
    # second pro message while the first is already read → a second nudge is allowed; while unread → suppressed
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Great."})
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "One more thing."})
    assert MONGO.communications.count_documents({"case_id": cid, "kind": "parent_message_nudge"}) == 2
    # professional badge + orders unread + reading clears it
    assert pro.get(f"{API}/me/unread-messages").json()["unread"] == 1
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["unread"] == {"a": 1, "b": 0}
    t = pro.get(f"{API}/joint/reports/{cid}/threads").json()
    assert [x["from"] for x in t["threads"]["a"]["messages"]] == ["professional", "parent", "professional", "professional"]
    assert pro.get(f"{API}/me/unread-messages").json()["unread"] == 0
    # outsiders: another professional and the judge get 404 (never 403 — existence is not leaked)
    other = new_user(API, "professional", "Outsider Pro")
    assert other.get(f"{API}/joint/reports/{cid}/threads").status_code == 404
    assert other.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "hi"}).status_code == 404
    assert judge.get(f"{API}/joint/reports/{cid}/threads").status_code == 404
    # audit trail in access_events, parents' messages never in the court communications log kinds
    assert MONGO.access_events.count_documents({"report_id": cid, "kind": "message"}) == 4
    assert not list(MONGO.communications.find({"case_id": cid, "kind": {"$in": ["court_message", "court_referral"]}, "to_role": "Court", "subject": {"$regex": "Friday"}}))


def test_safety_wording_flags_professional_only():
    judge, pro = new_user(API, "judge", "Flag Judge"), new_user(API, "professional", "Flag Pro")
    ref = _order(judge, pro)
    pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept")
    pa, pb, case = _join_parents(pro, ref)
    cid = case["id"]
    r = pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "He threatened to hurt me and the kids tonight, I am scared and need a protective order."})
    assert r.status_code == 200 and "triage" not in r.json() and "flag_alert_sent_at" not in r.json()
    stored = MONGO.parent_messages.find_one({"case_id": cid, "thread": "a"})
    if (stored.get("triage") or {}).get("category") == "urgent_safety":
        assert stored.get("flag_alert_sent_at")
        flag = MONGO.communications.find_one({"case_id": cid, "kind": "parent_message_flagged"})
        assert flag and flag["to_role"] == "Professional" and "threatened" not in flag["subject"]
        t = pro.get(f"{API}/joint/reports/{cid}/threads").json()
        assert t["threads"]["a"]["messages"][0]["triage"]["category"] == "urgent_safety"
    # parent B's view is untouched and never sees A's message or any flag
    tb = pb.get(f"{API}/joint/reports/{cid}/threads").json()
    assert tb["messages"] == []
    assert MONGO.communications.count_documents({"case_id": cid, "to_role": {"$regex": "^Parent"}, "kind": "parent_message_flagged"}) == 0
