"""My Co-Parenting Level: the signed-in parent's own Co-Parenting Assessment ratings over time, plus journey steps.

Read-only and owner-only: there is no user id in the address, so one parent can never ask for another's.
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorDatabase

from auth import UserPublic, get_current_user, get_db
from court_checklist import _requested_shape, build_checklist
from cp_report_history import HISTORY_COLLECTION
from journey_summary_routes import STEP_TITLES, _missing_steps
from self_journey import COLL as SELF_JOURNEYS

router = APIRouter(prefix="/coparenting-level", tags=["coparenting-level"])

# The Co-Parenting Assessment's own overall ratings (coparenting_scoring._overall_rating), lowest first.
# Anything else in the history (the 40-question Preview Profile uses a different scale) is left out.
LEVELS = ["Early Progress", "Building Progress", "Excellent Progress"]


@router.get("/me")
async def my_level(
    user: UserPublic = Depends(get_current_user),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> Dict[str, Any]:
    if user.is_guest:
        raise HTTPException(status_code=403, detail="Sign in to see your co-parenting level.")
    uid = user.user_id
    doc = await db[HISTORY_COLLECTION].find_one(
        {"_id": uid}, {"snapshots.submitted_at": 1, "snapshots.overall_rating": 1}
    ) or {}
    history = sorted(
        ({"date": s["submitted_at"], "level": s.get("overall_rating")}
         for s in doc.get("snapshots") or [] if s.get("submitted_at") and s.get("overall_rating") in LEVELS),
        key=lambda row: row["date"], reverse=True,
    )
    journey = await db[SELF_JOURNEYS].find_one({"user_id": uid}, {"_id": 0, "state.max": 1}) or {}
    portal = await db.portal_state.find_one({"user_id": uid}, {"_id": 0, "court_key": 1}) or {}
    court = None
    if (portal.get("court_key") or "").strip() or user.journey_path == "court_ordered":
        asked = _requested_shape(await db.court_requested.find_one({"user_id": uid}, {"_id": 0}) or {})["keys"]
        # The safety step stays off this screen.
        court = [{"label": i["label"], "status": i["status"]}
                 for i in (await build_checklist(db, user, asked))["items"] if i["key"] != "family_checkin"]
    missing = await _missing_steps(db, uid)
    return {
        "levels": LEVELS,
        "history": history,
        "self_journey_reached": int((journey.get("state") or {}).get("max") or 0),
        "court": court,
        "tools": [{"label": title, "done": title not in missing} for title in STEP_TITLES],
    }
