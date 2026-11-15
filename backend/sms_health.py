"""Admin texting health: what Twilio did with each text (accepted / delivered / undelivered-filtered / failed) so blocked texts are visible.
Message bodies are never stored or shown — only kind, role, status, Twilio status/error code and time."""
import os
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException

from core import db, logger
from sms import sms_configured

FINAL = {"delivered", "undelivered", "failed", "read"}
# Twilio error codes that mean the carrier / destination blocked or rejected the text (not our fault, but invisible without this card).
ERROR_HELP = {
    "30003": "Unreachable destination handset (off / out of coverage)",
    "30004": "Message blocked by the destination (do-not-disturb or carrier block)",
    "30005": "Unknown destination handset (number may be wrong or inactive)",
    "30006": "Landline or unreachable carrier (cannot receive texts)",
    "30007": "Carrier filtered the message as spam / unregistered traffic (A2P 10DLC)",
    "30008": "Unknown error at the carrier",
    "30034": "Sender number not registered for A2P 10DLC — register the campaign in Twilio",
    "21610": "Recipient replied STOP (opted out)",
    "21211": "Invalid 'To' phone number",
    "21408": "Permission to send to this region not enabled in Twilio",
}


def _twilio_auth() -> tuple[str, str]:
    return os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]


async def refresh_delivery(limit: int = 40) -> int:
    """Poll Twilio for accepted texts that do not have a final delivery status yet; store it on the communications log."""
    if not sms_configured():
        return 0
    sid, token = _twilio_auth()
    since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    docs = await db.communications.find({"channel": "sms", "status": "sent", "provider_id": {"$ne": None}, "at": {"$gte": since}, "delivery_status": {"$nin": list(FINAL)}},
                                        {"_id": 0, "provider_id": 1, "at": 1}).sort("at", -1).to_list(limit)
    n = 0
    async with httpx.AsyncClient(timeout=15) as client:
        for d in docs:
            try:
                r = await client.get(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages/{d['provider_id']}.json", auth=(sid, token))
                if r.status_code >= 300:
                    continue
                data = r.json()
                upd = {"delivery_status": data.get("status"), "delivery_checked_at": datetime.now(timezone.utc).isoformat()}
                if data.get("error_code"):
                    upd["delivery_error_code"] = str(data["error_code"])
                    upd["delivery_error"] = (data.get("error_message") or ERROR_HELP.get(str(data["error_code"])) or "")[:200]
                await db.communications.update_one({"provider_id": d["provider_id"]}, {"$set": upd})
                n += 1
            except Exception as exc:
                logger.warning("twilio status poll failed for %s: %s", d.get("provider_id"), exc)
    return n


def _row(c: dict, codes: dict) -> dict:
    status = c.get("status")
    dstat, code = c.get("delivery_status"), c.get("delivery_error_code")
    if status == "sent":
        outcome = "delivered" if dstat in ("delivered", "read") else "filtered" if dstat == "undelivered" and code == "30007" else "undelivered" if dstat in ("undelivered", "failed") else "accepted"
    else:
        outcome = status or "unknown"  # failed (Twilio rejected the request) | skipped (not configured / invalid / held)
    return {"id": c.get("id"), "at": c.get("at"), "kind": c.get("kind"), "to_role": c.get("to_role"), "case_code": codes.get(c.get("case_id")), "outcome": outcome,
            "twilio_status": dstat, "error_code": code, "error": c.get("delivery_error") or c.get("error"), "help": ERROR_HELP.get(code or "", "")}


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    def _admin(user: dict) -> None:
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin only")

    @r.get("/admin/sms-status")
    async def sms_status(user=Depends(get_current_user)):
        _admin(user)
        since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        docs = await db.communications.find({"channel": "sms", "at": {"$gte": since}}, {"_id": 0}).sort("at", -1).to_list(500)
        case_ids = list({d.get("case_id") for d in docs if d.get("case_id")})
        codes = {}
        if case_ids:
            async for c in db.joint_reports.find({"id": {"$in": case_ids}}, {"_id": 0, "id": 1, "case_code": 1}):
                codes[c["id"]] = c.get("case_code")
            async for x in db.court_referrals.find({"id": {"$in": case_ids}}, {"_id": 0, "id": 1, "case_code": 1, "cause_number": 1}):
                codes[x["id"]] = x.get("case_code") or x.get("cause_number")
        rows = [_row(d, codes) for d in docs]
        counts = {k: sum(1 for x in rows if x["outcome"] == k) for k in ("delivered", "accepted", "filtered", "undelivered", "failed", "skipped")}
        unchecked = sum(1 for d in docs if d.get("status") == "sent" and d.get("provider_id") and d.get("delivery_status") not in FINAL)
        last_check = max((d.get("delivery_checked_at") or "" for d in docs), default="") or None
        return {"configured": sms_configured(), "window_days": 30, "counts": counts, "total": len(rows), "unchecked": unchecked, "last_check": last_check,
                "stop_wording": True, "rows": rows[:100], "error_help": ERROR_HELP}

    @r.post("/admin/sms-status/refresh")
    async def sms_status_refresh(user=Depends(get_current_user)):
        _admin(user)
        if not sms_configured():
            return {"ok": False, "checked": 0, "reason": "Texting is not configured (Twilio keys missing)"}
        return {"ok": True, "checked": await refresh_delivery()}

    return r
