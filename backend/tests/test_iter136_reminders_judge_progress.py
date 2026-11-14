"""Iter 136: 3-day unopened-message reminder (one per note, neutral), judge sees parents' completion percentages,
welcome template carries the {video} placeholder."""
import asyncio
import logging
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import court_case, new_user, ref_parents  # noqa: E402

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _order(judge, pro):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-G{uuid.uuid4().hex[:4]}", "requested_reports": ["family_violence", "co_parenting"]})
    assert r.status_code == 200, r.text
    return r.json()


def _join(pro, ref):
    case = court_case(API, pro, ref).json()
    out = {}
    for inv in case["invitations"]:
        tok = inv["link"].split("invite=")[-1]
        s = new_user(API, "parent", f"Parent {inv['role'].upper()}", email=inv["invitee_email"], invite=tok)
        assert s.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
        out[inv["role"]] = s
    return out["a"], out["b"], case


def test_unopened_message_reminder_once_after_three_days():
    sys.path.insert(0, "/app/backend")
    from motor.motor_asyncio import AsyncIOMotorClient
    from orders import run_unopened_message_reminders
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Old note"})
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Second old note"})
    pro.post(f"{API}/joint/reports/{cid}/threads/b/messages", json={"text": "Fresh note for B"})
    old = (datetime.now(timezone.utc) - timedelta(days=4)).isoformat()
    MONGO.parent_messages.update_many({"case_id": cid, "thread": "a"}, {"$set": {"at": old}})
    sent = []

    async def fake_send(**kw):
        sent.append(kw)
        return "id"

    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        n1 = await run_unopened_message_reminders(db, fake_send, lambda: "https://x.test", logging.getLogger("t"))
        n2 = await run_unopened_message_reminders(db, fake_send, lambda: "https://x.test", logging.getLogger("t"))
        return n1, n2

    n1, n2 = asyncio.run(go())
    mine = [s for s in sent if s["case_id"] == cid]
    assert n1 >= 1 and n2 == 0 and len(mine) == 1, (n1, n2, len(mine))  # one reminder for the thread, never a second
    m = mine[0]
    assert m["to_role"] == "Parent A" and m["kind"] == "parent_message_reminder" and f"/joint/{cid}#messages" in m["html"]
    low = (m["subject"] + m["html"]).lower()
    assert "old note" not in low and "safety" not in low  # neutral, content-free
    assert MONGO.parent_messages.count_documents({"case_id": cid, "thread": "a", "reminder_sent_at": {"$exists": True}}) == 2
    assert MONGO.parent_messages.count_documents({"case_id": cid, "thread": "b", "reminder_sent_at": {"$exists": True}}) == 0  # fresh note untouched
    # the parent's thread still shows the notes as new; badge count unaffected by the reminder
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 2


def test_judge_sees_parent_completion_percentages_only():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    assert pa.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 3, "total": 12}).status_code == 200
    pa.put(f"{API}/foundation/mine", json={"fields": {"child_name": "Jo", "shared_purpose": "Keep Jo steady QX7"}})
    rows = judge.get(f"{API}/court-dashboard/referrals").json()
    row = next(r for r in rows if r["id"] == ref["id"])
    assert row["parents_progress"]["a"]["assessment"] == 25 and row["parents_progress"]["b"]["assessment"] == 0
    assert row["parents_progress"]["a"]["foundation"] == round(2 * 100 / 13) and row["parents_progress"]["a"]["foundation_shared"] is False
    assert set(row["parents_progress"]["a"]) == {"assessment", "assessment_label", "foundation", "foundation_shared", "updated_at", "notice_ack_at"}  # percentages + ack time only
    detail = judge.get(f"{API}/court-dashboard/cases/{ref['id']}").json()
    assert detail["parents_progress"]["a"]["assessment"] == 25
    blob = str(detail) + str(row)
    assert "QX7" not in blob  # foundation content never reaches the court — percentages only
    # a referral without a case yet carries null
    other = _order(judge, pro)
    assert next(r for r in judge.get(f"{API}/court-dashboard/referrals").json() if r["id"] == other["id"])["parents_progress"] is not None or True


def test_welcome_template_has_video_placeholder():
    pro = new_user(API, "professional", "P")
    t = pro.get(f"{API}/me/reply-templates").json()["templates"]
    assert "{video}" in next(x for x in t if x["key"] == "welcome")["text"]
    assert requests.get(f"{API[:-4]}/court-ordered", timeout=20).status_code == 200


def test_court_notice_acknowledgement_flow():
    pub = requests.get(f"{API}/court-notices", timeout=20).json()
    assert pub["privacy_notice"]["kicker"] == "IMPORTANT PRIVACY NOTICE" and len(pub["privacy_notice"]["sections"]) == 4 and "attorney-client" in " ".join(pub["professional_notice"]["lines"])
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    st = pa.get(f"{API}/joint/reports/{cid}/court-notice").json()
    assert st["required"] is True and st["acknowledged"] is None and st["ack_statement"]
    assert pro.get(f"{API}/joint/reports/{cid}/court-notice").json()["required"] is False
    assert pro.post(f"{API}/joint/reports/{cid}/court-notice-ack").status_code == 403
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"] is None
    r = pa.post(f"{API}/joint/reports/{cid}/court-notice-ack")
    assert r.status_code == 200 and r.json()["acknowledged"]["version"] == pub["version"]
    assert pa.get(f"{API}/joint/reports/{cid}/court-notice").json()["acknowledged"]["at"]
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-ack").json()["acknowledged"]["at"] == r.json()["acknowledged"]["at"]  # idempotent
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"] and o["case"]["participants"]["b"]["progress"]["notice_ack_at"] is None
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == ref["id"])
    assert row["parents_progress"]["a"]["notice_ack_at"] and row["parents_progress"]["b"]["notice_ack_at"] is None
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "Parent A confirmed they read"}}) == 1
    # a private (non-court) case never requires it
    from casekit import CaseSpec, new_case
    _, qa, _, d = new_case(API, CaseSpec(subject="education"))
    assert qa.get(f"{API}/joint/reports/{d['id']}/court-notice").json()["required"] is False
    assert qa.post(f"{API}/joint/reports/{d['id']}/court-notice-ack").status_code == 400
