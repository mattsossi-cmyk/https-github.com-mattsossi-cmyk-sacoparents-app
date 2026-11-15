"""Joint case helpers shared by the joint, admin, cron and integration route modules."""

import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import HTTPException

from core import INVITE_EXPIRY_DAYS, _parse_iso, app_url, db, invite_link, logger
from court_workflow import court_stage
from email_utils import EMAIL_FROM_NAME, MINIMAL_NOTIFICATIONS, send_email
from joint_engine import REDACTION_NOTICE


def new_code():
    alphabet = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(6))


CASE_STATUS_ORDER = ["DRAFT", "INVITED", "ONE_COMPLETE", "READY_FOR_ALIGNMENT", "REPORT_GENERATED", "CLOSED"]


def case_status(doc: dict) -> str:
    if doc.get("closed_at"):
        return "CLOSED"
    if doc.get("report_generated_at"):
        return "REPORT_GENERATED"
    done = sum(1 for r in ("a", "b") if doc.get("responses", {}).get(r))
    if done == 2:
        return "READY_FOR_ALIGNMENT"
    if done == 1:
        return "ONE_COMPLETE"
    return "INVITED" if doc.get("status") != "draft" else "DRAFT"


def report_role(doc, user_id):
    for role in ("a", "b"):
        p = doc["participants"].get(role) or {}
        if p.get("user_id") == user_id:
            return role
    return None


def can_view_report(doc, user_id):
    return (
        report_role(doc, user_id) is not None
        or doc.get("professional_id") == user_id
        or user_id in doc.get("shared_with", [])
    )


def _participants_public(doc: dict) -> dict:
    out = {}
    for r in ("a", "b"):
        p = doc["participants"][r]
        out[r] = {
            "name": p.get("name", ""),
            "accepted": bool(p.get("user_id")),
            "completed": bool(doc.get("responses", {}).get(r)),
            "imported": bool((doc.get("responses", {}).get(r) or {}).get("imported")),
        }
    return out


def _invitation_public(invitation: dict) -> dict:
    return {
        "id": invitation["id"],
        "code": invitation["code"],
        "link": invite_link(invitation["token"]),
        "invitee_email": invitation["invitee_email"],
        "status": invitation["status"],
    }




def invite_expired(inv: dict) -> bool:
    created = _parse_iso(inv.get("created_at"))
    if created is None:
        return False
    return created + timedelta(days=INVITE_EXPIRY_DAYS) < datetime.now(timezone.utc)


def _pending_public(pending: list) -> list:
    out = []
    for i in pending:
        created = i.get("created_at", "")
        expires_at = ""
        try:
            expires_at = (datetime.fromisoformat(created) + timedelta(days=INVITE_EXPIRY_DAYS)).isoformat()
        except ValueError:
            pass
        out.append({"id": i["id"], "role": i["role"], "invitee_email": i["invitee_email"], "invitee_name": i.get("invitee_name", ""), "status": i["status"], "created_at": created, "expires_at": expires_at, "expired": invite_expired(i),
                    "first_opened_at": i.get("first_opened_at"), "last_opened_at": i.get("last_opened_at"), "opens": int(i.get("opens") or 0)})
    return out


async def mark_invitation_opened(token: str) -> None:
    """A parent opened their private link (join page, acknowledgment page or the assessment app's lookup). Time only — no device or location."""
    now = datetime.now(timezone.utc).isoformat()
    await db.invitations.update_one({"token": token}, {"$set": {"last_opened_at": now}, "$inc": {"opens": 1}, "$min": {"first_opened_at": now}})


