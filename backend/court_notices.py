"""Court-referred parent notice (owner wording, single IMPORTANT NOTICE): confidentiality, protection of information, no attorney-client or
therapeutic relationship, limits of confidentiality, and the parent's acknowledgment. Sent in every court-referred invitation email, shown on
/court-ordered, acknowledged (checkbox + typed name) on the parent's case page, and downloadable as a signed PDF receipt.
Owner note: review for consistency with Texas law, the applicable court order and the platform's information-sharing controls before publication."""
import re
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from core import db, logger
from joint_helpers import get_joint_report_doc, report_role


class AckIn(BaseModel):
    signature_name: str = ""
    accepted: list[str] = []


COURT_NOTICE_VERSION = "2026-11-14.3"

IMPORTANT_NOTICE = {
    "id": "important",
    "brand": "SA CoParents Align",
    "kicker": "IMPORTANT NOTICE",
    "title": "Confidentiality, Protection of Information, and Professional Relationships",
    "tagline": "Your privacy matters. Your voice matters. Your child matters.",
    "intro": "SA CoParents App and SA CoParents Align are designed to help parents share their concerns, explain their goals, and identify their children's needs.",
    "sections": [
        {"heading": "1. Protection of Your Private Information", "lines": [
            "Information you create in your personal SA CoParents App account is private.",
            "Your assessments, answers, and personal documents are not automatically shared with SA CoParents Align or its professionals.",
            "SA CoParents professionals will not be given access to this information unless specifically authorized or required by a court order or applicable law."]},
        {"heading": "2. Court-Ordered Assessments", "lines": [
            "Information you provide through the SA CoParents Align court-ordered process is handled separately from your private parent-app information.",
            "Your court-appointed professional may review and use this information as permitted by the court order.",
            "Your individual assessment information will not be shared with the other parent, the parties involved in your case, or third parties without written authorization, a valid court order, subpoena, or another legal requirement.",
            "A professional report may be prepared and provided to the court as authorized or required by the court order."]},
        {"heading": "3. No Attorney-Client or Therapeutic Relationship", "lines": [
            "Using SA CoParents Align does not create an attorney-client relationship or a therapeutic relationship.",
            "SA CoParents Align does not provide legal representation, legal advice, therapy, counseling, or mental health treatment.",
            "Completing assessments, providing information, or communicating with a court-appointed professional through the platform does not, by itself, establish an attorney-client relationship or therapist-client relationship.",
            "Court-appointed professionals serve in the roles assigned to them by the court.",
            "If you need legal advice, please contact your own attorney.",
            "This notice does not change any professional relationship that has been separately established."]},
        {"heading": "4. Limits of Confidentiality", "lines": [
            "SA CoParents takes steps to protect the information you provide.",
            "However, confidentiality is subject to applicable law, court orders, lawful subpoenas, and mandatory reporting requirements.",
            "Using SA CoParents Align does not automatically create attorney-client privilege, therapist-client privilege, or another legally protected relationship."]},
        {"heading": "5. Your Acknowledgment", "lines": ["By continuing, you acknowledge that:"],
         "bullets": ["You understand the difference between the private SA CoParents App and the court-ordered SA CoParents Align process.",
                     "You understand that using SA CoParents Align does not create an attorney-client or therapeutic relationship.",
                     "You understand that information may be disclosed when authorized or required by law or court order.",
                     "You have had an opportunity to read this notice before continuing."]},
    ],
    "closing": ["SA CoParents Align", "Two Parents. Two Perspectives. One Child Whose Needs Matter.", "Agreement Starts with Alignment."],
    "ack_statement": ("I have read and understand this Important Notice. I understand the difference between the private SA CoParents App and the court-ordered "
                      "SA CoParents Align process; that using SA CoParents Align is not legal advice and does not create an attorney-client or therapeutic relationship; "
                      "that information may be disclosed when authorized or required by law or court order; and that I had the opportunity to read this notice before continuing."),
}

