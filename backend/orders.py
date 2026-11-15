"""Professional Court Orders portal + per-case parent ⇄ professional messaging.

Orders: every court referral sent to this professional, with what the court ordered, a pipeline stage and the case facts.
Messaging: two private threads per case (parent A ⇄ professional, parent B ⇄ professional). Parents never see each other's
thread; only the assigned professional answers. Parents get a neutral nudge email (never the content); professionals rely on
the in-app badge except for an advisory safety flag, which emails the professional immediately (content-free)."""
import uuid
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import PRO_ROLES, app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email
from joint_helpers import get_joint_report_doc, report_role

def _report_labels() -> dict:
    from court_workflow import REPORT_TYPES
    return {k: v[0] for k, v in REPORT_TYPES.items()} | {"communication": "Communication Joint Report"}


def file_public(p: dict | None) -> dict | None:
    from court_workflow import file_public as _fp
    return _fp(p)


STAGES = ("new", "in_progress", "finished", "declined")
STEPS = {"links_not_sent": "Send both parents their private links", "awaiting_parents": "Waiting for the parents to complete their assessments",
         "parents_complete": "Both parents complete — open the Joint Report", "report_in_review": "Joint Report in your review — write the Professional Statement and submit to the court"}
DEFAULT_REPLY_TEMPLATES = {
    "welcome": "Hello {parent}, I'm {professional}, the professional assigned to your family's case. Everything we need to discuss happens here inside SA CoParents Align — not by email. Your first step is the private safety check-in, then your assessment. A short video explains the whole process: {video} Take your time, and ask me anything here.",
    "reminder": "Hello {parent}, a gentle reminder that your assessment is still waiting. It takes about 20–30 minutes and you can pause and come back. Once both parents have finished, I can prepare the Joint Report.",
    "next_steps": "Hello {parent}, thank you — your part is complete. Next, I review the Joint Report and prepare my Professional Statement for the court. I'll message you here if I need anything else, and you'll see here when the report goes to the court.",
}
TEMPLATE_LABELS = {"welcome": "Welcome", "reminder": "Reminder", "next_steps": "Next steps"}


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
    if st in ("submitted", "closed"):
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
    if ref.get("invites_emailed") or case.get("invites_sent_at") or all(((case.get("participants") or {}).get(r) or {}).get("user_id") for r in ("a", "b")):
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


async def _seen_for_pro(case_ids: list[str]) -> dict[str, dict[str, dict]]:
    """Per case/thread: when the parent last opened the professional's messages, and how many are still unopened."""
    out: dict[str, dict[str, dict]] = {}
    if not case_ids:
        return out
    pipeline = [{"$match": {"case_id": {"$in": case_ids}, "from": "professional"}},
                {"$group": {"_id": {"c": "$case_id", "t": "$thread"}, "last_seen": {"$max": "$read_at"}, "unseen": {"$sum": {"$cond": [{"$eq": ["$read_at", None]}, 1, 0]}}, "sent": {"$sum": 1}}}]
    async for row in db.parent_messages.aggregate(pipeline):
        out.setdefault(row["_id"]["c"], {})[row["_id"]["t"]] = {"last_seen_at": row["last_seen"], "unseen": row["unseen"], "sent": row["sent"]}
    return out


FOUNDATION_FIELD_COUNT = 13  # foundation.TEXT_FIELDS (7) + LIST_FIELDS (6)


def _foundation_pct(stmt: dict | None) -> int:
    if not stmt:
        return 0
    from foundation import LIST_FIELDS, TEXT_FIELDS
    f = stmt.get("fields") or {}
    filled = sum(1 for k in TEXT_FIELDS if (f.get(k) or "").strip()) + sum(1 for k in LIST_FIELDS if [x for x in (f.get(k) or []) if str(x).strip()])
    return min(100, round(filled * 100 / FOUNDATION_FIELD_COUNT))


