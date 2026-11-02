"""Named safety reviewers: the only people who can open /admin/safety and its endpoints (clear holds, lift flags,
review safety checks, switches, support exports). Admins can see the list; only the owner (SAFETY_REVIEWER_OWNER)
can add or remove reviewers, and every change is logged. Stored in app_settings (key "safety_reviewers"); log in
safety_reviewers_log. No reviewers means nobody gets in; no owner set means nobody can change the list.
"""
import os
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Body, Depends, HTTPException

from analytics_routes import require_admin
from auth import UserPublic, get_current_user, get_db

COLL, LOG, KEY = "app_settings", "safety_reviewers_log", "safety_reviewers"
router = APIRouter(prefix="/admin/safety-reviewers", tags=["admin-safety"])


async def reviewer_emails(db) -> List[str]:
    doc = await db[COLL].find_one({"key": KEY}, {"_id": 0, "emails": 1}) or {}
    return [e.lower() for e in doc.get("emails") or []]


async def require_reviewer(user: UserPublic = Depends(get_current_user), db=Depends(get_db)) -> UserPublic:
    if user.is_guest or (user.email or "").lower() not in await reviewer_emails(db):
        raise HTTPException(status_code=403, detail="Safety reviewers only.")
    return user


def is_owner(user: UserPublic) -> bool:
    owner = (os.environ.get("SAFETY_REVIEWER_OWNER") or "").strip().lower()
    return bool(owner) and not user.is_guest and (user.email or "").lower() == owner


async def require_owner(user: UserPublic = Depends(require_admin)) -> UserPublic:
    if not is_owner(user):
        raise HTTPException(status_code=403, detail="Only the app owner can add or remove safety reviewers.")
    return user


async def _listing(db, user: UserPublic) -> Dict[str, Any]:
    emails = await reviewer_emails(db)
    owner = (os.environ.get("SAFETY_REVIEWER_OWNER") or "").strip().lower()
    users = {u["email"].lower(): u async for u in db.users.find({"email": {"$in": emails}, "is_guest": {"$ne": True}},
                                                                 {"_id": 0, "email": 1, "name": 1})}
    log = await db[LOG].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    return {"reviewers": [{"email": e, "name": (users.get(e) or {}).get("name"), "has_account": e in users,
                           "is_owner": e == owner} for e in emails],
            "log": log, "can_manage": is_owner(user)}


async def _change(db, email: str, add: bool, owner: UserPublic) -> Dict[str, Any]:
    if (email in await reviewer_emails(db)) == add:
        return await _listing(db, owner)  # already in that state: nothing changes, nothing logged
    now = datetime.now(timezone.utc).isoformat()
    op = {"$addToSet": {"emails": email}} if add else {"$pull": {"emails": email}}
    await db[COLL].update_one({"key": KEY}, {**op, "$set": {"updated_at": now}}, upsert=True)
    await db[LOG].insert_one({"at": now, "by": owner.email, "action": "added" if add else "removed", "email": email})
    return await _listing(db, owner)


@router.get("")
async def list_reviewers(admin: UserPublic = Depends(require_admin), db=Depends(get_db)):
    return await _listing(db, admin)


@router.post("")
async def add_reviewer(body: Dict[str, Any] = Body(...), owner: UserPublic = Depends(require_owner), db=Depends(get_db)):
    email = str(body.get("email") or "").strip().lower()
    if "@" not in email or len(email) > 254:
        raise HTTPException(400, "Please enter a valid email address.")
    return await _change(db, email, True, owner)


@router.delete("/{email}")
async def remove_reviewer(email: str, owner: UserPublic = Depends(require_owner), db=Depends(get_db)):
    # Takes the email off the list only; their past decisions stay in every log.
    return await _change(db, email.strip().lower(), False, owner)