AI_NOTICE = {
    "id": "ai",
    "brand": "SA CoParents Align",
    "kicker": "IMPORTANT NOTICE",
    "title": "Artificial Intelligence (AI) Generated Materials",
    "tagline": "My Voice. My Words. My Perspective.",
    "intro": "SA CoParents Align may provide tools that use artificial intelligence (AI) to help parents organize their thoughts, identify concerns, and prepare written statements. "
             "AI-generated material is not a professional finding, legal opinion, clinical assessment, or court-approved document.",
    "sections": [
        {"heading": "Use of AI-Generated Information", "lines": ["I understand and acknowledge that:"],
         "bullets": ["Any material generated through the use of artificial intelligence (AI) will not be adopted or relied upon by the SA CoParents Align professional as an independent professional finding.",
                     "AI-generated material will not be included in the SA CoParents professional report submitted to the court.",
                     "AI-generated material will not be submitted or offered by SA CoParents Align or its appointed professional as evidence in court.",
                     "The professional report will be based on information provided by the parents, the court-ordered assessment process, and the independent review and judgment of the court-appointed professional.",
                     "AI tools may assist me in organizing or preparing my statements, but I remain responsible for reviewing and confirming the accuracy of any information I submit."]},
        {"heading": "Parent Acknowledgment", "lines": [
            "I understand that AI-generated material will not be used as evidence by the SA CoParents Align professional or included as AI-generated content in the professional report submitted to the court.",
            "I further understand that my own statements, answers, and information may be reviewed and considered by the court-appointed professional as permitted by the court order."]},
    ],
    "closing": ["My Voice. My Words. My Perspective.", "SA CoParents Align", "Agreement Starts with Alignment."],
    "ack_statement": ("I have read and understand the Artificial Intelligence (AI) Generated Materials notice. AI-generated material is not a professional finding, legal opinion, "
                      "clinical assessment or court-approved document; it will not be included in the professional report or offered as evidence; and I remain responsible "
                      "for reviewing and confirming the accuracy of anything I submit."),
}

NOTICES = [IMPORTANT_NOTICE, AI_NOTICE]
NOTICE_IDS = [n["id"] for n in NOTICES]
ACK_STATEMENT = IMPORTANT_NOTICE["ack_statement"]


def notices_payload() -> dict:
    return {"version": COURT_NOTICE_VERSION, "notices": NOTICES, "notice": IMPORTANT_NOTICE, "ack_statement": ACK_STATEMENT}


def validate_ack(body: AckIn | None) -> str:
    """Both boxes ticked and a typed name — the parent signs both notices at once."""
    typed = ((body.signature_name if body else "") or "").strip()[:120]
    if len(typed) < 2:
        raise HTTPException(status_code=400, detail="Please type your full name to sign the notices")
    missing = [i for i in NOTICE_IDS if i not in ((body.accepted if body else None) or [])]
    if missing:
        raise HTTPException(status_code=400, detail="Please tick the box under each notice to confirm you have read and understood it")
    return typed


def current_ack(doc: dict, role: str) -> dict | None:
    """The parent's acknowledgment of the CURRENT notice version, else None."""
    ack = (doc.get("court_notice_ack") or {}).get(role)
    return ack if ack and ack.get("version") == COURT_NOTICE_VERSION else None


def require_notice_ack(doc: dict, role: str) -> None:
    """Court-referred cases: nothing can be finalized by a parent until they acknowledged the Important Notice."""
    if doc.get("court_referral_id") and role in ("a", "b") and not current_ack(doc, role):
        raise HTTPException(status_code=409, detail={"code": "notice_ack_required", "message": "Please read and acknowledge the Important Notice on your case page before submitting."})


def parents_missing_ack(doc: dict) -> list[str]:
    """Roles with submitted responses on a court-referred case that have not acknowledged the current notice."""
    if not doc.get("court_referral_id"):
        return []
    return [r for r in ("a", "b") if (doc.get("responses") or {}).get(r) and not current_ack(doc, r)]


async def record_ack(doc_id: str, role: str, user_id: str | None, name: str, typed: str, via: str) -> dict:
    from datetime import datetime, timezone
    ack = {"version": COURT_NOTICE_VERSION, "at": datetime.now(timezone.utc).isoformat(), "name": name, "signature_name": typed, "via": via, "notices": list(NOTICE_IDS)}
    await db.joint_reports.update_one({"id": doc_id}, {"$set": {f"court_notice_ack.{role}": ack}})
    await db.access_events.insert_one({"report_id": doc_id, "kind": "lifecycle", "action": f"Parent {role.upper()} signed both Important Notices — confidentiality/professional relationships and AI-generated materials (v{COURT_NOTICE_VERSION}, signed '{typed}', via {via})",
                                       "at": ack["at"], "by": user_id, "by_name": name, "by_role": "Parent"})
    return ack


