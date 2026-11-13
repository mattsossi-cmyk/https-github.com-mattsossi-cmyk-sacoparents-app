"""Judge-facing notifications: one-page welcome (approval / auto-approval) and neutral referral status alerts.
Alerts carry procedural facts only — never scores, flags or parent answers — and each fires once per referral."""
from html import escape

from core import app_url, db, logger
from email_utils import EMAIL_FROM_NAME, FIXTURE_EMAIL_RE, send_email

WALKTHROUGH_STEPS = [
    "Sign in with your court email — password or a one-time emailed code.",
    "Choose the participating professional who will receive the case.",
    "Enter the cause number, court and the parents' names and emails.",
    "Pick the assessments. Family violence & safety is always included and runs first.",
    "Submit. Both parents' private links are prepared at once; the professional sends them after accepting — the court never contacts parents.",
    "“Case sent” confirms the referral. Status updates arrive by email and under Court cases; the packet appears when the professional submits it.",
]

ALERTS = {
    "accepted": ("Referral accepted - Cause No. {cause}",
                 "<p>Your Honor,</p><p><strong>{pro}</strong> has accepted the referral for <strong>Cause No. {cause}</strong>{code}.</p>"
                 "<p>Next: {pro} sends each parent their private link. You will hear again when both parents have completed their assessments.</p>"),
    "parents_complete": ("Both parents have completed - Cause No. {cause}",
                         "<p>Your Honor,</p><p>Both parents have completed their assessments for <strong>Cause No. {cause}</strong>{code}.</p>"
                         "<p>{pro} is now reviewing the Joint Report and preparing the Professional Statement. Nothing is visible to the court until the professional submits the packet.</p>"),
    "report_ready": ("Joint Report ready for professional review - Cause No. {cause}",
                     "<p>Your Honor,</p><p>The Joint Report for <strong>Cause No. {cause}</strong>{code} has been generated and is with <strong>{pro}</strong> for review.</p>"
                     "<p>The court receives the Joint Report and Professional Statement when the professional submits them; you will be emailed at that moment.</p>"),
}
JUDGE_ALERT_KINDS = {"court_referral_accepted": "Referral accepted", "court_parents_complete": "Both parents completed", "court_report_ready": "Joint Report ready (professional review)"}
_KIND = {"accepted": "court_referral_accepted", "parents_complete": "court_parents_complete", "report_ready": "court_report_ready"}


def _wrap(inner: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"{inner}<p style=\"font-size:12px;color:#888\">Sent by {escape(EMAIL_FROM_NAME)}. This notice contains procedural status only; parent answers are never emailed.</p></td></tr></table>")


def judge_welcome_html(name: str) -> str:
    base = app_url()
    steps = "".join(f'<li style="margin:4px 0">{escape(s)}</li>' for s in WALKTHROUGH_STEPS)
    return _wrap(
        f'<p style="font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#5B2A86;font-weight:bold;margin:0">Judicial Portal</p>'
        f'<h1 style="font-size:22px;margin:6px 0 12px">Welcome, {escape(name or "Your Honor")}</h1>'
        "<p>Your SA CoParents Align court account is active. The Judicial Portal lets you refer a family to a participating professional in about two minutes and follow the case until the Joint Report and Professional Statement are submitted to the court.</p>"
        f'<p style="margin:18px 0"><a href="{base}/court-dashboard" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 24px;text-decoration:none;border-radius:6px;font-weight:bold">Open the Judicial Portal</a></p>'
        f'<a href="{base}/court-dashboard" style="display:block;text-decoration:none"><img src="{base}/judge-walkthrough-thumb.jpg" width="600" alt="Watch: How to submit a case to your SA CoParents professional (1 min 49 s)" style="display:block;max-width:100%;height:auto;border-radius:8px;border:1px solid #e5e2ee"/></a>'
        '<p style="font-size:13px;color:#666;margin:6px 0 18px">Watch the narrated walkthrough (1 min 49 s, captioned) — it plays at the top of your portal.</p>'
        '<h2 style="font-size:16px;margin:18px 0 6px">How a referral works</h2>'
        f'<ol style="padding-left:20px;margin:0">{steps}</ol>'
        '<h2 style="font-size:16px;margin:18px 0 6px">Two ways to sign in</h2>'
        f'<p style="margin:0">Use your password, or request a one-time 6-digit code sent to your court email at <a href="{base}/auth?court=1" style="color:#5B2A86">{escape(base.replace("https://", ""))}/auth?court=1</a>. Nothing to install.</p>'
        '<h2 style="font-size:16px;margin:18px 0 6px">What the court sees</h2>'
        "<p style=\"margin:0\">Procedural status, and the Joint Report and Professional Statement once the professional submits them. Raw parent answers and private safety check-ins are never shown to the court or to the other parent.</p>"
        "<p style=\"margin-top:18px\">Questions? Reply to this email.</p>"
    )


async def send_judge_welcome(user: dict) -> str | None:
    """Email the one-page welcome and stamp the account. Returns the timestamp (also stamped for fixture addresses, which are never emailed)."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    if not FIXTURE_EMAIL_RE.search(user["email"]):
        try:
            await send_email(to=user["email"], subject=f"Welcome to the Judicial Portal - {EMAIL_FROM_NAME}", html=judge_welcome_html(user.get("name", "")), kind="judge_welcome", to_role="Court")
        except Exception as exc:
            logger.warning("judge welcome email failed: %s", exc)
            return None
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"welcome_email_sent_at": now}})
    return now


async def notify_judge(ref: dict, event: str) -> bool:
    """Send one neutral status alert per (referral, event). Returns True when sent/recorded now, False if already done or not applicable."""
    from datetime import datetime, timezone
    if event not in ALERTS or not ref or not ref.get("judge_email"):
        return False
    res = await db.court_referrals.update_one({"id": ref["id"], f"judge_alerts.{event}": {"$exists": False}}, {"$set": {f"judge_alerts.{event}": datetime.now(timezone.utc).isoformat()}})
    if not res.modified_count:
        return False
    subject, body = ALERTS[event]
    code = f" · Case ID <span style=\"font-family:monospace\">{escape(ref['case_code'])}</span>" if ref.get("case_code") else ""
    inner = body.format(pro=escape(ref.get("professional_name") or "The professional"), cause=escape(ref.get("cause_number") or ""), code=code)
    inner += f'<p><a href="{app_url()}/court-dashboard" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Open the Judicial Portal</a></p>'
    try:
        await send_email(to=ref["judge_email"], case_id=ref["id"], kind=_KIND[event], to_role="Court", subject=subject.format(cause=ref.get("cause_number") or ""), html=_wrap(inner))
    except Exception as exc:
        logger.warning("judge alert %s failed for referral %s: %s", event, ref["id"], exc)
    return True


async def notify_judge_for_case(case: dict, event: str) -> bool:
    """Alert the referring judge for a court-referred case (no-op for private professional cases)."""
    if not case or not case.get("court_referral_id"):
        return False
    ref = await db.court_referrals.find_one({"id": case["court_referral_id"]}, {"_id": 0})
    return await notify_judge(ref, event)
