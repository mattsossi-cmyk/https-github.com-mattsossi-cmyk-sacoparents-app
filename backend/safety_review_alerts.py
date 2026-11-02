"""Emails every named safety reviewer "A safety review is waiting." when a new amber or red review arrives.
The email never holds names, answers or the tier. Switch: journey setting review_emails. Each round is logged
with counts only (collection safety_review_alerts)."""
import asyncio
import logging
import os
from datetime import datetime, timezone
from typing import Any, Callable, Dict

from email_service import send_safety_review_waiting
from journey_settings import journey_settings
from safety_reviewers import reviewer_emails

LOG = "safety_review_alerts"
logger = logging.getLogger(__name__)


async def notify_reviewers(db, send: Callable[..., None] = send_safety_review_waiting) -> Dict[str, Any]:
    if not (await journey_settings(db))["review_emails"]:
        return {"sent": 0, "failed": 0, "skipped": True}
    link = os.environ["PUBLIC_APP_URL"].rstrip("/") + "/admin/safety"
    sent = failed = 0
    for email in await reviewer_emails(db):
        try:
            await asyncio.to_thread(send, to_email=email, link_url=link)
            sent += 1
        except Exception:
            failed += 1
            logger.warning("A safety review alert email could not be sent.")
    await db[LOG].insert_one({"at": datetime.now(timezone.utc).isoformat(), "sent": sent, "failed": failed})
    return {"sent": sent, "failed": failed, "skipped": False}