def _progress(case: dict, role: str, stmt: dict | None) -> dict:
    """Percent of work done per parent — counts only, never content. Assessment % comes from the parent's saved draft counts until submission."""
    responses, prog = case.get("responses") or {}, (case.get("progress") or {}).get(role) or {}
    if responses.get(role):
        assessment = 100
    elif prog.get("total"):
        assessment = min(99, round(int(prog.get("answered", 0)) * 100 / int(prog["total"])))
    else:
        assessment = 0
    shared = bool((responses.get(role) or {}).get("foundation")) or bool((case.get("foundation_imports") or {}).get(role))
    return {"assessment": assessment, "assessment_label": "Co-Parenting Agreement" if case.get("kind") == "agreement" else (case.get("subject_label") or "Assessment"),
            "foundation": 100 if shared else _foundation_pct(stmt), "foundation_shared": shared, "updated_at": prog.get("updated_at"),
            "notice_ack_at": (((case.get("court_notice_ack") or {}).get(role) or {}).get("at")) if case.get("court_referral_id") else None}


async def _statements_for(cases: list[dict]) -> dict[str, dict]:
    uids = [((c.get("participants") or {}).get(r) or {}).get("user_id") for c in cases for r in ("a", "b")]
    uids = [u for u in uids if u]
    return {s["user_id"]: s async for s in db.foundation_statements.find({"user_id": {"$in": uids}}, {"_id": 0, "user_id": 1, "fields": 1})} if uids else {}


async def parents_progress_for_cases(cases: list[dict]) -> dict[str, dict]:
    """{case_id: {a: progress, b: progress}} — percentages only (for the judge's status card and the Orders portal)."""
    stmts = await _statements_for(cases)
    return {c["id"]: {r: _progress(c, r, stmts.get(((c.get("participants") or {}).get(r) or {}).get("user_id"))) for r in ("a", "b")} for c in cases}


def _case_view(case: dict | None, stmts: dict | None = None) -> dict | None:
    if not case:
        return None
    parts, responses, stmts = case.get("participants") or {}, case.get("responses") or {}, stmts or {}
    return {"id": case["id"], "case_code": case.get("case_code"), "status": case.get("status"), "child_name": case.get("child_name", ""), "kind": case.get("kind"),
            "participants": {r: {"name": (parts.get(r) or {}).get("name", ""), "joined": bool((parts.get(r) or {}).get("user_id")), "completed": bool(responses.get(r)),
                                 "progress": _progress(case, r, stmts.get((parts.get(r) or {}).get("user_id"))),
                                 "notice_link_sent_at": (case.get("notice_link_sent") or {}).get(r), "notice_nudged_at": ((case.get("notice_nudges") or {}).get(r) or {}).get("last_at")} for r in ("a", "b")},
            "report_generated_at": case.get("report_generated_at"), "invites_sent_at": case.get("invites_sent_at"),
            "submitted_to_court_at": ((case.get("court_submissions") or [{}])[-1].get("at") if case.get("court_submissions") else None),
            "professional_statement": ((case.get("professional_statement") or {}).get("status") or "none")}


def hearing_alert(ref: dict) -> dict | None:
    """'Hearing in N days — report not yet filed' when the hearing is within 7 days (or passed) and nothing has been filed."""
    hd = ref.get("hearing_date")
    if not hd or ref.get("filed_report") or ref.get("status") in ("declined", "submitted", "closed"):
        return None
    try:
        days = (datetime.fromisoformat(hd[:10]).date() - datetime.now(timezone.utc).date()).days
    except ValueError:
        return None
    if days > 7:
        return None
    text = "Hearing today — report not yet filed" if days == 0 else f"Hearing in {days} day{'s' if days != 1 else ''} — report not yet filed" if days > 0 else f"Hearing was {-days} day{'s' if days != -1 else ''} ago — report not filed"
    return {"days": days, "text": text}


