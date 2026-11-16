"""Daily reminders for the digital Order of Referral (run from the hearing-reminder cron, 8am Central).

1. Legal Report Due Reminder — 7 days before the ordered Professional Legal Report is due, email the professional once,
   with a one-click link to their Legal Lens draft for that case.
2. Order Reminder — a signed order with no clerk filing date after 5 days: email the Bexar court accounts of that district
   (the judge who signed plus the court's staff accounts) once, with a link to the order's filing panel.
"""
from datetime import date, datetime, timedelta, timezone
from html import escape

from core import app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email

LEGAL_REPORT_LEAD_DAYS = 7
UNFILED_ORDER_DAYS = 5


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _foot() -> str:
    return f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. Procedural reminder only — no parent answers are included.</p></td></tr></table>'


_HEAD = '<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'


def _button(href: str, label: str) -> str:
    return f'<p><a href="{href}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">{label}</a></p>'


async def run_legal_report_due_reminders(today: date | None = None) -> int:
    today = today or _now().date()
    due_on = (today + timedelta(days=LEGAL_REPORT_LEAD_DAYS)).isoformat()
    refs = await db.court_referrals.find({"legal_report_ordered": True, "legal_report_due": {"$gt": "", "$lte": due_on, "$gte": today.isoformat()},
                                          "status": {"$in": ["pending", "accepted"]}, "filed_report": {"$in": [None]}, "legal_report_reminder_sent": {"$in": [None]}}, {"_id": 0}).to_list(500)
    sent = 0
    for x in refs:
        claimed = await db.court_referrals.update_one({"id": x["id"], "legal_report_reminder_sent": {"$in": [None]}}, {"$set": {"legal_report_reminder_sent": _now().isoformat()}})
        if claimed.modified_count != 1:
            continue
        pro = await db.users.find_one({"_id": x["professional_id"]}, {"name": 1, "email": 1}) or {}
        if not pro.get("email"):
            continue
        days = (date.fromisoformat(x["legal_report_due"]) - today).days
        link = f"{app_url()}/cases/{x.get('case_id')}/professional-report" if x.get("case_id") else f"{app_url()}/professional-report"
        cause = escape(x.get("cause_number") or "")
        html = (_HEAD + f"<p>Hi {escape(pro.get('name', ''))},</p>"
                f"<p>The <strong>Professional Legal Report</strong> ordered in the Order of Referral for <strong>Cause No. {cause}</strong> ({escape(x.get('court_name') or 'court')}) "
                f"is due <strong>{x['legal_report_due']}</strong> — in {days} day{'s' if days != 1 else ''}. Your Legal Lens draft for this case is one click away; finalize it with your Section 6C verification and file it with the court from your Court Orders page.</p>"
                + _button(link, "Open my Legal Lens draft") + _foot())
        try:
            await send_email(to=pro["email"], case_id=x.get("case_id") or x["id"], kind="legal_report_due", to_role="Professional", subject=f"Professional Legal Report due {x['legal_report_due']} - Cause No. {x.get('cause_number') or ''}", html=html)
        except Exception as exc:
            logger.warning("legal report due reminder failed for %s: %s", x["id"], exc)
            await db.court_referrals.update_one({"id": x["id"]}, {"$unset": {"legal_report_reminder_sent": ""}})
            continue
        if x.get("case_id"):
            await db.access_events.insert_one({"report_id": x["case_id"], "kind": "lifecycle", "action": f"Legal Report due reminder emailed to the professional (due {x['legal_report_due']})",
                                               "at": _now().isoformat(), "by": "system", "by_name": "SA CoParents Align", "by_role": "System"})
        sent += 1
    return sent


async def run_unfiled_order_reminders(today: date | None = None) -> int:
    today = today or _now().date()
    cutoff = (datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc) - timedelta(days=UNFILED_ORDER_DAYS)).isoformat()
    orders = await db.referral_orders.find({"status": "signed", "signature.signed_at": {"$lte": cutoff}, "unfiled_reminder_sent": {"$in": [None]}}, {"_id": 0, "signed_html": 0}).to_list(500)
    sent = 0
    for o in orders:
        claimed = await db.referral_orders.update_one({"id": o["id"], "unfiled_reminder_sent": {"$in": [None]}}, {"$set": {"unfiled_reminder_sent": _now().isoformat()}})
        if claimed.modified_count != 1:
            continue
        district = (o.get("fields") or {}).get("judicial_district") or ""
        court_users = await db.users.find({"role": "judge", "approved": True, "profile.judicial_district": district}, {"email": 1, "name": 1}).to_list(50)
        signer = await db.users.find_one({"_id": o.get("signed_by_id") or (o.get("signature") or {}).get("user_id")}, {"email": 1, "name": 1})
        recipients = {u["email"]: u for u in court_users + ([signer] if signer else []) if u and u.get("email")}
        if not recipients:
            continue
        f = o["fields"]
        days = (today - date.fromisoformat(o["signature"]["signed_at"][:10])).days
        link = f"{app_url()}/court/referral-orders/{o['id']}"
        html = (_HEAD + "<p>Hello,</p>"
                f"<p>The digital <strong>Order of Referral</strong> for <strong>Cause No. {escape(f.get('cause_number') or '')}</strong> ({escape(district)} Judicial District) was signed by "
                f"{escape(o['signature']['name'])} {days} days ago and <strong>no District Clerk filing date has been recorded</strong> yet.</p>"
                "<p>If the order has been filed, record the filing date and upload the file-stamped copy; if not, this is a nudge so nothing slips.</p>"
                + _button(link, "Record the filing") + _foot())
        ok = 0
        for email, u in recipients.items():
            try:
                await send_email(to=email, case_id=o.get("case_id") or o["id"], kind="order_unfiled", to_role="Court", subject=f"Order of Referral not yet filed - Cause No. {f.get('cause_number') or ''}", html=html)
                ok += 1
            except Exception as exc:
                logger.warning("unfiled order reminder to %s failed for %s: %s", email, o["id"], exc)
        if not ok:
            await db.referral_orders.update_one({"id": o["id"]}, {"$unset": {"unfiled_reminder_sent": ""}})
            continue
        await db.referral_order_audit.insert_one({"order_id": o["id"], "action": "unfiled_reminder", "at": _now().isoformat(), "by": "system", "by_name": "SA CoParents Align", "detail": {"recipients": ok, "days_since_signed": days}})
        sent += 1
    return sent
