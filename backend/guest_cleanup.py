"""Daily guest cleanup: guest (no-account) sandbox data is deleted 1 year from first activity, as /data-retention says.

A guest's `guest_expires_at` is set when the guest starts (created_at + GUEST_LIFETIME_HOURS, 1 year by default).
Runs from the daily release-check cron. Guests who created a real account are no longer guests and are never touched.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from account_purge import purge_account

log = logging.getLogger(__name__)
BATCH = 200


async def purge_expired_guests(db, limit: int = BATCH) -> int:
    now = datetime.now(timezone.utc).isoformat()
    rows = await db.users.find(
        {"is_guest": True, "guest_expires_at": {"$lte": now}}, {"_id": 0, "user_id": 1, "email": 1}
    ).to_list(limit)
    for r in rows:
        await purge_account(db, r["user_id"], r.get("email") or "")
    if rows:
        log.info("guest cleanup: deleted %d expired guest accounts", len(rows))
    return len(rows)
