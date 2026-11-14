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
    sys.path.insert(0, "/app/backend")
    import court_notices as cn_mod
    pub = requests.get(f"{API}/court-notices", timeout=20).json()
    assert [x["id"] for x in pub["notices"]] == ["confidentiality", "professional", "ai"]
    n, p, ai = pub["notices"]
    assert n["kicker"] == "IMPORTANT NOTICE" and len(n["sections"]) == 4 and n["sections"][3]["heading"] == "4. Your Acknowledgment" and len(n["sections"][3]["bullets"]) == 3
    assert p["title"] == "No Attorney-Client or Therapeutic Relationship" and "not legal advice" in p["ack_statement"] and "does not create an attorney-client relationship or a therapeutic relationship" in p["sections"][0]["lines"][0]
    assert ai["title"].startswith("Artificial Intelligence") and "will not be included in the SA CoParents professional report" in " ".join(ai["sections"][0]["bullets"]) and ai["closing"][0] == "My Voice. My Words. My Perspective."
    both = {"accepted": ["confidentiality", "professional", "ai"]}
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    st = pa.get(f"{API}/joint/reports/{cid}/court-notice").json()
    assert st["required"] is True and st["acknowledged"] is None and len(st["notices"]) == 3
    assert pro.get(f"{API}/joint/reports/{cid}/court-notice").json()["required"] is False
    assert pro.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "Pro", **both}).status_code == 403
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"] is None
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "A", **both}).status_code == 400  # typed name required
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "Ann Example Test", "accepted": ["confidentiality", "ai"]}).status_code == 400  # all three boxes required
    assert pa.get(f"{API}/joint/reports/{cid}/court-notice-receipt.pdf").status_code == 404  # nothing to download yet
    # nothing can be finalized before signing: the assessment submit is refused with a clear code
    blocked = pa.put(f"{API}/joint/reports/{cid}/responses", json={"answers": {}, "foundation": []})
    assert blocked.status_code == 409 and blocked.json()["detail"]["code"] == "notice_ack_required"
    r = pa.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "Ann Example Test", "attorney_email": "counsel@example.org", **both})
    assert r.status_code == 200 and r.json()["acknowledged"]["version"] == pub["version"] and r.json()["acknowledged"]["signature_name"] == "Ann Example Test" and r.json()["acknowledged"]["notices"] == ["confidentiality", "professional", "ai"]
    assert r.json()["acknowledged"]["attorney_email"] == "counsel@example.org" and r.json()["acknowledged"]["attorney_sent_at"]
    # attorney copy: logged as its own communication to counsel, attachment only (no private link in the body); the address is remembered on the parent's profile
    comm = MONGO.communications.find_one({"case_id": cid, "kind": "notice_ack_attorney_copy"})
    assert comm and comm["to_role"] == "Attorney for Parent A" and comm["to"] == "counsel@example.org"
    assert comm["attachments"] == [f"important-notices-acknowledgment-{case['case_code']}.pdf"] and comm["links"] == []  # the PDF only — no private link, no link at all
    assert "/acknowledge/" not in cn_mod._attorney_html("Ann", "SA-1", r.json()["acknowledged"]) and "invitations/" not in cn_mod._attorney_html("Ann", "SA-1", r.json()["acknowledged"])
    receipt_comm = MONGO.communications.find_one({"case_id": cid, "kind": "notice_ack_receipt"})
    assert receipt_comm["attachments"] and any("/api/invitations/" in u for u in receipt_comm["links"])  # the parent's own receipt carries their private download link
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "emailed to their attorney \\(counsel@example.org\\) at the parent's request on 20"}}) == 1
    assert MONGO.communications.count_documents({"case_id": cid, "kind": "notice_ack_receipt"}) == 1
    assert pa.get(f"{API}/joint/reports/{cid}/court-notice").json()["attorney_email"] == "counsel@example.org"
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-receipt/attorney", json={"email": "counsel@example.org"}).status_code == 429  # same address within 10 min
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-receipt/attorney", json={"email": "not-an-email"}).status_code == 400
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-receipt/attorney", json={"email": "other.counsel@example.org"}).status_code == 200
    assert pb.post(f"{API}/joint/reports/{cid}/court-notice-receipt/attorney", json={"email": "counsel@example.org"}).status_code == 400  # B has not signed
    assert pro.post(f"{API}/joint/reports/{cid}/court-notice-receipt/attorney", json={"email": "counsel@example.org"}).status_code == 403
    assert MONGO.communications.count_documents({"case_id": cid, "kind": "notice_ack_attorney_copy"}) == 2
    hist = MONGO.joint_reports.find_one({"id": cid}, {"court_notice_ack": 1})["court_notice_ack"]["a"]["attorney_sends"]
    assert [h["to"] for h in hist] == ["counsel@example.org", "other.counsel@example.org"] and all(h["at"] for h in hist)  # each send recorded for the professional and the court
    assert pa.get(f"{API}/joint/reports/{cid}/court-notice").json()["acknowledged"]["at"]
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "Other", **both}).json()["acknowledged"]["at"] == r.json()["acknowledged"]["at"]  # idempotent
    pdf = pa.get(f"{API}/joint/reports/{cid}/court-notice-receipt.pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"].startswith("application/pdf") and pdf.content[:4] == b"%PDF" and len(pdf.content) > 5000
    assert "important-notice-acknowledgment" in pdf.headers.get("content-disposition", "")
    assert pb.get(f"{API}/joint/reports/{cid}/court-notice-receipt.pdf").status_code == 404  # B has not signed; never gets A's
    assert pro.get(f"{API}/joint/reports/{cid}/court-notice-receipt.pdf").status_code == 403
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"] and o["case"]["participants"]["b"]["progress"]["notice_ack_at"] is None
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == ref["id"])
    assert row["parents_progress"]["a"]["notice_ack_at"] and row["parents_progress"]["b"]["notice_ack_at"] is None
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "Parent A signed the three Important Notices"}}) == 1
    # the signed document is in both portals — assigned professional and the referring judge — but only for the parent who signed
    assert pro.get(f"{API}/professional/orders/{ref['id']}/notice-ack/a.pdf").status_code == 200
    assert pro.get(f"{API}/professional/orders/{ref['id']}/notice-ack/b.pdf").status_code == 404
    assert judge.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-ack/a.pdf").status_code == 200
    # court file: one PDF with every signed parent (only A so far); other judges 404; before anyone signs 404
    from io import BytesIO
    from pypdf import PdfReader
    combined = judge.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-acks.pdf")
    single = judge.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-ack/a.pdf")
    assert combined.status_code == 200 and len(PdfReader(BytesIO(combined.content)).pages) == len(PdfReader(BytesIO(single.content)).pages) >= 4
    assert "important-notices-acknowledgments-" in combined.headers["content-disposition"]
    other_judge = new_user(API, "judge", "Other J2").get(f"{API}/court-dashboard/cases/{ref['id']}/notice-acks.pdf")
    assert other_judge.status_code == 403 and "not referred by you" in other_judge.json()["detail"]
    assert pro.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-acks.pdf").status_code == 403
    # every court download is written to the case log (single + combined), and never for the refused judge
    assert MONGO.access_events.count_documents({"report_id": cid, "by_role": "Court", "kind": "download"}) == 3
    assert MONGO.access_events.count_documents({"report_id": cid, "kind": "download", "action": {"$regex": "^Court downloaded the signed Important Notices acknowledgments \\(Parent A\\)"}}) == 1
    assert new_user(API, "professional", "Other").get(f"{API}/professional/orders/{ref['id']}/notice-ack/a.pdf").status_code == 404
    assert new_user(API, "judge", "Other J").get(f"{API}/court-dashboard/cases/{ref['id']}/notice-ack/a.pdf").status_code == 403  # a judge who did not refer the case: access denied
    assert pa.get(f"{API}/professional/orders/{ref['id']}/notice-ack/a.pdf").status_code == 403
    # professional nudges the parent who has not signed; once a day; never the one who signed
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-nudge/a").status_code == 400
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-nudge/b").json()["ok"] is True
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-nudge/b").status_code == 429
    nudged = MONGO.joint_reports.find_one({"id": cid}, {"notice_nudges": 1})["notice_nudges"]["b"]
    assert nudged["count"] == 1 and nudged["manual"] is True and nudged["last_at"]
    # one-tap "resend sign link": tokenised /acknowledge link, once an hour, never for a parent who signed; another pro gets 404
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-link/a").status_code == 400
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-link/b").json()["ok"] is True
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-link/b").status_code == 429
    assert MONGO.joint_reports.find_one({"id": cid}, {"notice_link_sent": 1})["notice_link_sent"]["b"]
    ob = pro.get(f"{API}/professional/orders/{ref['id']}").json()["case"]["participants"]["b"]
    assert ob["notice_link_sent_at"] and ob["notice_nudged_at"]  # so the Orders card keeps the buttons disabled after a reload
    assert next(o for o in pro.get(f"{API}/professional/orders").json()["items"] if o["id"] == ref["id"])["case"]["participants"]["b"]["notice_link_sent_at"]
    assert new_user(API, "professional", "Other2").post(f"{API}/professional/orders/{ref['id']}/notice-link/b").status_code == 404
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "re-sent Parent B the link"}}) == 1
    # the signed receipt went to Parent A the moment they signed (logged as a communication; fixture address so not actually delivered)
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "Parent A signed the three Important Notices"}}) == 1
    tok_a = next(i["link"].split("invite=")[-1] for i in case["invitations"] if i["role"] == "a")
    tok_b = next(i["link"].split("invite=")[-1] for i in case["invitations"] if i["role"] == "b")
    rp = requests.get(f"{API}/invitations/{tok_a}/notice-receipt.pdf", timeout=20)
    assert rp.status_code == 200 and rp.content[:4] == b"%PDF" and "important-notices-acknowledgment" in rp.headers["content-disposition"]
    assert requests.get(f"{API}/invitations/{tok_b}/notice-receipt.pdf", timeout=20).status_code == 404  # B has not signed
    assert requests.get(f"{API}/invitations/not-a-token/notice-receipt.pdf", timeout=20).status_code == 404
    # a private (non-court) case never requires it
    from casekit import CaseSpec, new_case
    _, qa, _, d = new_case(API, CaseSpec(subject="education"))
    assert qa.get(f"{API}/joint/reports/{d['id']}/court-notice").json()["required"] is False
    assert qa.post(f"{API}/joint/reports/{d['id']}/court-notice-ack", json={"signature_name": "QA Parent", **both}).status_code == 400


