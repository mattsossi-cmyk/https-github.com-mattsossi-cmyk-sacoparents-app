"""Reviewer email alerts. The emails never hold names, answers or the tier.
- New amber or red review: every named reviewer gets "A safety review is waiting." (notify_reviewers).
- Red review still open after 24 hours: once per case, backup reviewers get a second alert, or the owner if there's
  no backup (escalate_red, run hourly from the align-live-check cron).
Both follow the journey setting review_emails. Each round is logged with counts only (collection safety_review_alerts).
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict

from email_service import send_safety_review_still_waiting, send_safety_review_waiting
from journey_settings import journey_settings
from safety_reviewers import reviewer_emails

LOG, REVIEWS = "safety_review_alerts", "safety_reviews"
logger = logging.getLogger(__name__)


def safety_page_link() -> str:
    return os.environ["PUBLIC_APP_URL"].rstrip("/") + "/admin/safety"


async def _send_all(db, kind: str, to, send: Callable[..., None]) -> Dict[str, int]:
    sent = failed = 0
    for email in to:
        try:
            await asyncio.to_thread(send, to_email=email, link_url=safety_page_link())
            sent += 1
        except Exception:
            failed += 1
            logger.warning("A safety review alert email could not be sent.")
    await db[LOG].insert_one({"at": datetime.now(timezone.utc).isoformat(), "kind": kind, "sent": sent, "failed": failed})
    return {"sent": sent, "failed": failed}


async def notify_reviewers(db, send: Callable[..., None] = send_safety_review_waiting) -> Dict[str, Any]:
    if not (await journey_settings(db))["review_emails"]:
        return {"sent": 0, "failed": 0, "skipped": True}
    return {**await _send_all(db, "new", await reviewer_emails(db), send), "skipped": False}


async def escalate_red(db, send: Callable[..., None] = send_safety_review_still_waiting,
                       now: datetime = None) -> Dict[str, Any]:
    if not (await journey_settings(db))["review_emails"]:
        return {"cases": 0, "sent": 0, "failed": 0, "skipped": True}
    now = now or datetime.now(timezone.utc)
    owner = (os.environ.get("SAFETY_REVIEWER_OWNER") or "").strip().lower()
    backups = [e for e in await reviewer_emails(db) if e != owner]
    to = backups or ([owner] if owner else [])
    stats = {"cases": 0, "sent": 0, "failed": 0, "skipped": False}
    due = db[REVIEWS].find({"status": "open", "tier": "red", "escalated_at": None,
                            "created_at": {"$lt": (now - timedelta(hours=24)).isoformat()}}, {"_id": 0, "review_id": 1})
    async for r in due:
        # Claim first, so a case is never escalated twice even if two runs overlap.
        claimed = await db[REVIEWS].update_one({"review_id": r["review_id"], "escalated_at": None},
                                               {"$set": {"escalated_at": now.isoformat()}})
        if not claimed.modified_count:
            continue
        stats["cases"] += 1
        out = await _send_all(db, "escalation", to, send)
        stats["sent"] += out["sent"]
        stats["failed"] += out["failed"]
    return stats
