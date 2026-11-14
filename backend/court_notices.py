"""Court-referred parent notices (owner wording): the court-appointed professional notice and the Confidentiality / Privacy notice.
Sent in every court-referred invitation email, shown on /court-ordered, and acknowledged by each parent on their case page."""
from html import escape

from fastapi import APIRouter, Depends, HTTPException

from core import db, logger
from joint_helpers import get_joint_report_doc, report_role

COURT_NOTICE_VERSION = "2026-11-14.1"

PROFESSIONAL_NOTICE = {
    "title": "About your court-appointed professional",
    "lines": [
        "The court has assigned you to work with a designated SA CoParents professional. The professional may be a licensed attorney or a licensed mental health professional.",
        "Interacting with the professional on the app does not create an attorney-client relationship, nor does it create a therapeutic relationship between you and the mental health professional.",
        "The court has appointed these professionals to help you, in part, to work within the SA CoParents Align system and generate, through the app, Foundation Statements and Co-Parenting Agreements.",
        "Editing the statements, editing the Co-Parenting Agreement, providing them to your therapist, and reviewing them with your attorney for final review and submission is something you will be responsible for.",
        "The professional's job is then to create an alignment report to the court based upon the statements prepared by both parents.",
    ],
}

PRIVACY_NOTICE = {
    "kicker": "IMPORTANT PRIVACY NOTICE",
    "title": "Confidentiality and Protection of Your Information",
    "intro": "Your privacy matters. We take steps to protect the personal information you share through SA CoParents App and SA CoParents Align.",
    "sections": [
        {"heading": "1. Information You Share in the SA CoParents App", "lines": [
            "Information you enter or create in the SA CoParents App is private to your account.",
            "SA CoParents professionals will not have access to your personal assessments, answers, or documents created in the parent app unless access or disclosure is specifically required by a court order.",
            "Using the SA CoParents App does not, by itself, give a court-appointed professional permission to view your private information."]},
        {"heading": "2. Information You Provide Under a Court Order", "lines": [
            "Information you provide as part of a court-ordered assessment is handled separately from your private parent-app information.",
            "Your court-appointed professional may use this information only as permitted by the court order and the assessment process.",
            "Assessment information will not be shared with the other parent, the parties involved in your case, or any outside person or organization unless:"],
         "bullets": ["You have provided the required written authorization;", "Disclosure is required by a valid court order or subpoena; or", "Disclosure is otherwise required by applicable law."]},
        {"heading": "3. Your Information Is Protected", "lines": [
            "SA CoParents is committed to protecting your personal information.",
            "Your answers are collected to help the appointed professional understand your concerns, your child's needs, and your family's situation.",
            "Your private parent-app information is not automatically included in a professional report or shared with the court."]},
        {"heading": "4. Important Legal Notice", "lines": [
            "Confidentiality is subject to applicable law, valid court orders, subpoenas, and mandatory reporting requirements.",
            "Information provided during a court-ordered assessment may be used in a report to the court when authorized or required by the governing court order."]},
    ],
    "closing": ["Your Privacy Matters. Your Voice Matters. Your Child Matters.", "SA CoParents App | SA CoParents Align", "Agreement Starts with Alignment."],
}

ACK_STATEMENT = "I have read and understand the notice about my court-appointed professional and the Confidentiality and Protection of Your Information notice."


def notices_payload() -> dict:
    return {"version": COURT_NOTICE_VERSION, "professional_notice": PROFESSIONAL_NOTICE, "privacy_notice": PRIVACY_NOTICE, "ack_statement": ACK_STATEMENT}


def _p(text: str, extra: str = "") -> str:
    return f'<p style="margin:0 0 8px;{extra}">{escape(text)}</p>'


