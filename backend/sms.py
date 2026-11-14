"""Outbound SMS via Twilio's Messages REST API (httpx, no SDK). Text content is never stored; only kind/status/role are logged."""
import os
import re
from datetime import datetime, timezone

import httpx

from core import db, logger

SMS_SUBJECT_TAG = "sms"


def sms_configured() -> bool:
    return all(os.environ.get(k) for k in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER"))


def normalize_phone(raw: str) -> str:
    """US-friendly E.164: 10 digits → +1XXXXXXXXXX; 11 digits starting with 1 → +1…; already-international +… kept. '' when unusable."""
    digits = re.sub(r"\D", "", raw or "")
    if (raw or "").strip().startswith("+") and 8 <= len(digits) <= 15:
        return "+" + digits
    if len(digits) == 10:
        return "+1" + digits
    if len(digits) == 11 and digits.startswith("1"):
        return "+" + digits
    return ""


async def send_sms(to: str, body: str, case_id: str | None = None, kind: str = "sms", to_role: str = "") -> dict:
    """Returns {"ok", "sid"|"error"}. Logs to communications (no body). Raises nothing."""
    to = normalize_phone(to)
    now = datetime.now(timezone.utc).isoformat()
    log = {"case_id": case_id, "kind": kind, "channel": "sms", "to_role": to_role, "at": now, "provider": "twilio", "subject": "[sms]"}
    if not to:
        await db.communications.insert_one({**log, "status": "skipped", "error": "invalid number"})
        return {"ok": False, "error": "invalid number"}
    if not sms_configured():
        await db.communications.insert_one({**log, "status": "skipped", "error": "sms not configured"})
        return {"ok": False, "error": "Texting is not set up yet (Twilio keys missing)"}
    sid, token, sender = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"], os.environ["TWILIO_FROM_NUMBER"]
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", auth=(sid, token),
                                  data={"To": to, "From": sender, "Body": body[:1500]})
        data = r.json() if r.content else {}
        if r.status_code >= 300:
            err = data.get("message") or f"HTTP {r.status_code}"
            logger.warning("twilio sms failed (%s): %s", r.status_code, err)
            await db.communications.insert_one({**log, "status": "failed", "error": err[:200]})
            return {"ok": False, "error": err}
        await db.communications.insert_one({**log, "status": "sent", "provider_id": data.get("sid")})
        return {"ok": True, "sid": data.get("sid")}
    except Exception as exc:
        logger.warning("twilio sms exception: %s", exc)
        await db.communications.insert_one({**log, "status": "failed", "error": str(exc)[:200]})
        return {"ok": False, "error": "could not reach the texting service"}


def parent_text_body(mode: str, pro_name: str, link: str, code: str) -> str:
    """'link' = private link in the text (judge's choice); 'neutral' = no link, points to the email."""
    if mode == "link":
        return (f"SA CoParents Align: the court has referred your family and {pro_name} will guide the process. Your private link: {link} "
                f"Participation code {code}. Please keep this to yourself. Reply STOP to opt out.")
    return (f"SA CoParents Align: the court has referred your family to work with {pro_name}. Check your email from {pro_name} for your private link. "
            "Reply STOP to opt out.")
