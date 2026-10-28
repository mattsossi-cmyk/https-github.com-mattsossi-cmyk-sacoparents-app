"""Agreement reminders, run daily from the sa-reassess-reminder cron (the app is at the 5-cron limit). Neutral wording only
(never topics, answers or who has signed), and none while the case is on a safety hold.
- Amendments: once per amendment, after it has waited 7 days for signatures, both parents in the app and by email.
- Proposals: once, 7 days after one parent started the agreement, the parent who hasn't added proposals, in the app and by email.
"""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Callable, Dict, Optional

import agreement_logic as logic
from case_safety import CASES
from email_service import send_amendment_reminder, send_proposal_reminder
from foundation_hookup import AGREEMENT_LINK, readiness
from foundation_routes import Parent
from notifications import notify_user

logger = logging.getLogger(__name__)
WAIT = timedelta(days=7)
MESSAGE = "A gentle reminder: an amendment to your agreement is still waiting for signatures"
PROPOSALS_MESSAGE = ("A gentle reminder: your co-parent started a proposed Co-Parenting Agreement. "
                     "You can add your proposals whenever you're ready")
PROPOSALS_LINK = "/alignment-to-agreement"


async def _email(db, user_id: str, send_email: Callable[..., None], link: str, stats: Dict[str, int], what: str) -> None:
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0, "email": 1, "name": 1}) or {}
    if not user.get("email"):
        return
    try:
        await asyncio.to_thread(send_email, to_email=user["email"], link_url=link,
                                first_name=(user.get("name") or "").split(" ")[0] or None)
        stats["emails"] += 1
    except Exception as exc:  # noqa: BLE001 — an email failure must never stop the other reminders
        logger.warning("%s reminder email failed: %s", what, exc)


async def send_proposal_reminders(db, send_email: Callable[..., None] = send_proposal_reminder,
                                  now: Optional[datetime] = None) -> Dict[str, int]:
    now = now or datetime.now(timezone.utc)
    stats = {"due": 0, "reminded": 0, "held": 0, "emails": 0}
    docs = db.coparenting_agreements.find({"started_at": {"$lte": now - WAIT}, "proposals_reminded": {"$ne": True}},
                                          {"_id": 0, "family_id": 1, "state": 1})
    async for doc in docs:
        st = logic.normalized(doc["state"])
        waiting = [r for r in logic.ROLES if not (st.get("sharedBy") or {}).get(r)]
        if st["status"] != "draft" or len(waiting) != 1:
            continue
        case = await db[CASES].find_one({"case_id": doc["family_id"]}, {"_id": 0, "parents": 1}) or {}
        to = next((p["user_id"] for p in case.get("parents") or [] if p.get("user_id") and p.get("role") == waiting[0]), None)
        if not to:
            continue
        stats["due"] += 1
        if (await readiness(db, Parent(user_id=to, role=waiting[0], family_id=doc["family_id"])))["state"] == "hold":
            stats["held"] += 1
            continue
        claimed = await db.coparenting_agreements.update_one(
            {"family_id": doc["family_id"], "proposals_reminded": {"$ne": True}},
            {"$set": {"proposals_reminded": True, "proposals_reminded_at": now}})
        if not claimed.modified_count:
            continue
        stats["reminded"] += 1
        await notify_user(db, to, PROPOSALS_MESSAGE, PROPOSALS_LINK)
        await _email(db, to, send_email, os.environ["PUBLIC_APP_URL"].rstrip("/") + PROPOSALS_LINK, stats, "proposal")
    return stats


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
            await _email(db, p["user_id"], send_email, link, stats, "amendment")
    return stats