def order_view(ref: dict, case: dict | None, unread: dict[str, int], seen: dict[str, dict] | None = None, stmts: dict | None = None) -> dict:
    stage, step = order_stage(ref, case)
    seen = seen or {}
    return {
        "id": ref["id"], "status": ref.get("status"), "stage": stage, "step": step, "step_label": STEPS.get(step) if step else None,
        "cause_number": ref.get("cause_number"), "court_name": ref.get("court_name"), "judge_name": ref.get("judge_name"), "case_code": ref.get("case_code"),
        "child_initials": ref.get("child_initials"), "parent_a_name": ref.get("parent_a_name"), "parent_b_name": ref.get("parent_b_name"),
        "created_at": ref.get("created_at"), "responded_at": ref.get("responded_at"), "submitted_at": ref.get("submitted_at"), "hearing_date": ref.get("hearing_date"), "hearing_alert": hearing_alert(ref),
        "decline_reason": ref.get("decline_reason"), "invites_emailed": bool(ref.get("invites_emailed")), "invites_emailed_at": ref.get("invites_emailed_at"), "invites_emailed_by": ref.get("invites_emailed_by"),
        "closed": ref.get("status") == "closed", "closing_note": ref.get("closing_note"), "closed_at": ref.get("closed_at"),
        "court_ordered": {"reports": [{"key": k, "label": _report_labels()[k]} for k in (ref.get("requested_reports") or []) if k in _report_labels()], "note": ref.get("note") or "", "hearing_date": ref.get("hearing_date"),
                          "instructions_updated_at": ref.get("instructions_updated_at")},
        "court_order_pdf": file_public(ref.get("court_order_pdf")), "filed_report": file_public(ref.get("filed_report")), "report_draft": file_public(ref.get("report_draft")),
        "protective_order": bool(ref.get("protective_order")),
        "case_id": ref.get("case_id"), "case": _case_view(case, stmts), "unread": {"a": unread.get("a", 0), "b": unread.get("b", 0)},
        "parent_seen": {t: seen.get(t) or {"last_seen_at": None, "unseen": 0, "sent": 0} for t in ("a", "b")},
    }


class MessageIn(BaseModel):
    text: str


class FinishIn(BaseModel):
    note: str


class ProgressIn(BaseModel):
    answered: int
    total: int


class TemplatesIn(BaseModel):
    welcome: str = ""
    reminder: str = ""
    next_steps: str = ""


def _closed_email_html(ref: dict, pro_name: str, note: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"<p>Your Honor,</p><p><strong>{escape(pro_name)}</strong> has closed the order for <strong>Cause No. {escape(ref.get('cause_number') or '')}</strong>"
            f"{' · Case ID <span style=&quot;font-family:monospace&quot;>' + escape(ref['case_code']) + '</span>' if ref.get('case_code') else ''} without a court submission.</p>"
            f'<p style="font-size:13px;font-weight:bold;margin-bottom:4px">Closing note from the professional</p><blockquote style="border-left:3px solid #5B2A86;margin:0;padding:8px 12px;color:#333">{escape(note)}</blockquote>'
            f'<p><a href="{app_url()}/court-dashboard" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Open the Judicial Portal</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. Procedural notice only; parent answers are never emailed.</p></td></tr></table>')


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