async def adopt_invitation_ack(inv: dict, report: dict, user: dict) -> None:
    """On joining: an acknowledgment signed from the invitation email carries over to the case."""
    pre = inv.get("notice_ack")
    if pre and pre.get("version") == COURT_NOTICE_VERSION and report.get("court_referral_id") and not current_ack(report, inv["role"]):
        await record_ack(report["id"], inv["role"], user["_id"], user.get("name", ""), pre.get("signature_name", ""), "invitation email")


def _p(text: str, extra: str = "") -> str:
    return f'<p style="margin:0 0 8px;{extra}">{escape(text)}</p>'


def _notice_email_block(n: dict) -> str:
    body = (f'<p style="margin:0 0 2px;font-size:11px;letter-spacing:1px;color:#5B2A86;font-weight:bold">{escape(n["brand"])} · {escape(n["kicker"])}</p>'
            f'<p style="margin:0 0 4px;font-weight:bold;font-size:15px">{escape(n["title"])}</p>'
            + _p(n["tagline"], "font-style:italic") + _p(n["intro"]))
    for s in n["sections"]:
        body += f'<p style="margin:10px 0 4px;font-weight:bold">{escape(s["heading"])}</p>' + "".join(_p(x) for x in s["lines"])
        if s.get("bullets"):
            body += '<ul style="margin:0 0 8px 18px;padding:0">' + "".join(f"<li>{escape(b)}</li>" for b in s["bullets"]) + "</ul>"
    body += '<p style="margin:12px 0 0;font-weight:bold">' + "<br>".join(escape(c) for c in n["closing"]) + "</p>"
    return f'<table role="presentation" width="100%" style="margin:14px 0"><tr><td style="background:#F7F4FB;border-left:4px solid #5B2A86;padding:14px 16px;font-size:14px;line-height:1.5;color:#1F2A44">{body}</td></tr></table>'


def court_notices_email_html(token: str = "") -> str:
    """Both Important Notices for the court-referred invitation email, plus the acknowledge button (tokenised link) the parent clicks."""
    from core import app_url
    link = f"{app_url()}/acknowledge/{token}" if token else f"{app_url()}/court-ordered"
    boxes = "".join('<p style="margin:0 0 8px"><span style="display:inline-block;width:16px;height:16px;border:2px solid #5B2A86;border-radius:3px;vertical-align:middle;margin-right:8px"></span>'
                    f'<span style="font-size:12px;color:#555">{escape(n["ack_statement"])}</span></p>' for n in NOTICES)
    ack = ('<table role="presentation" width="100%" style="margin:14px 0"><tr><td style="border:2px solid #5B2A86;border-radius:6px;padding:14px 16px;font-size:14px;color:#1F2A44">'
           "<p style=\"margin:0 0 10px\"><strong>Please acknowledge both notices now</strong> — the confidentiality and protection of your information (not legal advice; no attorney-client or therapeutic relationship), "
           "and the notice on AI-generated materials.</p>" + boxes +
           f'<p style="margin:8px 0 8px"><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">I have read both — acknowledge and sign</a></p>'
           '<p style="margin:0;font-size:12px;color:#555">Nothing in your case can be finalized until both are signed. You can also sign on your case page after you join, and download a signed copy for your attorney.</p></td></tr></table>')
    return "".join(_notice_email_block(n) for n in NOTICES) + ack


async def _parent_email_for(doc: dict, role: str, inv: dict | None) -> str:
    uid = ((doc.get("participants") or {}).get(role) or {}).get("user_id")
    if uid:
        u = await db.users.find_one({"_id": uid}, {"email": 1}) or {}
        if u.get("email"):
            return u["email"]
    return (inv or {}).get("invitee_email") or ((doc.get("participants") or {}).get(role) or {}).get("email") or ""


def _nudge_html(link: str, pro_name: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"<p>A quick reminder from SA CoParents Align: the Important Notice for your court-referred case with {escape(pro_name or 'your professional')} is still waiting for your acknowledgment.</p>"
            "<p>It covers the confidentiality and protection of your information, and explains that using SA CoParents Align is not legal advice and creates no attorney-client or therapeutic relationship. "
            "Nothing in your case can be finalized until it is signed.</p>"
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">Read and acknowledge the notice</a></p>'
            '<p style="font-size:12px;color:#888">This email contains no case information. If you have already signed, you can ignore it.</p></td></tr></table>')