def joint_public(doc: dict, user: dict, invitation: dict | None = None, pending: list | None = None) -> dict:
    uid = user["_id"]
    role = report_role(doc, uid)
    out = {
        "id": doc["id"],
        "subject": doc["subject"],
        "subject_label": doc["subject_label"],
        "child_name": doc["child_name"],
        "status": doc["status"],
        "created_at": doc["created_at"],
        "my_role": role,
        "safety_step_satisfied": __import__("safety_screening").safety_step_satisfied(doc, role) if role else None,
        "is_creator": doc.get("created_by") == uid,
        "protective_order": bool(doc.get("protective_order")),
        "professional_name": doc.get("professional_name"),
        "is_safety": bool(doc.get("is_safety")),
        "subjects": doc.get("subjects") or [doc["subject"]],
        "kind": doc.get("kind", "joint_report"),
        "shared_with_me": uid in doc.get("shared_with", []),
        "case_code": doc.get("case_code"),
        "case_status": case_status(doc),
        "closed_at": doc.get("closed_at"),
        "archived": bool(doc.get("archived")),
        "participants": _participants_public(doc),
        "link_resent_at": doc.get("link_resent_at") or {},
        "auto_resend_paused": doc.get("auto_resend_paused") or {},
        "is_demo": bool(doc.get("is_demo")),
    }
    if doc.get("case_reference") and doc.get("created_by") == uid:
        out["case_reference"] = doc["case_reference"]
    if doc.get("created_by") == uid:
        out["session_outcome"] = doc.get("session_outcome")
        out["court"] = doc.get("court")
        out["court_stage"] = court_stage(doc)
        out["court_submissions"] = doc.get("court_submissions") or []
    if role:
        my = doc.get("responses", {}).get(role)
        out["my_answers"] = my.get("answers") if my else None
    if doc.get("created_by") == uid:
        out["foundation_statements"] = [{"side": side, "parent": (doc.get("participants", {}).get(side) or {}).get("name") or f"Parent {side.upper()}", "title": s.get("title", "Foundation Statement"), "content": s.get("content", ""), "structured": bool(s.get("structured"))}
                                        for side in ("a", "b") for s in (doc.get("responses", {}).get(side) or {}).get("foundation") or []]
        out["safety_route"] = any((doc.get("responses", {}).get(s) or {}).get("safety_route") or (doc.get("safety_flags") or {}).get(s) for s in ("a", "b"))
        out["safety_case_id"] = doc.get("safety_case_id")
        if invitation:
            out["invitation"] = _invitation_public(invitation)
        if pending:
            out["pending_invitations"] = _pending_public(pending)
    if role:
        out["my_foundation_shared"] = bool((doc.get("responses", {}).get(role) or {}).get("foundation"))
        imp = (doc.get("foundation_imports") or {}).get(role)  # the parent's OWN statement received from the parent app; never the other side's, never for professionals/courts
        if imp:
            out["my_foundation_import"] = {"title": imp.get("title"), "content": imp.get("content", ""), "structured": bool(imp.get("structured")), "completed_at": imp.get("completed_at"),
                                           "received_at": imp.get("received_at"), "source": imp.get("source"), "included": bool(out["my_foundation_shared"] and any(s.get("source") == imp.get("source") for s in (doc["responses"][role].get("foundation") or [])))}
    return out


@dataclass
class InviteSpec:
    report_id: str
    role: str
    invitee_name: str
    invitee_email: str
    inviter_name: str
    child_name: str
    subject_label: str
    code: str = ""
    via_professional: bool = False
    notify: bool = True  # False: create the token/code only (court-opened cases email parents later or by the court)
    court_ordered: bool = False  # True: include the parents' "You've received a court order — what happens next?" video


COURT_PROFESSIONAL_NOTICE = (
    "The court has assigned you to work with a designated SA CoParents professional. The professional may be a licensed attorney or a licensed mental health professional. "
    "Interacting with the professional on the app does not create an attorney-client relationship, nor does it create a therapeutic relationship between you and the mental health professional. "
    "The court has appointed these professionals to help you, in part, to work within the SA CoParents Align system and generate, through the app, Foundation Statements and Co-Parenting Agreements. "
    "Editing the statements, editing the Co-Parenting Agreement, providing them to your therapist, and reviewing them with your attorney for final review and submission is something you will be responsible for. "
    "The professional's job is then to create an alignment report to the court based upon the statements prepared by both parents."
)


def court_professional_notice_html(token: str = "") -> str:
    """Email block for court-referred parents: the Important Notice + acknowledge button (court_notices.py)."""
    from court_notices import court_notices_email_html
    return court_notices_email_html(token)



def court_ordered_video_html() -> str:
    """Email block: thumbnail + link to the parents' court-order explainer video (replaces the general overview for parents)."""
    base = app_url()
    return (f'<table role="presentation" style="margin:14px 0"><tr><td><a href="{base}/court-ordered" style="display:block;text-decoration:none">'
            f'<img src="{base}/court-ordered-parents-thumb.jpg" width="480" alt="Watch: The Six Step Path - what happens after your court order (4 min 20 s)" style="display:block;max-width:100%;height:auto;border-radius:8px;border:1px solid #e5e2ee"/></a>'
            f'<p style="margin:6px 0 0;font-size:13px;color:#555"><a href="{base}/court-ordered" style="color:#5B2A86;font-weight:bold">Watch first (4 min 20 s):</a> the Six Step Path - what happens next, from creating your account to the report going to court. Captioned.</p></td></tr></table>')


