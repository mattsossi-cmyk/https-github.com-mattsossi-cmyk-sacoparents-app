"""safety_gate.py: keeps co-parent invitations off for a parent with an older saved concerning safety result.

The in-app safety screen is off (the safety step is the Family check-in on SA CoParents Align). A parent with
no saved result is never blocked. A parent whose latest saved result is level 1 or 2 still can't invite or
nudge the co-parent; they see only the neutral NOT_AVAILABLE note, never a level or a safety reason.
A named professional's case settings sent from SA CoParents Align lift the hold.
Invitations to professionals are never gated here.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

BLOCKED_LEVEL_CEILING = 2
LIFTS = "safety_flag_lifts"  # admin lifts of a parent's safety flag (reason + who + when)

NOT_AVAILABLE_CODE = "not_available"
NOT_AVAILABLE = "This isn't available right now. Safety First on SA CoParents Align is the next step."


class IPVGateError(HTTPException):
    def __init__(self) -> None:
        super().__init__(status_code=403, detail={"code": NOT_AVAILABLE_CODE, "message": NOT_AVAILABLE})
        self.gate_code = NOT_AVAILABLE_CODE


async def _latest_safety_level(db: AsyncIOMotorDatabase, user_id: str) -> Optional[int]:
    """Level (1..4) of this parent's most recent saved assessment, or None. Internal enforcement only."""
    doc = await db.safety_assessments.find_one(
        {"user_id": user_id},
        {"_id": 0, "result.level": 1},
        sort=[("created_at", -1)],
    )
    if not doc:
        return None
    level = (doc.get("result") or {}).get("level")
    return int(level) if isinstance(level, (int, float)) else None


async def lifted_by_professional(db: AsyncIOMotorDatabase, user_id: str) -> bool:
    """A named professional's case settings (signed, from SA CoParents Align) replace the old-result hold."""
    import case_safety
    for case_id in await case_safety.case_ids_for(db, user_id):
        rec = await case_safety.read_record(db, case_id, "system", "old_result_hold")
        if rec and rec.get("set_by") == "professional":
            return True
    return False


def _when(v: Any) -> Optional[datetime]:
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


async def flag_sources(db: AsyncIOMotorDatabase, user_id: str) -> Dict[str, Any]:
    """When each of this parent's safety flags was raised, by source. Internal and admin use only."""
    out: Dict[str, Any] = {}
    ps = await db.portal_state.find_one({"user_id": user_id}, {"_id": 0, "safety_ack": 1}) or {}
    ack = ps.get("safety_ack") or {}
    if ack.get("flagged"):
        out["Earlier safety quick check"] = ack.get("date")
    doc = await db.safety_assessments.find_one({"user_id": user_id}, {"_id": 0, "result.level": 1, "created_at": 1},
                                               sort=[("created_at", -1)]) or {}
    level = (doc.get("result") or {}).get("level")
    if isinstance(level, (int, float)) and level <= BLOCKED_LEVEL_CEILING:
        out["Saved safety assessment"] = doc.get("created_at")
    sj = await db.self_journeys.find_one({"user_id": user_id, "concern_at": {"$ne": None}}, {"_id": 0, "concern_at": 1})
    if sj:
        out["Self Journey safety check"] = sj["concern_at"]
    return out


async def lifted_by_admin(db: AsyncIOMotorDatabase, user_id: str, sources: Dict[str, Any]) -> bool:
    """An admin lifted this parent's flag after every flag they have now; a newer flag counts again."""
    lift = await db[LIFTS].find_one({"user_id": user_id}, {"_id": 0, "lifted_at": 1}, sort=[("lifted_at", -1)])
    at = _when((lift or {}).get("lifted_at"))
    if at is None:
        return False
    return all(_when(t) is None or _when(t) <= at for t in sources.values())


async def is_blocked(db: AsyncIOMotorDatabase, user_id: str) -> bool:
    level = await _latest_safety_level(db, user_id)
    if level is None or level > BLOCKED_LEVEL_CEILING:
        return False
    if await lifted_by_professional(db, user_id):
        return False
    return not await lifted_by_admin(db, user_id, await flag_sources(db, user_id))


async def require_ipv_clearance(db: AsyncIOMotorDatabase, user_id: str) -> None:
    if await is_blocked(db, user_id):
        raise IPVGateError()


async def ipv_gate_status(db: AsyncIOMotorDatabase, user_id: str) -> dict:
    if await is_blocked(db, user_id):
        return {"clear": False, "code": NOT_AVAILABLE_CODE, "message": NOT_AVAILABLE}
    return {"clear": True, "code": "ok"}
