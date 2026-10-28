"""In-app notifications: short messages for one parent, shown only inside the app (no email or push).

GET  /api/notifications/me        {items: [{id, message, link, created_at, read}], unread}  newest 20, own only
POST /api/notifications/me/read   marks every one of the caller's notifications read
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from auth import UserPublic, get_current_user, get_db

router = APIRouter(prefix="/notifications", tags=["notifications"])
COLL = "notifications"
NO_STORE = {"Cache-Control": "no-store"}
MAX_ITEMS = 20


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def ensure_indexes(db) -> None:
    await db[COLL].create_index([("user_id", 1), ("created_at", -1)])


async def notify_user(db, user_id: str, message: str, link: str = "") -> None:
    await db[COLL].insert_one({"id": uuid.uuid4().hex, "user_id": user_id, "message": message[:300], "link": link,
                               "created_at": _now(), "read_at": None})


@router.get("/me")
async def my_notifications(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    rows = await db[COLL].find({"user_id": current.user_id}, {"_id": 0}).sort("created_at", -1).to_list(MAX_ITEMS)
    items = [{"id": r["id"], "message": r["message"], "link": r.get("link") or "", "created_at": r["created_at"],
              "read": bool(r.get("read_at"))} for r in rows]
    unread = await db[COLL].count_documents({"user_id": current.user_id, "read_at": None})
    return JSONResponse({"items": items, "unread": unread}, headers=NO_STORE)


@router.post("/me/read")
async def mark_read(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    await db[COLL].update_many({"user_id": current.user_id, "read_at": None}, {"$set": {"read_at": _now()}})
    return JSONResponse({"unread": 0}, headers=NO_STORE)