async def send_notice_nudge(doc: dict, role: str, pro_name: str, manual: bool = False) -> bool:
    """One neutral nudge to a parent who has not acknowledged: tokenised link if not yet joined, case page if joined."""
    from datetime import datetime, timezone
    from core import app_url
    from email_utils import send_email
    inv = await db.invitations.find_one({"report_id": doc["id"], "role": role}, {"_id": 0, "token": 1, "invitee_email": 1, "status": 1})
    to = await _parent_email_for(doc, role, inv)
    if not to:
        return False
    joined = bool(((doc.get("participants") or {}).get(role) or {}).get("user_id"))
    link = f"{app_url()}/joint/{doc['id']}" if joined else (f"{app_url()}/acknowledge/{inv['token']}" if inv and inv.get("token") else f"{app_url()}/court-ordered")
    try:
        await send_email(to=to, case_id=doc["id"], kind="notice_ack_nudge", to_role=f"Parent {role.upper()}", subject="Please acknowledge the Important Notice - SA CoParents Align", html=_nudge_html(link, pro_name))
    except Exception as exc:
        logger.warning("notice nudge failed for case %s: %s", doc["id"], exc)
        return False
    now = datetime.now(timezone.utc).isoformat()
    prev = ((doc.get("notice_nudges") or {}).get(role) or {})
    await db.joint_reports.update_one({"id": doc["id"]}, {"$set": {f"notice_nudges.{role}": {"count": int(prev.get("count", 0)) + 1, "last_at": now, "manual": manual}}})
    return True


NUDGE_FIRST_AFTER_DAYS, NUDGE_EVERY_DAYS, NUDGE_MAX = 2, 3, 3


async def signed_from_email(report_id: str, role: str) -> bool:
    """Signed from the invitation email but not joined yet — carries over on join, so no nudge."""
    inv = await db.invitations.find_one({"report_id": report_id, "role": role}, {"_id": 0, "notice_ack": 1})
    return bool(inv and (inv.get("notice_ack") or {}).get("version") == COURT_NOTICE_VERSION)