def _invite_email_content(spec: InviteSpec, token: str) -> tuple[str, str]:
    link = invite_link(token)
    subject = "An invitation from SA CoParents" if MINIMAL_NOTIFICATIONS else "Invitation to Complete Your SA CoParents Assessment"
    closing = (
        "After both parents have completed the requested assessment, SA CoParents Align will prepare "
        "the Joint Alignment Report for the authorized professional."
        if spec.via_professional else
        "After both parents have completed the requested assessment, SA CoParents Align will prepare "
        "the Joint Alignment Report."
    )
    closing += f" {REDACTION_NOTICE}"
    html = (
        '<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
        f"<p>Hi {escape(spec.invitee_name or 'there')},</p>"
        "<p>You have been invited to participate in an SA CoParents Joint Alignment Report "
        f"at the request of {escape(spec.inviter_name)}.</p>"
        "<p>Your private participation code is:</p>"
        f'<p><strong style="font-size:18px;letter-spacing:2px">{escape(spec.code)}</strong></p>'
        "<p>This invitation includes a private check-in before the assessment. Please complete it on a device only you can access.</p>"
        + (court_ordered_video_html() + court_professional_notice_html(token) if spec.court_ordered else "") +
        "<p>Please use the link below to complete your individual SA CoParents assessment.</p>"
        "<p>Your individual responses are completed privately. Your co-parent will complete their own "
        "assessment separately. The Joint Alignment process is designed to identify areas of shared "
        "understanding, differences in perspective, and issues that may benefit from further discussion.</p>"
        f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;'
        'padding:12px 24px;text-decoration:none;border-radius:6px">Complete My Assessment</a></p>'
        f"<p>{closing}</p>"
        f'<table role="presentation" style="margin-top:8px"><tr><td style="vertical-align:top;padding-right:14px">'
        f'<img src="{app_url()}/api/verify/{escape(spec.code)}/qr.png" width="96" height="96" alt="QR code to verify this professional" style="display:block;border:1px solid #ddd;border-radius:6px"></td>'
        f'<td style="vertical-align:top;font-size:13px;color:#444">Want to confirm who sent this? Scan the code or visit '
        f'<a href="{app_url()}/verify?code={escape(spec.code)}" style="color:#5B2A86">{escape(app_url())}/verify</a> and enter case code <strong>{escape(spec.code)}</strong> '
        "to see the professional's approval and credential status.</td></tr></table>"
        "<p>Please do not forward this invitation or share your sign-in credentials.</p>"
        f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. If the button does not '
        "work, sign in and enter your participation code instead.</p></td></tr></table>"
    )
    return subject, html


async def send_invite_email(spec: InviteSpec, token: str):
    from safety_invites import build_invite_email
    subject, html, reply_to = await build_invite_email(spec.report_id, spec.invitee_name, spec.inviter_name, spec.code, token)
    await send_email(to=spec.invitee_email, subject=subject, html=html, reply_to=reply_to, case_id=spec.report_id, kind="invitation", to_role=f"Parent {spec.role.upper()}")


async def text_parent_link(report: dict, role: str, inv: dict, pro_name: str) -> dict:
    """Text the parent their private link when the court chose texts for them (none | neutral | link). {"sent", "reason"} — never raises."""
    if not report.get("court_referral_id"):
        return {"sent": False, "reason": "not a court-referred case"}
    from sms import parent_text_body, send_sms, sms_configured
    ref = await db.court_referrals.find_one({"id": report["court_referral_id"]}, {"_id": 0, f"parent_{role}_phone": 1, f"parent_{role}_text_mode": 1}) or {}
    phone, mode = ref.get(f"parent_{role}_phone") or "", ref.get(f"parent_{role}_text_mode") or "neutral"
    if not phone:
        return {"sent": False, "reason": "no mobile number on the order"}
    if mode == "none":
        return {"sent": False, "reason": "the court chose no text for this parent"}
    if not sms_configured():
        return {"sent": False, "reason": "texting not configured"}
    res = await send_sms(phone, parent_text_body(mode, pro_name or "your professional", invite_link(inv["token"]), inv.get("code", "")), case_id=report["id"], kind="invitation_sms", to_role=f"Parent {role.upper()}")
    return {"sent": bool(res.get("ok")), "reason": None if res.get("ok") else res.get("error", "failed")}


async def create_invitation(spec: InviteSpec):
    iid = str(uuid.uuid4())
    token = secrets.token_urlsafe(24)
    spec.invitee_email = spec.invitee_email.lower()
    code = spec.code or new_code()
    doc = {
        "id": iid,
        "report_id": spec.report_id,
        "role": spec.role,
        "invitee_name": spec.invitee_name.strip(),
        "invitee_email": spec.invitee_email,
        "inviter_name": spec.inviter_name,
        "token": token,
        "code": code,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    if (await db.joint_reports.find_one({"id": spec.report_id}, {"joint_paused": 1}) or {}).get("joint_paused"):
        raise HTTPException(status_code=423, detail="This step isn't available right now. Your professional will follow up.")
    await db.invitations.insert_one(doc)
    if not spec.notify:
        return doc
    try:
        await send_invite_email(spec, token)
    except Exception:
        logger.warning(f"Invitation email not sent to {spec.invitee_email}")
    return doc



async def get_joint_report_doc(rid, user):
    doc = await db.joint_reports.find_one({"id": rid}, {"_id": 0})
    if not doc or not can_view_report(doc, user["_id"]):
        raise HTTPException(status_code=404, detail="Joint report not found")
    return doc

def _actor_label(doc: dict, user: dict) -> str:
    if doc.get("created_by") == user["_id"] or doc.get("professional_id") == user["_id"]:
        return "Assigned professional"
    role = report_role(doc, user["_id"])
    if role:
        return f"Parent {'1' if role == 'a' else '2'}"
    return "Shared professional"
