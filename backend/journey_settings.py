"""Admin switches for the Self Journey (collection app_settings, key "journey"); every change is logged."""
from datetime import datetime, timezone
from typing import Any, Dict

COLL, LOG = "app_settings", "journey_settings_log"
# Branching safety check: approved by the founder's safety advisor, so on unless an admin turns it off.
# Short co-parenting check: a draft the founder approves first, so off until an admin turns it on.
DEFAULTS = {"branching_safety": True, "short_coparenting": False}


async def journey_settings(db) -> Dict[str, Any]:
    doc = await db[COLL].find_one({"key": "journey"}, {"_id": 0}) or {}
    return {k: bool(doc.get(k, v)) for k, v in DEFAULTS.items()}


async def set_journey_setting(db, name: str, value: bool, by: str) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    await db[COLL].update_one({"key": "journey"}, {"$set": {name: value, "updated_at": now, "updated_by": by}}, upsert=True)
    await db[LOG].insert_one({"at": now, "by": by, "name": name, "value": value})
    return await journey_settings(db)