def _reminder_html(link: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            "<p>A gentle reminder: a message from your professional has been waiting for you in SA CoParents Align for a few days.</p>"
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Sign in to read it</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. This is the only reminder for that message; its content is never emailed.</p></td></tr></table>')


async def run_unopened_message_reminders(db, send_email, app_url, logger, days: int = 3) -> int:
    """Daily: one neutral reminder per parent thread for professional notes still unopened after `days`. Each note is reminded at most once."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    pipeline = [{"$match": {"from": "professional", "read_at": None, "reminder_sent_at": {"$exists": False}, "at": {"$lte": cutoff}}},
                {"$group": {"_id": {"c": "$case_id", "t": "$thread"}, "ids": {"$push": "$id"}}}]
    sent = 0
    async for g in db.parent_messages.aggregate(pipeline):
        cid, thread = g["_id"]["c"], g["_id"]["t"]
        await db.parent_messages.update_many({"id": {"$in": g["ids"]}}, {"$set": {"reminder_sent_at": _now()}})
        doc = await db.joint_reports.find_one({"id": cid}, {"_id": 0, "id": 1, "participants": 1, "archived": 1, "closed_at": 1})
        if not doc or doc.get("archived") or doc.get("closed_at"):
            continue
        uid = ((doc.get("participants") or {}).get(thread) or {}).get("user_id")
        parent = await db.users.find_one({"_id": uid}, {"email": 1}) if uid else None
        if not parent or not parent.get("email"):
            continue
        try:
            await send_email(to=parent["email"], case_id=cid, kind="parent_message_reminder", to_role=f"Parent {thread.upper()}",
                             subject="A message is still waiting for you in SA CoParents Align", html=_reminder_html(f"{app_url()}/joint/{cid}#messages"))
            sent += 1
        except Exception as exc:
            logger.warning("parent message reminder failed for case %s: %s", cid, exc)
    return sent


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
        cases = {c["id"]: c async for c in db.joint_reports.find({"id": {"$in": case_ids}}, {"_id": 0, "id": 1, "case_code": 1, "status": 1, "kind": 1, "subject_label": 1, "child_name": 1, "participants": 1, "responses": 1, "progress": 1, "foundation_imports": 1, "report_generated_at": 1, "invites_sent_at": 1, "court_submissions": 1, "professional_statement": 1, "court_referral_id": 1, "court_notice_ack": 1, "notice_link_sent": 1, "notice_nudges": 1})} if case_ids else {}
        unread, seen, stmts = await _unread_for_pro(case_ids), await _seen_for_pro(case_ids), await _statements_for(list(cases.values()))
        items = [order_view(x, cases.get(x.get("case_id")), unread.get(x.get("case_id"), {}), seen.get(x.get("case_id"), {}), stmts) for x in refs]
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
        ids = [ref["case_id"]] if ref.get("case_id") else []
        unread, seen = (await _unread_for_pro(ids)).get(ref.get("case_id"), {}), (await _seen_for_pro(ids)).get(ref.get("case_id"), {})
        return order_view(ref, case, unread, seen, await _statements_for([case]) if case else {})

    @r.put("/joint/reports/{rid}/progress")
    async def save_progress(rid: str, body: ProgressIn, user=Depends(get_current_user)):
        """Parent's draft progress as COUNTS only (answered/total) so the professional can see percent done — never draft content."""
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=404, detail="Not a participant on this case")
        total, answered = max(0, min(500, body.total)), max(0, min(500, body.answered))
        await db.joint_reports.update_one({"id": rid}, {"$set": {f"progress.{role}": {"answered": min(answered, total), "total": total, "updated_at": _now()}}})
        return {"ok": True, "percent": (min(answered, total) * 100 // total) if total else 0}

    @r.post("/professional/orders/{ref_id}/finish")
    async def finish_order(ref_id: str, body: FinishIn, user=Depends(get_current_user)):
        """Close an accepted order without a court submission. The closing note goes to the judge; the case is archived."""
        _require_pro(user)
        note = body.note.strip()[:500]
        if len(note) < 5:
            raise HTTPException(status_code=400, detail="Please give the court a brief closing note")
        ref = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0})
        if not ref:
            raise HTTPException(status_code=404, detail="Order not found")
        if ref.get("status") != "accepted":
            raise HTTPException(status_code=400, detail={"pending": "Accept or decline the order first", "submitted": "This order was already submitted to the court", "closed": "This order is already finished", "declined": "This order was declined"}.get(ref.get("status"), "This order cannot be finished"))
        now = _now()
        await db.court_referrals.update_one({"id": ref_id, "status": "accepted"}, {"$set": {"status": "closed", "closing_note": note, "closed_at": now, "closed_by": user["_id"]}})
        if ref.get("case_id"):
            await db.joint_reports.update_one({"id": ref["case_id"], "closed_at": None}, {"$set": {"closed_at": now, "closed_by": user["_id"], "closed_note": note, "archived": True, "archived_at": now}})
            await db.access_events.insert_one({"report_id": ref["case_id"], "kind": "lifecycle", "action": "Order finished by the professional (no court submission)", "note": note, "at": now,
                                               "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Professional"})
        if ref.get("judge_email"):
            try:
                await send_email(to=ref["judge_email"], case_id=ref["id"], kind="court_order_closed", to_role="Court", subject=f"Order closed by the professional - Cause No. {ref.get('cause_number') or ''}",
                                 html=_closed_email_html(ref, user.get("name", ""), note))
            except Exception as exc:
                logger.warning("order closed email failed for %s: %s", ref_id, exc)
        ref = await db.court_referrals.find_one({"id": ref_id}, {"_id": 0})
        case = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref.get("case_id") else None
        return order_view(ref, case, {}, {}, await _statements_for([case]) if case else {})

    @r.get("/me/reply-templates")
    async def get_templates(user=Depends(get_current_user)):
        _require_pro(user)
        saved = user.get("reply_templates") or {}
        return {"templates": [{"key": k, "label": TEMPLATE_LABELS[k], "text": saved.get(k) or DEFAULT_REPLY_TEMPLATES[k], "custom": bool(saved.get(k))} for k in DEFAULT_REPLY_TEMPLATES]}

    @r.put("/me/reply-templates")
    async def put_templates(body: TemplatesIn, user=Depends(get_current_user)):
        """Save the professional's three one-tap replies. Blank resets that reply to the default."""
        _require_pro(user)
        saved = {k: getattr(body, k).strip()[:1000] for k in DEFAULT_REPLY_TEMPLATES if getattr(body, k).strip()}
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"reply_templates": saved}})
        return {"templates": [{"key": k, "label": TEMPLATE_LABELS[k], "text": saved.get(k) or DEFAULT_REPLY_TEMPLATES[k], "custom": k in saved} for k in DEFAULT_REPLY_TEMPLATES]}

    @r.get("/joint/reports/{rid}/threads/unread")
    async def thread_unread(rid: str, user=Depends(get_current_user)):
        """Badge count for this case without marking anything read."""
        doc = await get_joint_report_doc(rid, user)
        if _is_assigned_pro(doc, user):
            return {"unread": await db.parent_messages.count_documents({"case_id": rid, "from": "parent", "read_at": None}), "side": "professional"}
        role = report_role(doc, user["_id"])
        if not role:
            return {"unread": 0, "side": "none"}
        return {"unread": await db.parent_messages.count_documents({"case_id": rid, "thread": role, "from": "professional", "read_at": None}), "side": "parent", "thread": role}

    @r.get("/joint/reports/{rid}/threads")
    async def threads(rid: str, user=Depends(get_current_user)):
        """Professional: both threads. Parent: own thread only. Viewing marks the other side's messages as read."""
        doc = await get_joint_report_doc(rid, user)
        if _is_assigned_pro(doc, user):
            out = {}
            for t in ("a", "b"):
                await _mark_read(rid, t, "parent")
                msgs = await _thread_messages(rid, t)
                seen = [m["read_at"] for m in msgs if m["from"] == "professional" and m.get("read_at")]
                out[t] = {"parent_name": ((doc.get("participants") or {}).get(t) or {}).get("name", ""), "joined": bool(((doc.get("participants") or {}).get(t) or {}).get("user_id")),
                          "last_seen_at": max(seen) if seen else None, "unseen": sum(1 for m in msgs if m["from"] == "professional" and not m.get("read_at")),
                          "messages": [_msg_public(m, for_parent=False) for m in msgs]}
            return {"side": "professional", "threads": out}
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=404, detail="No message thread on this case for your account")
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=90)).isoformat()
        msgs = await _thread_messages(rid, role)
        new_ids = {m["id"] for m in msgs if m["from"] == "professional" and (not m.get("read_at") or m["read_at"] >= cutoff)}  # survives a remount / quick refresh
        await _mark_read(rid, role, "professional")
        pro = await db.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"name": 1}) or {}
        msgs = await _thread_messages(rid, role)
        return {"side": "parent", "thread": role, "professional_name": pro.get("name", "your professional"), "new_count": len(new_ids),
                "messages": [{**_msg_public(m, for_parent=True), "new": m["id"] in new_ids} for m in msgs]}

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
        """Badge count + per-case breakdown: parent → unread professional messages on my cases; professional → unread parent messages on my cases."""
        by_case: dict[str, int] = {}
        if user.get("role") in PRO_ROLES:
            ids = [c["id"] async for c in db.joint_reports.find({"$or": [{"professional_id": user["_id"]}, {"created_by": user["_id"]}]}, {"_id": 0, "id": 1})]
            if ids:
                async for row in db.parent_messages.aggregate([{"$match": {"case_id": {"$in": ids}, "from": "parent", "read_at": None}}, {"$group": {"_id": "$case_id", "n": {"$sum": 1}}}]):
                    by_case[row["_id"]] = row["n"]
            return {"unread": sum(by_case.values()), "by_case": by_case}
        q = {"$or": [{"participants.a.user_id": user["_id"]}, {"participants.b.user_id": user["_id"]}]}
        async for c in db.joint_reports.find(q, {"_id": 0, "id": 1, "participants": 1}):
            role = report_role(c, user["_id"])
            n = await db.parent_messages.count_documents({"case_id": c["id"], "thread": role, "from": "professional", "read_at": None})
            if n:
                by_case[c["id"]] = n
        return {"unread": sum(by_case.values()), "by_case": by_case}

    return r
