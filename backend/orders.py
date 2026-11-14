"""Professional Court Orders portal + per-case parent ⇄ professional messaging.

Orders: every court referral sent to this professional, with what the court ordered, a pipeline stage and the case facts.
Messaging: two private threads per case (parent A ⇄ professional, parent B ⇄ professional). Parents never see each other's
thread; only the assigned professional answers. Parents get a neutral nudge email (never the content); professionals rely on
the in-app badge except for an advisory safety flag, which emails the professional immediately (content-free)."""
import uuid
from datetime import datetime, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import PRO_ROLES, app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email
from joint_helpers import get_joint_report_doc, report_role

REPORT_LABELS = {"family_violence": "Family Violence / Safety Assessment", "co_parenting": "Co-Parenting Joint Report", "education": "Educational Joint Report",
                 "communication": "Communication Joint Report", "agreement": "Co-Parenting Agreement", "foundation": "Foundation Statements"}
STAGES = ("new", "in_progress", "finished", "declined")
STEPS = {"links_not_sent": "Send both parents their private links", "awaiting_parents": "Waiting for the parents to complete their assessments",
         "parents_complete": "Both parents complete — open the Joint Report", "report_in_review": "Joint Report in your review — write the Professional Statement and submit to the court"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_pro(user: dict) -> None:
    if user.get("role") not in PRO_ROLES:
        raise HTTPException(status_code=403, detail="Professional accounts only")
    if not user.get("approved"):
        raise HTTPException(status_code=403, detail="Your professional account is awaiting approval")


def order_stage(ref: dict, case: dict | None) -> tuple[str, str | None]:
    """(stage, step) — stage is the portal bucket, step the next action inside 'in_progress'."""
    st = ref.get("status")
    if st == "declined":
        return "declined", None
    if st == "submitted":
        return "finished", None
    if st == "pending":
        return "new", None
    if not case:
        return "in_progress", "links_not_sent"
    responses = case.get("responses") or {}
    if case.get("report_generated_at"):
        return "in_progress", "report_in_review"
    if responses.get("a") and responses.get("b"):
        return "in_progress", "parents_complete"
    if ref.get("invites_emailed") or case.get("invites_sent_at"):
        return "in_progress", "awaiting_parents"
    return "in_progress", "links_not_sent"


async def _unread_for_pro(case_ids: list[str]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    if not case_ids:
        return out
    pipeline = [{"$match": {"case_id": {"$in": case_ids}, "from": "parent", "read_at": None}}, {"$group": {"_id": {"c": "$case_id", "t": "$thread"}, "n": {"$sum": 1}}}]
    async for row in db.parent_messages.aggregate(pipeline):
        out.setdefault(row["_id"]["c"], {})[row["_id"]["t"]] = row["n"]
    return out


def _case_view(case: dict | None) -> dict | None:
    if not case:
        return None
    parts, responses = case.get("participants") or {}, case.get("responses") or {}
    return {"id": case["id"], "case_code": case.get("case_code"), "status": case.get("status"), "child_name": case.get("child_name", ""),
            "participants": {r: {"name": (parts.get(r) or {}).get("name", ""), "joined": bool((parts.get(r) or {}).get("user_id")), "completed": bool(responses.get(r))} for r in ("a", "b")},
            "report_generated_at": case.get("report_generated_at"), "invites_sent_at": case.get("invites_sent_at"),
            "submitted_to_court_at": ((case.get("court_submissions") or [{}])[-1].get("at") if case.get("court_submissions") else None),
            "professional_statement": ((case.get("professional_statement") or {}).get("status") or "none")}


def order_view(ref: dict, case: dict | None, unread: dict[str, int]) -> dict:
    stage, step = order_stage(ref, case)
    return {
        "id": ref["id"], "status": ref.get("status"), "stage": stage, "step": step, "step_label": STEPS.get(step) if step else None,
        "cause_number": ref.get("cause_number"), "court_name": ref.get("court_name"), "judge_name": ref.get("judge_name"), "case_code": ref.get("case_code"),
        "child_initials": ref.get("child_initials"), "parent_a_name": ref.get("parent_a_name"), "parent_b_name": ref.get("parent_b_name"),
        "created_at": ref.get("created_at"), "responded_at": ref.get("responded_at"), "submitted_at": ref.get("submitted_at"), "hearing_date": ref.get("hearing_date"),
        "decline_reason": ref.get("decline_reason"), "invites_emailed": bool(ref.get("invites_emailed")), "invites_emailed_at": ref.get("invites_emailed_at"), "invites_emailed_by": ref.get("invites_emailed_by"),
        "court_ordered": {"reports": [{"key": k, "label": REPORT_LABELS.get(k, k)} for k in (ref.get("requested_reports") or [])], "note": ref.get("note") or "", "hearing_date": ref.get("hearing_date")},
        "case_id": ref.get("case_id"), "case": _case_view(case), "unread": {"a": unread.get("a", 0), "b": unread.get("b", 0)},
    }


class MessageIn(BaseModel):
    text: str


def _msg_public(m: dict, for_parent: bool) -> dict:
    out = {k: m.get(k) for k in ("id", "thread", "from", "from_name", "text", "at", "read_at")}
    if not for_parent:
        out["triage"] = m.get("triage")
        out["flag_alert_sent_at"] = m.get("flag_alert_sent_at")
    return out


async def _thread_messages(case_id: str, thread: str) -> list[dict]:
    return await db.parent_messages.find({"case_id": case_id, "thread": thread}, {"_id": 0}).sort("at", 1).to_list(1000)


async def _mark_read(case_id: str, thread: str, sender: str) -> None:
    await db.parent_messages.update_many({"case_id": case_id, "thread": thread, "from": sender, "read_at": None}, {"$set": {"read_at": _now()}})


def _is_assigned_pro(doc: dict, user: dict) -> bool:
    return user.get("role") in PRO_ROLES and (doc.get("professional_id") == user["_id"] or doc.get("created_by") == user["_id"])


async def _parent_user(doc: dict, thread: str) -> dict | None:
    uid = ((doc.get("participants") or {}).get(thread) or {}).get("user_id")
    return await db.users.find_one({"_id": uid}, {"email": 1, "name": 1}) if uid else None


def _nudge_html(link: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            "<p>You have a new message from your professional in SA CoParents Align.</p>"
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Sign in to read it</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. Messages stay inside Align; this email never contains their content.</p></td></tr></table>')


def _flag_html(case_code: str, link: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            '<div style="background:#b91c1c;color:#fff;padding:10px 14px;font-weight:bold;border-radius:6px;margin-bottom:12px">Safety wording flagged in a parent message</div>'
            f"<p>A parent's message on Case ID <span style=\"font-family:monospace\">{escape(case_code or '')}</span> was flagged automatically for safety wording (advisory triage — no action has been taken). Please sign in and review it.</p>"
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Open the case</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. The message text is never emailed.</p></td></tr></table>')


async def _notify_parent(doc: dict, thread: str, had_unread: bool) -> None:
    """Neutral nudge to the parent, only when nothing was already waiting for them."""
    if had_unread:
        return
    parent = await _parent_user(doc, thread)
    if not parent or not parent.get("email"):
        return
    try:
        await send_email(to=parent["email"], case_id=doc["id"], kind="parent_message_nudge", to_role=f"Parent {thread.upper()}",
                         subject="You have a new message in SA CoParents Align", html=_nudge_html(f"{app_url()}/joint/{doc['id']}#messages"))
    except Exception as exc:
        logger.warning("parent nudge failed for case %s: %s", doc["id"], exc)


async def _notify_pro_flag(doc: dict, msg: dict) -> str | None:
    pro = await db.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"email": 1}) or {}
    if not pro.get("email"):
        return None
    try:
        await send_email(to=pro["email"], case_id=doc["id"], kind="parent_message_flagged", to_role="Professional",
                         subject=f"Safety wording flagged - Case ID {doc.get('case_code', '')}", html=_flag_html(doc.get("case_code", ""), f"{app_url()}/orders?case={doc['id']}"))
    except Exception as exc:
        logger.warning("parent flag alert failed for case %s: %s", doc["id"], exc)
        return None
    return _now()


async def post_message(doc: dict, user: dict, thread: str, text: str) -> dict:
    text = (text or "").strip()[:4000]
    if not text:
        raise HTTPException(status_code=400, detail="Message is empty")
    sender = "professional" if _is_assigned_pro(doc, user) else "parent"
    msg = {"id": str(uuid.uuid4()), "case_id": doc["id"], "thread": thread, "from": sender, "from_user": user["_id"], "from_name": user.get("name", ""), "text": text, "at": _now(), "read_at": None}
    if sender == "parent":
        from jev import message_triage
        msg["triage"] = await message_triage(text)
    had_unread = bool(await db.parent_messages.find_one({"case_id": doc["id"], "thread": thread, "from": "professional", "read_at": None}, {"_id": 1}))
    await db.parent_messages.insert_one(dict(msg))
    who = f"Parent {thread.upper()}" if sender == "parent" else "the professional"
    await db.access_events.insert_one({"report_id": doc["id"], "kind": "message", "action": f"Parent communication: message from {who} ({user.get('name', '')})", "at": msg["at"],
                                       "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Parent" if sender == "parent" else "Professional"})
    if sender == "professional":
        await _notify_parent(doc, thread, had_unread)
    elif (msg.get("triage") or {}).get("category") == "urgent_safety":
        sent_at = await _notify_pro_flag(doc, msg)
        if sent_at:
            msg["flag_alert_sent_at"] = sent_at
            await db.parent_messages.update_one({"id": msg["id"]}, {"$set": {"flag_alert_sent_at": sent_at}})
    return _msg_public(msg, for_parent=sender == "parent")


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    @r.get("/professional/orders")
    async def list_orders(user=Depends(get_current_user)):
        """Every court order for this professional with stage, what was ordered, case facts and unread parent messages."""
        _require_pro(user)
        refs = await db.court_referrals.find({"professional_id": user["_id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)
        case_ids = [x["case_id"] for x in refs if x.get("case_id")]
        cases = {c["id"]: c async for c in db.joint_reports.find({"id": {"$in": case_ids}}, {"_id": 0, "id": 1, "case_code": 1, "status": 1, "child_name": 1, "participants": 1, "responses": 1, "report_generated_at": 1, "invites_sent_at": 1, "court_submissions": 1, "professional_statement": 1})} if case_ids else {}
        unread = await _unread_for_pro(case_ids)
        items = [order_view(x, cases.get(x.get("case_id")), unread.get(x.get("case_id"), {})) for x in refs]
        counts = {s: sum(1 for i in items if i["stage"] == s) for s in STAGES}
        counts["unread_messages"] = sum(i["unread"]["a"] + i["unread"]["b"] for i in items)
        return {"items": items, "counts": counts}

    @r.get("/professional/orders/{ref_id}")
    async def get_order(ref_id: str, user=Depends(get_current_user)):
        _require_pro(user)
        ref = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0})
        if not ref:
            raise HTTPException(status_code=404, detail="Order not found")
        case = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref.get("case_id") else None
        unread = (await _unread_for_pro([ref["case_id"]])).get(ref["case_id"], {}) if ref.get("case_id") else {}
        return order_view(ref, case, unread)

    @r.get("/joint/reports/{rid}/threads")
    async def threads(rid: str, user=Depends(get_current_user)):
        """Professional: both threads. Parent: own thread only. Viewing marks the other side's messages as read."""
        doc = await get_joint_report_doc(rid, user)
        if _is_assigned_pro(doc, user):
            out = {}
            for t in ("a", "b"):
                await _mark_read(rid, t, "parent")
                out[t] = {"parent_name": ((doc.get("participants") or {}).get(t) or {}).get("name", ""), "joined": bool(((doc.get("participants") or {}).get(t) or {}).get("user_id")),
                          "messages": [_msg_public(m, for_parent=False) for m in await _thread_messages(rid, t)]}
            return {"side": "professional", "threads": out}
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=404, detail="No message thread on this case for your account")
        await _mark_read(rid, role, "professional")
        pro = await db.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"name": 1}) or {}
        return {"side": "parent", "thread": role, "professional_name": pro.get("name", "your professional"), "messages": [_msg_public(m, for_parent=True) for m in await _thread_messages(rid, role)]}

    @r.post("/joint/reports/{rid}/threads/{thread}/messages")
    async def post(rid: str, thread: str, body: MessageIn, user=Depends(get_current_user)):
        if thread not in ("a", "b"):
            raise HTTPException(status_code=404, detail="Thread not found")
        doc = await get_joint_report_doc(rid, user)
        if _is_assigned_pro(doc, user):
            return await post_message(doc, user, thread, body.text)
        role = report_role(doc, user["_id"])
        if role != thread:
            raise HTTPException(status_code=404, detail="Thread not found")
        if doc.get("status") == "cancelled":
            raise HTTPException(status_code=400, detail="This case is closed")
        return await post_message(doc, user, thread, body.text)

    @r.get("/me/unread-messages")
    async def unread(user=Depends(get_current_user)):
        """Badge count: parent → unread professional messages on my cases; professional → unread parent messages on my cases."""
        if user.get("role") in PRO_ROLES:
            ids = [c["id"] async for c in db.joint_reports.find({"$or": [{"professional_id": user["_id"]}, {"created_by": user["_id"]}]}, {"_id": 0, "id": 1})]
            n = await db.parent_messages.count_documents({"case_id": {"$in": ids}, "from": "parent", "read_at": None}) if ids else 0
            return {"unread": n}
        q = {"$or": [{"participants.a.user_id": user["_id"]}, {"participants.b.user_id": user["_id"]}]}
        total = 0
        async for c in db.joint_reports.find(q, {"_id": 0, "id": 1, "participants": 1}):
            role = report_role(c, user["_id"])
            total += await db.parent_messages.count_documents({"case_id": c["id"], "thread": role, "from": "professional", "read_at": None})
        return {"unread": total}

    return r