async def run_notice_ack_nudges(db_, send_email_unused=None, app_url_unused=None, logger_=None) -> int:
    """Daily: nudge court-referred parents who have not signed — first after 2 days, then every 3 days, at most 3 automatic nudges."""
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone.utc)
    sent = 0
    async for doc in db_.joint_reports.find({"court_referral_id": {"$exists": True, "$ne": None}, "closed_at": None, "archived": {"$ne": True}}, {"_id": 0}):
        pro = await db_.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"name": 1}) or {}
        for role in ("a", "b"):
            if current_ack(doc, role) or await signed_from_email(doc["id"], role):
                continue
            p = (doc.get("participants") or {}).get(role) or {}
            since = p.get("joined_at") or doc.get("invites_sent_at")
            if not since or since > (now - timedelta(days=NUDGE_FIRST_AFTER_DAYS)).isoformat():
                continue
            prev = (doc.get("notice_nudges") or {}).get(role) or {}
            if int(prev.get("count", 0)) >= NUDGE_MAX or (prev.get("last_at") and prev["last_at"] > (now - timedelta(days=NUDGE_EVERY_DAYS)).isoformat()):
                continue
            if await send_notice_nudge(doc, role, pro.get("name", "")):
                sent += 1
    return sent


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    @r.get("/court-notices")
    async def court_notices():
        return notices_payload()

    @r.get("/invitations/{token}/notice")
    async def invitation_notice(token: str):
        """From the invitation email (no account yet): who the notice is for and whether it is already signed. Token = the parent's private link."""
        inv = await db.invitations.find_one({"token": token}, {"_id": 0, "report_id": 1, "role": 1, "invitee_name": 1, "status": 1, "notice_ack": 1})
        if not inv:
            raise HTTPException(status_code=404, detail="This link is not valid")
        doc = await db.joint_reports.find_one({"id": inv["report_id"]}, {"_id": 0, "id": 1, "case_code": 1, "court_referral_id": 1, "court_notice_ack": 1, "professional_id": 1, "created_by": 1}) or {}
        pro = await db.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"name": 1}) or {}
        ack = current_ack(doc, inv["role"]) or (inv.get("notice_ack") if (inv.get("notice_ack") or {}).get("version") == COURT_NOTICE_VERSION else None)
        from core import invite_link
        return {"required": bool(doc.get("court_referral_id")), "acknowledged": ack, "first_name": (inv.get("invitee_name") or "").split(" ")[0], "case_code": doc.get("case_code"),
                "professional_name": pro.get("name", ""), "joined": inv.get("status") == "accepted", "join_link": invite_link(token), **notices_payload()}

    @r.post("/invitations/{token}/notice-ack")
    async def invitation_notice_ack(token: str, body: AckIn):
        """Sign from the invitation email. Stored on the invitation and, once the parent has joined, on the case."""
        inv = await db.invitations.find_one({"token": token}, {"_id": 0})
        if not inv:
            raise HTTPException(status_code=404, detail="This link is not valid")
        doc = await db.joint_reports.find_one({"id": inv["report_id"]}, {"_id": 0}) or {}
        if not doc.get("court_referral_id"):
            raise HTTPException(status_code=400, detail="This case is not court-referred")
        existing = current_ack(doc, inv["role"]) or (inv.get("notice_ack") if (inv.get("notice_ack") or {}).get("version") == COURT_NOTICE_VERSION else None)
        if existing:
            return {"acknowledged": existing}
        typed = validate_ack(body)
        from datetime import datetime, timezone
        pre = {"version": COURT_NOTICE_VERSION, "at": datetime.now(timezone.utc).isoformat(), "signature_name": typed, "via": "invitation email", "notices": list(NOTICE_IDS)}
        await db.invitations.update_one({"id": inv["id"]}, {"$set": {"notice_ack": pre}})
        uid = ((doc.get("participants") or {}).get(inv["role"]) or {}).get("user_id")
        if uid:
            ack = await record_ack(doc["id"], inv["role"], uid, inv.get("invitee_name", ""), typed, "invitation email")
        else:
            ack = pre
            await db.access_events.insert_one({"report_id": doc["id"], "kind": "lifecycle", "action": f"Parent {inv['role'].upper()} signed the Important Notice from the invitation email (v{COURT_NOTICE_VERSION}, '{typed}') — carries over when they join",
                                               "at": pre["at"], "by": None, "by_name": inv.get("invitee_name", ""), "by_role": "Parent"})
        return {"acknowledged": ack}

    @r.get("/joint/reports/{rid}/court-notice")
    async def court_notice_state(rid: str, user=Depends(get_current_user)):
        """Parent on a court-referred case: whether the notice still needs acknowledging (current version); others: required false."""
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        required = bool(doc.get("court_referral_id")) and bool(role)
        ack = ((doc.get("court_notice_ack") or {}).get(role) or None) if role else None
        if ack and ack.get("version") != COURT_NOTICE_VERSION:
            ack = None  # wording changed → confirm the current notice again
        return {"required": required, "acknowledged": ack, **notices_payload()}

    @r.post("/joint/reports/{rid}/court-notice-ack")
    async def court_notice_ack(rid: str, body: AckIn | None = None, user=Depends(get_current_user)):
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=403, detail="Only a parent on this case can acknowledge the notice")
        if not doc.get("court_referral_id"):
            raise HTTPException(status_code=400, detail="This case is not court-referred")
        existing = (doc.get("court_notice_ack") or {}).get(role)
        if existing and existing.get("version") == COURT_NOTICE_VERSION:
            return {"acknowledged": existing}
        typed = validate_ack(body)
        ack = await record_ack(rid, role, user["_id"], user.get("name", ""), typed, "case page")
        logger.info("important notice acknowledged on case %s by parent %s", rid, role)
        return {"acknowledged": ack}

    @r.get("/joint/reports/{rid}/court-notice-receipt.pdf")
    async def court_notice_receipt(rid: str, user=Depends(get_current_user)):
        """The parent's own signed acknowledgment document (for their attorney): the notice, typed name, date, version, case code."""
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=403, detail="Only the parent who signed can download their acknowledgment")
        ack = (doc.get("court_notice_ack") or {}).get(role)
        if not ack:
            raise HTTPException(status_code=404, detail="You have not confirmed the notice yet")
        from datetime import datetime, timezone
        await db.access_events.insert_one({"report_id": rid, "kind": "download", "action": f"Parent {role.upper()} downloaded their signed Important Notice acknowledgment", "at": datetime.now(timezone.utc).isoformat(),
                                           "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Parent"})
        pdf = build_receipt_pdf(doc, role, ack)
        code = re.sub(r"[^A-Za-z0-9-]", "", doc.get("case_code") or rid[:8])
        return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="important-notice-acknowledgment-{code}-parent-{role}.pdf"'})

    async def _ack_pdf_for(doc: dict, role: str, viewer: dict, viewer_role: str) -> Response:
        ack = (doc.get("court_notice_ack") or {}).get(role)
        if not ack:
            raise HTTPException(status_code=404, detail=f"Parent {role.upper()} has not signed the Important Notice yet")
        from datetime import datetime, timezone
        await db.access_events.insert_one({"report_id": doc["id"], "kind": "download", "action": f"{viewer_role} downloaded Parent {role.upper()}'s signed Important Notice acknowledgment", "at": datetime.now(timezone.utc).isoformat(),
                                           "by": viewer["_id"], "by_name": viewer.get("name", ""), "by_role": viewer_role})
        code = re.sub(r"[^A-Za-z0-9-]", "", doc.get("case_code") or doc["id"][:8])
        return Response(content=build_receipt_pdf(doc, role, ack), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="important-notice-acknowledgment-{code}-parent-{role}.pdf"'})

    @r.get("/professional/orders/{ref_id}/notice-ack/{role}.pdf")
    async def pro_ack_pdf(ref_id: str, role: str, user=Depends(get_current_user)):
        """The assigned professional's copy of a parent's signed acknowledgment (portal document)."""
        from core import PRO_ROLES
        if user.get("role") not in PRO_ROLES or role not in ("a", "b"):
            raise HTTPException(status_code=403, detail="Professionals only")
        ref = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0, "case_id": 1})
        doc = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref and ref.get("case_id") else None
        if not doc:
            raise HTTPException(status_code=404, detail="Order not found")
        return await _ack_pdf_for(doc, role, user, "Professional")

    @r.get("/court-dashboard/cases/{ref_id}/notice-ack/{role}.pdf")
    async def judge_ack_pdf(ref_id: str, role: str, user=Depends(get_current_user)):
        """The referring judge's copy of a parent's signed acknowledgment (portal document)."""
        if user.get("role") != "judge" or role not in ("a", "b"):
            raise HTTPException(status_code=403, detail="Court users only")
        ref = await db.court_referrals.find_one({"id": ref_id, "judge_id": user["_id"]}, {"_id": 0, "case_id": 1})
        doc = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref and ref.get("case_id") else None
        if not doc:
            raise HTTPException(status_code=404, detail="Referral not found")
        return await _ack_pdf_for(doc, role, user, "Court")

    @r.post("/professional/orders/{ref_id}/notice-nudge/{role}")
    async def pro_notice_nudge(ref_id: str, role: str, user=Depends(get_current_user)):
        """Professional sends a parent one reminder to sign (at most once a day)."""
        from core import PRO_ROLES
        if user.get("role") not in PRO_ROLES or role not in ("a", "b"):
            raise HTTPException(status_code=403, detail="Professionals only")
        ref = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0, "case_id": 1})
        doc = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref and ref.get("case_id") else None
        if not doc:
            raise HTTPException(status_code=404, detail="Order not found")
        if current_ack(doc, role):
            raise HTTPException(status_code=400, detail=f"Parent {role.upper()} has already signed")
        from datetime import datetime, timedelta, timezone
        last = ((doc.get("notice_nudges") or {}).get(role) or {}).get("last_at")
        if last and last > (datetime.now(timezone.utc) - timedelta(days=1)).isoformat():
            raise HTTPException(status_code=429, detail="A reminder went out in the last 24 hours — please wait a day")
        if not await send_notice_nudge(doc, role, user.get("name", ""), manual=True):
            raise HTTPException(status_code=400, detail="No email address on file for this parent")
        return {"ok": True}

    return r


