"""The "How it works" video on the parent home: a "Watched" tick saved on the parent's account, and a one-tap in-app
notice that sends the video to the co-parent on their case. Sending is off while the case is on Safety Hold (the same
neutral answer for both parents, never who or why); a parent without a case is treated as on hold if their own safety
check flagged.

GET  /api/how-it-works/me        {watched_at, sent_at, coparent_linked, can_send, coparent_watched, coparent_sent,
                                  position}
POST /api/how-it-works/watched   saves the first finish; tells a co-parent who sent it (in-app notice)
POST /api/how-it-works/position  {seconds} where the parent stopped (0 when finished), offered back as Resume
POST /api/how-it-works/send      in-app notice to the co-parent (once a day); 403 on hold, 409 when not connected
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from auth import UserPublic, get_current_user, get_db
from foundation_hookup import _flagged_since, foundation_user, readiness, to_parent
from foundation_status_routes import my_case
from notifications import notify_user

router = APIRouter(prefix="/how-it-works", tags=["how-it-works"])
COLL = "how_it_works"
NO_STORE = {"Cache-Control": "no-store"}
WATCH_LINK = "/how-it-works"
NOTICE = "Your co-parent sent you the SA CoParents \u201cHow it works\u201d video. Tap to watch."
WATCHED_NOTICE = "Your co-parent watched the \u201cHow it works\u201d video you sent."
HOLD = "Sending isn't available right now."


class SpotIn(BaseModel):
    seconds: float = Field(ge=0, le=600)


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def ensure_indexes(db) -> None:
    await db[COLL].create_index("user_id", unique=True, name="how_it_works_user_unique")


async def _pair(db, user: UserPublic) -> Tuple[Optional[str], bool]:
    """(co-parent user_id or None, on hold)."""
    case = await my_case(db, user.user_id)
    if not case:
        return None, await _flagged_since(db, user.user_id, None)
    other = next((p.get("user_id") for p in case.get("parents") or []
                  if p.get("user_id") and p.get("user_id") != user.user_id), None)
    parent = to_parent(await foundation_user(user, db))
    return other, (await readiness(db, parent))["state"] == "hold"


async def _mine(db, user_id: str) -> Dict[str, Any]:
    return await db[COLL].find_one({"user_id": user_id}, {"_id": 0, "watched_at": 1, "sent_at": 1, "position": 1}) or {}


@router.get("/me")
async def me(user: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    doc = await _mine(db, user.user_id)
    other, hold = await _pair(db, user)
    theirs = {} if hold or not other else await _mine(db, other)
    return JSONResponse({"watched_at": doc.get("watched_at"), "sent_at": None if hold else doc.get("sent_at"),
                         "coparent_linked": bool(other) and not hold, "can_send": not hold,
                         "coparent_watched": bool(not hold and doc.get("sent_at") and theirs.get("watched_at")),
                         "coparent_sent": bool(theirs.get("sent_at")), "position": doc.get("position") or 0},
                        headers=NO_STORE)


@router.post("/watched")
async def watched(user: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    when = _now().isoformat()
    try:  # only the first finish is saved (and tells a co-parent who sent it)
        await db[COLL].update_one({"user_id": user.user_id, "watched_at": None}, {"$set": {"watched_at": when}},
                                  upsert=True)
    except DuplicateKeyError:
        return {"watched_at": (await _mine(db, user.user_id)).get("watched_at")}
    other, hold = await _pair(db, user)
    if other and not hold and (await _mine(db, other)).get("sent_at"):
        await notify_user(db, other, WATCHED_NOTICE, "/dashboard")
    return {"watched_at": when}


@router.post("/position")
async def position(body: SpotIn, user: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    """Where the parent stopped (0 = start / finished), so any device can offer Resume."""
    spot = round(body.seconds, 1)
    await db[COLL].update_one({"user_id": user.user_id}, {"$set": {"position": spot}}, upsert=True)
    return {"position": spot}


@router.post("/send")
async def send(user: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    other, hold = await _pair(db, user)
    if hold:
        raise HTTPException(403, HOLD)
    if not other:
        raise HTTPException(409, "Connect with your co-parent in the app first.")
    when, cutoff = _now().isoformat(), (_now() - timedelta(days=1)).isoformat()
    try:  # claims today's send in one step, so two quick taps can't both send
        await db[COLL].update_one({"user_id": user.user_id, "$or": [{"sent_at": None}, {"sent_at": {"$lt": cutoff}}]},
                                  {"$set": {"sent_at": when}}, upsert=True)
    except DuplicateKeyError:
        raise HTTPException(429, "Already sent today. You can send it again tomorrow.") from None
    await notify_user(db, other, NOTICE, WATCH_LINK)
    return {"sent_at": when}
