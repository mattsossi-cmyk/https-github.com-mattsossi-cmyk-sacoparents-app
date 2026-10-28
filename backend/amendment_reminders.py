"""Amendment reminders: once per amendment, after it has waited 7 days for signatures, both parents get a gentle
reminder in the app and by email. Neutral wording only (never topics, answers or who has signed), and none while the
case is on a safety hold. Runs daily from the sa-reassess-reminder cron (the app is at the 5-cron limit).
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Callable, Dict, Optional

import agreement_logic as logic
from case_safety import CASES
from email_service import send_amendment_reminder
from foundation_hookup import AGREEMENT_LINK, readiness
from foundation_routes import Parent
from notifications import notify_user

logger = logging.getLogger(__name__)
WAIT = timedelta(days=7)
MESSAGE = "A gentle reminder: an amendment to your agreement is still waiting for signatures"


async def send_amendment_reminders(db, send_email: Callable[..., None] = send_amendment_reminder,
                                   now: Optional[datetime] = None) -> Dict[str, int]:
    now = now or datetime.now(timezone.utc)
    stats = {"due": 0, "reminded": 0, "held": 0, "emails": 0}
    docs = db.coparenting_agreements.find({"amend_ready.at": {"$lte": now - WAIT}},
                                          {"_id": 0, "family_id": 1, "state": 1, "amend_ready": 1, "amend_reminded": 1})
    async for doc in docs:
        num = doc["amend_ready"]["number"]
        if doc.get("amend_reminded") == num or logic.pending_amendment(logic.normalized(doc["state"])) != num:
            continue
        stats["due"] += 1
        case = await db[CASES].find_one({"case_id": doc["family_id"]}, {"_id": 0, "parents": 1}) or {}
        parents = [p for p in case.get("parents") or [] if p.get("user_id") and p.get("role") in logic.ROLES]
        if not parents:
            continue
        first = Parent(user_id=parents[0]["user_id"], role=parents[0]["role"], family_id=doc["family_id"])
        if (await readiness(db, first))["state"] == "hold":
            stats["held"] += 1
            continue
        claimed = await db.coparenting_agreements.update_one(
            {"family_id": doc["family_id"], "amend_reminded": {"$ne": num}},
            {"$set": {"amend_reminded": num, "amend_reminded_at": now}})
        if not claimed.modified_count:
            continue
        stats["reminded"] += 1
        link = os.environ["PUBLIC_APP_URL"].rstrip("/") + AGREEMENT_LINK
        for p in parents:
            await notify_user(db, p["user_id"], MESSAGE, AGREEMENT_LINK)
            user = await db.users.find_one({"user_id": p["user_id"]}, {"_id": 0, "email": 1, "name": 1}) or {}
            if not user.get("email"):
                continue
            try:
                await asyncio.to_thread(send_email, to_email=user["email"], link_url=link,
                                        first_name=(user.get("name") or "").split(" ")[0] or None)
                stats["emails"] += 1
            except Exception as exc:  # noqa: BLE001 — an email failure must never stop the other reminders
                logger.warning("amendment reminder email failed: %s", exc)
    return stats
