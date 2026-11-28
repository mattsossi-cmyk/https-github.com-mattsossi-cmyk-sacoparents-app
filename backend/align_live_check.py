"""Hourly check of the live SA CoParents Align site + the owner-only Align test send log.

POST /api/cron/align-live-check (cron_routes) -> run_check(): one connection check with a made-up code and no family
data. The first time the site answers (anything other than a 5xx or no answer) the owner (OPERATOR_EMAIL) gets one email.
GET /api/analytics/admin/align-test-log -> {live_check, sends}: admin only. Sends never include statement text or codes.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict

import httpx
from fastapi import APIRouter, Depends

from analytics_routes import require_admin
from auth import get_db
from models import UserPublic

log = logging.getLogger(__name__)
router = APIRouter(tags=["admin"])
LIVE_URL = "https://sacoparentsalign.com/api/integrations/case-update"
STATE = "align_live_check"
SEND_LOG = "foundation_align_send_log"
PROBE = {"token": "sacoparents-connection-check-invalid", "status": "foundation",
         "foundation_statement": {"content": "Connection check. No real statement."}}
MEANING = {404: "Align accepted our key (it rejected the made-up code, as expected).",
           401: "Align answered but rejected our key: the key needs updating before test sends can work."}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def probe() -> Any:
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(LIVE_URL, json=PROBE,
                                  headers={"x-integration-key": os.environ.get("INTEGRATION_SHARED_SECRET", "")})
        return r.status_code
    except httpx.HTTPError as exc:
        return type(exc).__name__


def _email_owner(status: int) -> bool:
    to = (os.environ.get("OPERATOR_EMAIL") or "").strip()
    if not to:
        log.info("align-live-check: OPERATOR_EMAIL not set; no email")
        return False
    from email_service import _branded_html, _send

    meaning = MEANING.get(status, f"It answered with code {status}.")
    body = (f'<p style="font-size:15px;line-height:1.6;margin:0 0 16px 0;">sacoparentsalign.com is answering again. '
            f"{meaning}</p><p style=\"font-size:15px;line-height:1.6;margin:0 0 16px 0;\">Sending is still switched off. "
            "Nothing about any family was sent: the check uses a made-up code and no statement.</p>")
    _send(to_email=to, subject="sacoparentsalign.com is answering again",
          html=_branded_html(headline="Align's live site is back", body_html=body, cta_label="", cta_url=None),
          text=f"sacoparentsalign.com is answering again. {meaning} Sending is still switched off.",
          failure_message="Couldn't send the Align live-site email.")
    return True


async def run_check(db) -> Dict[str, Any]:
    status = await probe()
    up = isinstance(status, int) and status < 500
    state = await db[STATE].find_one({"_id": "state"}) or {}
    update: Dict[str, Any] = {"last_checked_at": _now(), "last_status": status, "up": up}
    if up and not state.get("back_at"):
        update["back_at"] = update["last_checked_at"]
    if up and not state.get("notified_at"):
        try:
            if _email_owner(status):
                update["notified_at"] = update["last_checked_at"]
        except Exception as exc:  # noqa: BLE001
            log.warning("align-live-check email failed: %s", type(exc).__name__)
    await db[STATE].update_one({"_id": "state"}, {"$set": update}, upsert=True)
    return update


async def log_test_send(db, *, sender: str, status: Any, reply: Dict[str, Any]) -> None:
    keep = {k: str(v)[:200] for k, v in (reply or {}).items() if k in ("ok", "case_status", "detail")}
    await db[SEND_LOG].insert_one({"at": _now(), "sender": sender, "http_status": status, "reply": keep})


@router.get("/analytics/admin/align-test-log")
async def align_test_log(_: UserPublic = Depends(require_admin), db=Depends(get_db)):
    state = await db[STATE].find_one({"_id": "state"}, {"_id": 0}) or {}
    sends = await db[SEND_LOG].find({}, {"_id": 0}).sort("at", -1).to_list(200)
    return {"live_check": state, "sends": sends}