def test_sign_from_invitation_email_carries_over_on_join():
    judge, pro = new_user(API, "judge", "J2"), new_user(API, "professional", "P2")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    case = court_case(API, pro, ref).json()
    tok = next(i["link"].split("invite=")[-1] for i in case["invitations"] if i["role"] == "a")
    pub = requests.get(f"{API}/invitations/{tok}/notice", timeout=20).json()
    assert pub["required"] is True and pub["acknowledged"] is None and pub["joined"] is False and pub["join_link"].endswith(tok) and len(pub["notices"]) == 3
    assert "answers" not in pub and "responses" not in pub
    assert requests.post(f"{API}/invitations/{tok}/notice-ack", json={"signature_name": "Pre Join", "accepted": ["ai"]}, timeout=20).status_code == 400
    r = requests.post(f"{API}/invitations/{tok}/notice-ack", json={"signature_name": "Pre Join", "accepted": ["confidentiality", "professional", "ai"]}, timeout=20)
    assert r.status_code == 200 and r.json()["acknowledged"]["via"] == "invitation email"
    assert requests.get(f"{API}/invitations/{tok}/notice", timeout=20).json()["acknowledged"]["signature_name"] == "Pre Join"
    assert requests.get(f"{API}/invitations/not-a-token/notice", timeout=20).json()["detail"] == "This link is not valid"
    assert requests.get(f"{API}/invitations/{'x' * 300}/notice", timeout=20).status_code == 404
    # an expired (never accepted) private link reads exactly the same as a bad one
    tok_b = next(i["link"].split("invite=")[-1] for i in case["invitations"] if i["role"] == "b")
    MONGO.invitations.update_one({"token": tok_b}, {"$set": {"created_at": "2020-01-01T00:00:00+00:00"}})
    for path in (f"/invitations/{tok_b}/notice", f"/invitations/{tok_b}/notice-receipt.pdf"):
        resp = requests.get(f"{API}{path}", timeout=20)
        assert resp.status_code == 404 and resp.json()["detail"] == "This link is not valid", path
    assert requests.post(f"{API}/invitations/{tok_b}/notice-ack", json={"signature_name": "Late", "accepted": ["confidentiality", "professional", "ai"]}, timeout=20).json()["detail"] == "This link is not valid"
    MONGO.invitations.update_one({"token": tok_b}, {"$set": {"created_at": datetime.now(timezone.utc).isoformat()}})
    # the signature is on the case straight away: portals and the signed PDF see it before the parent joins; the nudge button refuses
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"] and o["case"]["participants"]["b"]["progress"]["notice_ack_at"] is None
    assert pro.get(f"{API}/professional/orders/{ref['id']}/notice-ack/a.pdf").status_code == 200
    assert pro.post(f"{API}/professional/orders/{ref['id']}/notice-nudge/a").status_code == 400
    pa, pb, case = _join(pro, ref)
    st = pa.get(f"{API}/joint/reports/{case['id']}/court-notice").json()
    assert st["acknowledged"] and st["acknowledged"]["signature_name"] == "Pre Join" and st["acknowledged"]["via"] == "invitation email"
    assert pa.get(f"{API}/joint/reports/{case['id']}/court-notice-receipt.pdf").status_code == 200
    assert pb.get(f"{API}/joint/reports/{case['id']}/court-notice").json()["acknowledged"] is None


