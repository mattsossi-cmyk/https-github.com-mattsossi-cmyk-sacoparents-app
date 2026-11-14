"""Iter 137: parent mobile numbers + per-parent text rule on referrals, Twilio-backed texting (graceful when unconfigured),
judge digest parent-attention flags (notices unconfirmed / messages unopened 7+ days)."""
import asyncio
import logging
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pymongo
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import court_case, new_user, ref_parents  # noqa: E402

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _order(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-H{uuid.uuid4().hex[:4]}", "requested_reports": ["family_violence", "co_parenting"], **extra})
    assert r.status_code == 200, r.text
    return r.json()


def test_phone_fields_text_modes_and_graceful_texting():
    sys.path.insert(0, "/app/backend")
    from sms import normalize_phone, parent_text_body
    assert normalize_phone("(210) 555-0142") == "+12105550142" and normalize_phone("1 210 555 0142") == "+12105550142" and normalize_phone("+44 20 7946 0958") == "+442079460958"
    assert normalize_phone("12345") == "" and normalize_phone("") == ""
    assert "https://x/l" in parent_text_body("link", "Pro", "https://x/l", "SA-1") and "SA-1" in parent_text_body("link", "Pro", "https://x/l", "SA-1")
    neutral = parent_text_body("neutral", "Pro", "https://x/l", "SA-1")
    assert "https://x/l" not in neutral and "SA-1" not in neutral and "Check your email from Pro" in neutral and "STOP" in neutral
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _order(judge, pro, parent_a_phone="(210) 555-0142", parent_a_text_mode="link", parent_b_phone="bad", parent_b_text_mode="none")
    assert ref["parent_a_phone"] == "+12105550142" and ref["parent_a_text_mode"] == "link" and ref["parent_b_phone"] == "" and ref["parent_b_text_mode"] == "none"
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    # professional can correct a parent's contact; bad numbers rejected
    assert pro.patch(f"{API}/professional/court-referrals/{ref['id']}/parent-contact", json={"role": "b", "phone": "555", "text_mode": "neutral"}).status_code == 400
    r = pro.patch(f"{API}/professional/court-referrals/{ref['id']}/parent-contact", json={"role": "b", "phone": "210-555-0199", "text_mode": "neutral"})
    assert r.status_code == 200 and r.json()["parent_b_phone"] == "+12105550199"
    other = new_user(API, "professional", "Other")
    assert other.patch(f"{API}/professional/court-referrals/{ref['id']}/parent-contact", json={"role": "a", "phone": "2105550100"}).status_code == 404
    inv = pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()
    assert inv["parent_a_phone"] == "+12105550142" and inv["parent_b_text_mode"] == "neutral" and inv["texts_sent_at"] is None
    # send-invites emails and attempts texts; without Twilio keys it reports skipped reasons instead of failing
    r = pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites")
    assert r.status_code == 200 and r.json()["sent"] == 2 and "texts" in r.json()
    t = r.json()["texts"]
    configured = all(os.environ.get(k) for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER"))
    if not configured:
        assert t["sent"] == 0 and {s["reason"] for s in t["skipped"]} == {"texting not configured"}
        r2 = pro.post(f"{API}/professional/court-referrals/{ref['id']}/text-parents")
        assert r2.status_code == 200 and r2.json()["sent"] == 0
        assert MONGO.communications.count_documents({"case_id": ref["case_id"], "kind": "invitation_sms"}) == 0
    assert other.post(f"{API}/professional/court-referrals/{ref['id']}/text-parents").status_code == 404
    # judge never sees a text body; referral row carries the rule only
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == ref["id"])
    assert row["parent_a_text_mode"] == "link" and row["parent_b_phone"] == "+12105550199"


def test_judge_digest_flags_unconfirmed_notices_and_unopened_messages():
    sys.path.insert(0, "/app/backend")
    from judge_digest import build_digest, parent_attention
    now = datetime.now(timezone.utc).replace(microsecond=0)
    case = {"id": "c1", "court_referral_id": "r1", "participants": {"a": {"user_id": "u1", "joined_at": (now - timedelta(days=9)).isoformat()}, "b": {"user_id": "u2", "joined_at": (now - timedelta(days=2)).isoformat()}},
            "court_notice_ack": {}}
    flags = parent_attention(case, {"b": (now - timedelta(days=8)).isoformat()}, today=now)
    assert flags == ["Parent A has not confirmed the court-referred notices (joined 9 days ago)", "Parent B has not opened the professional's messages for 8 days"]
    case["court_notice_ack"] = {"a": {"at": "x"}}
    assert parent_attention(case, {"a": (now - timedelta(days=3)).isoformat()}, today=now) == []  # confirmed + recent message → nothing
    assert parent_attention({**case, "closed_at": "x"}, {"b": (now - timedelta(days=30)).isoformat()}, today=now) == []
    assert parent_attention(None, None) == []
    ref = {"id": "r1", "cause_number": "2026-CI-1", "status": "accepted", "professional_name": "Pro", "case_id": "c1", "case_code": "SA-1"}
    d = build_digest({"name": "Judge"}, [ref], {"c1": {**case, "court_notice_ack": {}}}, {}, "https://x.test", "Align", {"c1": {"b": (now - timedelta(days=8)).isoformat()}})
    assert "Parent attention (7+ days)" in d["html"] and "has not confirmed the court-referred notices" in d["html"] and "has not opened the professional" in d["html"]
    assert d["counts"]["attention"] == 2 and "2 parent items needing attention" in d["html"]
    assert "No message content" in d["html"]


def test_judge_digest_live_run_marks_real_case():
    sys.path.insert(0, "/app/backend")
    from motor.motor_asyncio import AsyncIOMotorClient
    from judge_digest import run_judge_digests
    judge_email = f"digest.judge.{uuid.uuid4().hex[:6]}@example.com"
    judge, pro = new_user(API, "judge", "Digest Judge", email=judge_email), new_user(API, "professional", "P")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    case = court_case(API, pro, ref).json()
    inv = case["invitations"][0]
    tok = inv["link"].split("invite=")[-1]
    pa = new_user(API, "parent", "PA", email=inv["invitee_email"], invite=tok)
    assert pa.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
    pro.post(f"{API}/joint/reports/{case['id']}/threads/a/messages", json={"text": "Old unopened"})
    old = (datetime.now(timezone.utc) - timedelta(days=9)).isoformat()
    MONGO.parent_messages.update_many({"case_id": case["id"], "thread": "a"}, {"$set": {"at": old}})
    MONGO.joint_reports.update_one({"id": case["id"]}, {"$set": {"participants.a.joined_at": old}})
    sent = []

    async def fake_send(**kw):
        sent.append(kw)

    class _DB:
        def __init__(self):
            self._c = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]

        def __getattr__(self, k):
            return getattr(self._c, k)

    asyncio.run(run_judge_digests(_DB(), fake_send, lambda: "https://x.test", "Align", logging.getLogger("t")))
    mine = [m for m in sent if m["to"] == judge_email]
    assert len(mine) == 1
    html = mine[0]["html"]
    assert "Parent A has not confirmed the court-referred notices" in html and "Parent A has not opened the professional's messages for 9 days" in html
    assert "Old unopened" not in html and "Parent B has not" not in html  # B never joined → no flags; no content