def _mc(pdf, h: float, text: str) -> None:
    """Full-width paragraph that returns to the left margin (fpdf2 multi_cell otherwise parks x at the right edge)."""
    pdf.multi_cell(0, h, text, new_x="LMARGIN", new_y="NEXT")


def _notice_text(pdf, n: dict) -> None:
    from pdf_common import BODY, DARK, FONT, PURPLE, TEAL, _s
    pdf.set_font(FONT, "B", 8.5)
    pdf.set_text_color(*TEAL)
    pdf.cell(0, 5, _s(f"{n['brand']} · {n['kicker']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(FONT, "B", 13)
    pdf.set_text_color(*DARK)
    _mc(pdf, 7, _s(n["title"]))
    pdf.set_font(FONT, "I", 10)
    pdf.set_text_color(*BODY)
    _mc(pdf, 5.6, _s(n["tagline"]))
    pdf.set_font(FONT, "", 10)
    _mc(pdf, 5.6, _s(n["intro"]))
    for s in n["sections"]:
        pdf.ln(2.5)
        pdf.set_font(FONT, "B", 10.5)
        pdf.set_text_color(*DARK)
        _mc(pdf, 6, _s(s["heading"]))
        pdf.set_font(FONT, "", 10)
        pdf.set_text_color(*BODY)
        for line in s["lines"]:
            _mc(pdf, 5.6, _s(line))
            pdf.ln(0.8)
        for b in s.get("bullets", []):
            pdf.set_x(pdf.l_margin + 5)
            _mc(pdf, 5.6, _s(f"• {b}"))
    pdf.ln(4)
    pdf.set_font(FONT, "B", 10.5)
    pdf.set_text_color(*PURPLE)
    for c in n["closing"]:
        pdf.cell(0, 6, _s(c), new_x="LMARGIN", new_y="NEXT")


def _ticked_statement(pdf, text: str) -> None:
    from pdf_common import BODY, FONT, PURPLE, _s
    pdf.set_draw_color(*PURPLE)
    pdf.set_line_width(0.5)
    y = pdf.get_y()
    pdf.rect(pdf.l_margin, y, 4, 4, style="D")
    pdf.set_xy(pdf.l_margin + 0.6, y + 0.4)
    pdf.set_font(FONT, "B", 9)
    pdf.set_text_color(*PURPLE)
    pdf.cell(3.2, 3.2, _s("X"))
    pdf.set_xy(pdf.l_margin + 6, y)
    pdf.set_font(FONT, "", 9.5)
    pdf.set_text_color(*BODY)
    pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - 6, 5, _s(text), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def build_receipt_pdf(doc: dict, role: str, ack: dict) -> bytes:
    from pdf_common import BODY, FONT, GRAY, PURPLE, _new_pdf, _s
    from pdf_lens import brand_header
    pdf = _new_pdf()
    pdf.footer_meta = f"Important Notices acknowledgment · Case {doc.get('case_code') or ''} · Parent {role.upper()} · notice version {ack.get('version', '')}"
    brand_header(pdf)
    pdf.set_font(FONT, "B", 16)
    pdf.set_text_color(*PURPLE)
    _mc(pdf, 8, _s("Parent Acknowledgment of Important Notices"))
    pdf.set_font(FONT, "", 10)
    pdf.set_text_color(*GRAY)
    _mc(pdf, 5.5, _s("1. Confidentiality, protection of information, and professional relationships — not legal advice; no attorney-client or therapeutic relationship.  "
                              "2. Artificial Intelligence (AI) generated materials — not a professional finding, not included in the report, not offered as evidence."))
    pdf.ln(3)
    pdf.set_font(FONT, "", 10.5)
    pdf.set_text_color(*BODY)
    signed = ack.get("at", "")[:16].replace("T", " ") + " UTC"
    for label, value in (("Case ID", doc.get("case_code") or "—"), ("Child", doc.get("child_name") or "—"), ("Parent", f"Parent {role.upper()} · {ack.get('name') or ''}"),
                         ("Signed (typed name)", ack.get("signature_name") or ack.get("name") or "—"), ("Date and time", signed), ("Notice version", ack.get("version", "")), ("Signed via", ack.get("via") or "case page")):
        pdf.set_font(FONT, "B", 10.5)
        pdf.cell(44, 6.5, _s(label))
        pdf.set_font(FONT, "", 10.5)
        _mc(pdf, 6.5, _s(str(value)))
    pdf.ln(2)
    for n in NOTICES:
        _ticked_statement(pdf, n["ack_statement"])
    pdf.set_font(FONT, "I", 9)
    pdf.set_text_color(*GRAY)
    _mc(pdf, 5, _s("This document records that the parent named above ticked both acknowledgment boxes and typed their name in SA CoParents Align. "
                            "It contains no assessment answers or messages. Keep it for your attorney. The full text of both notices follows."))
    for n in NOTICES:
        pdf.add_page()
        _notice_text(pdf, n)
    return bytes(pdf.output())