def court_notices_email_html() -> str:
    """Both notices for the court-referred invitation email, plus the line that the parent confirms them in the app."""
    box = 'style="background:#F7F4FB;border-left:4px solid #5B2A86;padding:14px 16px;font-size:14px;line-height:1.5;color:#1F2A44"'
    pro = f'<p style="margin:0 0 6px;font-weight:bold">{escape(PROFESSIONAL_NOTICE["title"])}</p>' + "".join(_p(x) for x in PROFESSIONAL_NOTICE["lines"])
    priv = (f'<p style="margin:0 0 2px;font-size:11px;letter-spacing:1px;color:#5B2A86;font-weight:bold">{escape(PRIVACY_NOTICE["kicker"])}</p>'
            f'<p style="margin:0 0 8px;font-weight:bold;font-size:15px">{escape(PRIVACY_NOTICE["title"])}</p>' + _p(PRIVACY_NOTICE["intro"]))
    for s in PRIVACY_NOTICE["sections"]:
        priv += f'<p style="margin:10px 0 4px;font-weight:bold">{escape(s["heading"])}</p>' + "".join(_p(x) for x in s["lines"])
        if s.get("bullets"):
            priv += '<ul style="margin:0 0 8px 18px;padding:0">' + "".join(f"<li>{escape(b)}</li>" for b in s["bullets"]) + "</ul>"
    priv += '<p style="margin:12px 0 0;font-weight:bold">' + "<br>".join(escape(c) for c in PRIVACY_NOTICE["closing"]) + "</p>"
    ack = ('<table role="presentation" width="100%" style="margin:14px 0"><tr><td style="border:2px solid #5B2A86;border-radius:6px;padding:12px 16px;font-size:14px;color:#1F2A44">'
           '<p style="margin:0"><span style="display:inline-block;width:16px;height:16px;border:2px solid #5B2A86;border-radius:3px;vertical-align:middle;margin-right:8px"></span>'
           f"<strong>Please confirm when you sign in:</strong> {escape(ACK_STATEMENT)} You will be asked to tick this box on your case page before you continue.</p></td></tr></table>")
    return (f'<table role="presentation" width="100%" style="margin:14px 0"><tr><td {box}>{pro}</td></tr></table>'
            f'<table role="presentation" width="100%" style="margin:14px 0"><tr><td {box}>{priv}</td></tr></table>' + ack)


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    @r.get("/court-notices")
    async def court_notices():
        return notices_payload()

    @r.get("/joint/reports/{rid}/court-notice")
    async def court_notice_state(rid: str, user=Depends(get_current_user)):
        """Parent on a court-referred case: whether the notices still need acknowledging; others: required false."""
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        required = bool(doc.get("court_referral_id")) and bool(role)
        ack = ((doc.get("court_notice_ack") or {}).get(role) or None) if role else None
        return {"required": required, "acknowledged": ack, **notices_payload()}

    @r.post("/joint/reports/{rid}/court-notice-ack")
    async def court_notice_ack(rid: str, user=Depends(get_current_user)):
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=403, detail="Only a parent on this case can acknowledge the notices")
        if not doc.get("court_referral_id"):
            raise HTTPException(status_code=400, detail="This case is not court-referred")
        existing = (doc.get("court_notice_ack") or {}).get(role)
        if existing and existing.get("version") == COURT_NOTICE_VERSION:
            return {"acknowledged": existing}
        from datetime import datetime, timezone
        ack = {"version": COURT_NOTICE_VERSION, "at": datetime.now(timezone.utc).isoformat(), "name": user.get("name", "")}
        await db.joint_reports.update_one({"id": rid}, {"$set": {f"court_notice_ack.{role}": ack}})
        await db.access_events.insert_one({"report_id": rid, "kind": "lifecycle", "action": f"Parent {role.upper()} confirmed they read and understood the court-referred notices (v{COURT_NOTICE_VERSION})",
                                           "at": ack["at"], "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Parent"})
        logger.info("court notices acknowledged on case %s by parent %s", rid, role)
        return {"acknowledged": ack}

    return r
