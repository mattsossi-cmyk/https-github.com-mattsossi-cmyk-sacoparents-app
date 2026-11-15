"""Daily: a parent's private link that was delivered 3+ days ago and never opened is re-sent automatically (email, plus text when the
court chose texts), and the case professional is told. At most UNOPENED_MAX automatic re-sends per link, UNOPENED_EVERY_DAYS apart."""
from datetime import datetime, timedelta, timezone
from html import escape

from core import app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email
from joint_helpers import InviteSpec, invite_expired, send_invite_email, text_parent_link

UNOPENED_AFTER_DAYS = 3
UNOPENED_EVERY_DAYS = 3
UNOPENED_MAX = 2
DELIVERY_KINDS = ("invitation", "invitation_sms", "invitation_reminder")


async def _last_delivery(report_id: str, role: str) -> str | None:
    doc = await db.communications.find_one({"case_id": report_id, "kind": {"$in": list(DELIVERY_KINDS)}, "to_role": f"Parent {role.upper()}", "status": {"$nin": ["skipped", "failed"]}}, {"_id": 0, "at": 1}, sort=[("at", -1)])
    return doc["at"] if doc else None


async def _text_held(report: dict) -> bool:
    """True when the court order carries a protective order or a Family Violence / Safety Assessment."""
    if not report.get("court_referral_id"):
        return False
    ref = await db.court_referrals.find_one({"id": report["court_referral_id"]}, {"_id": 0, "protective_order": 1, "requested_reports": 1, "family_violence_alleged": 1}) or {}
    return bool(ref.get("protective_order")) or bool(ref.get("family_violence_alleged")) or "family_violence" in (ref.get("requested_reports") or [])


def _pro_html(pro_name: str, parent_label: str, report: dict, channels: str, n: int) -> str:
    code = escape(report.get("case_code") or report["id"][:8])
    held_note = ('<p style="color:#B91C1C"><strong>No text was sent automatically.</strong> The order carries a protective order or a Family Violence / Safety Assessment, '
                 "so texts to a possibly shared or monitored phone wait for you: if you decide a text is safe, use Resend link in Invite Parents.</p>") if "held" in channels else ""
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"<p>Hi {escape(pro_name or 'there')},</p>"
            f"<p><strong>{escape(parent_label)}</strong> on case <strong>{code}</strong> had not opened their private link {UNOPENED_AFTER_DAYS} days after it was sent, so we re-sent it automatically ({escape(channels)}). "
            f"This is automatic re-send {n} of {UNOPENED_MAX}.</p>{held_note}"
            "<p>If the link still goes unopened, the Invite Parents list on your dashboard shows the open status next to each parent so you can follow up another way. "
            "You can also switch automatic re-sends off for this parent there (Auto re-send: on/off).</p>"
            f'<p><a href="{app_url()}/dashboard#awaiting-parents" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Open Invite Parents</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. No parent answers or messages are included.</p></td></tr></table>')


async def run_unopened_link_nudges(now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=UNOPENED_AFTER_DAYS)).isoformat()
    sent = 0
    async for inv in db.invitations.find({"status": "pending", "last_opened_at": {"$in": [None]}, "unopened_nudges": {"$not": {"$gte": UNOPENED_MAX}}}, {"_id": 0}):
        if invite_expired(inv):
            continue
        last_nudge = inv.get("last_unopened_nudge_at")
        if last_nudge and last_nudge > (now - timedelta(days=UNOPENED_EVERY_DAYS)).isoformat():
            continue
        delivered = await _last_delivery(inv["report_id"], inv["role"])
        if not delivered or delivered > cutoff:
            continue
        report = await db.joint_reports.find_one({"id": inv["report_id"]}, {"_id": 0})
        if not report or report.get("is_demo") or report.get("joint_paused") or report.get("archived") or report.get("closed_at"):
            continue
        if (report.get("auto_resend_paused") or {}).get(inv["role"]):
            continue  # the professional switched automatic re-sends off for this parent
        pro = await db.users.find_one({"_id": report.get("professional_id") or report.get("created_by")}, {"name": 1, "email": 1}) or {}
        n = int(inv.get("unopened_nudges") or 0) + 1
        # claim first so two overlapping runs never double-send
        claimed = await db.invitations.update_one({"id": inv["id"], "unopened_nudges": inv.get("unopened_nudges")}, {"$set": {"unopened_nudges": n, "last_unopened_nudge_at": now.isoformat()}})
        if claimed.modified_count != 1:
            continue
        spec = InviteSpec(report_id=report["id"], role=inv["role"], invitee_name=inv.get("invitee_name", ""), invitee_email=inv["invitee_email"], inviter_name=inv.get("inviter_name") or pro.get("name", "A professional"),
                          child_name=report.get("child_name", ""), subject_label=report.get("subject_label", ""), code=inv.get("code", ""), via_professional=True, court_ordered=bool(report.get("court_referral_id")))
        try:
            await send_invite_email(spec, inv["token"])
        except Exception as exc:
            logger.warning("unopened-link nudge email failed for %s: %s", inv["id"], exc)
            await db.invitations.update_one({"id": inv["id"]}, {"$set": {"unopened_nudges": n - 1}})
            continue
        # Safety hold: no automatic text when a protective order is in place or a Family Violence / Safety Assessment was ordered —
        # a shared or monitored phone must not receive an unexpected text. The professional can still send one by hand.
        held = await _text_held(report)
        text = {"sent": False, "reason": "held: protective order / family-violence assessment on the order"} if held else await text_parent_link(report, inv["role"], inv, pro.get("name", ""))
        channels = "email + text" if text["sent"] else "email only — text held for your decision (safety order)" if held else "email"
        label = f"Parent {inv['role'].upper()}" + (f" ({inv['invitee_name']})" if inv.get("invitee_name") else "")
        await db.access_events.insert_one({"report_id": report["id"], "kind": "lifecycle", "action": f"Private link re-sent automatically to {label} — not opened {UNOPENED_AFTER_DAYS} days after delivery ({channels})",
                                           "at": now.isoformat(), "by": "system", "by_name": "SA CoParents Align", "by_role": "System"})
        if pro.get("email"):
            try:
                await send_email(to=pro["email"], case_id=report["id"], kind="unopened_link_nudge", to_role="Professional", subject=f"{label}'s private link re-sent - not opened after {UNOPENED_AFTER_DAYS} days - {EMAIL_FROM_NAME}",
                                 html=_pro_html(pro.get("name", ""), label, report, channels, n))
            except Exception as exc:
                logger.warning("unopened-link professional notice failed for %s: %s", inv["id"], exc)
        sent += 1
    return sent