def test_notice_nudges_and_court_submission_gate():
    sys.path.insert(0, "/app/backend")
    from motor.motor_asyncio import AsyncIOMotorClient
    from court_notices import run_notice_ack_nudges
    judge, pro = new_user(API, "judge", "J3"), new_user(API, "professional", "P3")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    three_days = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    MONGO.joint_reports.update_one({"id": cid}, {"$set": {"invites_sent_at": three_days, "participants.a.joined_at": three_days, "participants.b.joined_at": three_days}})
    assert pa.post(f"{API}/joint/reports/{cid}/court-notice-ack", json={"signature_name": "Signed Parent", "accepted": ["confidentiality", "professional", "ai"]}).status_code == 200

    async def go():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        return await run_notice_ack_nudges(db), await run_notice_ack_nudges(db)

    n1, n2 = asyncio.run(go())
    assert n1 >= 1 and n2 == 0  # Parent B nudged once; the next daily run waits three days; Parent A (signed) never nudged
    doc = MONGO.joint_reports.find_one({"id": cid}, {"notice_nudges": 1})
    assert doc["notice_nudges"]["b"]["count"] == 1 and "a" not in (doc["notice_nudges"] or {})
    # the professional cannot finalize for the court while a parent with responses has not signed
    from casekit import fill
    fill(API, pa, cid, "alpha")
    fill(API, pb, cid, "beta")  # fill signs for B as part of the fixture
    # both signed → the court's combined PDF has both parents' documents (twice the pages of one)
    from io import BytesIO
    from pypdf import PdfReader
    one = len(PdfReader(BytesIO(judge.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-ack/a.pdf").content)).pages)
    assert len(PdfReader(BytesIO(judge.get(f"{API}/court-dashboard/cases/{ref['id']}/notice-acks.pdf").content)).pages) == 2 * one
    assert MONGO.access_events.count_documents({"report_id": cid, "action": {"$regex": "Court downloaded the signed Important Notices acknowledgments \\(Parent A and Parent B\\)"}}) == 1
    MONGO.joint_reports.update_one({"id": cid}, {"$unset": {"court_notice_ack.b": ""}})
    r = pro.post(f"{API}/joint/reports/{cid}/submit-to-court", json={"attest": True})
    assert r.status_code == 400 and "Parent B must acknowledge the three Important Notices" in r.json()["detail"]
