"""Self Journey Foundation Statement banner: the signed-in parent's own role label and statement progress.

GET /api/foundation-status/me   {label: mother|father|your, my_role, has_case, status: not_started|started|finished}
PUT /api/case-role/me           {role: mother|father|null} -> this parent's own role on their case
Only the caller's own statement and role are returned; the other parent's role is used only to fall back to "your".
"""
from __future__ import annotations

from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from auth import UserPublic, get_current_user, get_db
from case_safety import CASES
from foundation_builder_routes import statement_status

router = APIRouter(tags=["foundation-status"])
ROLES = ("mother", "father")
NO_STORE = {"Cache-Control": "no-store"}


class RoleBody(BaseModel):
    role: Optional[Literal["mother", "father"]] = None


def _linked(case: Dict[str, Any]) -> int:
    return sum(1 for p in case.get("parents") or [] if p.get("user_id"))


async def my_case(db, user_id: str) -> Optional[Dict[str, Any]]:
    """The parent's case, preferring one where both parents have joined, then the newest."""
    cur = db[CASES].find({"parents.user_id": user_id}, {"_id": 0, "case_id": 1, "parents": 1, "created_at": 1})
    cases = [c async for c in cur if c.get("case_id")]
    return max(cases, key=lambda c: (_linked(c), str(c.get("created_at") or "")), default=None)


def role_label(case: Optional[Dict[str, Any]], user_id: str) -> tuple[Optional[str], str]:
    parents = (case or {}).get("parents") or []
    mine = next((p.get("role") for p in parents if p.get("user_id") == user_id), None)
    others = {p.get("role") for p in parents if p.get("user_id") != user_id}
    return mine, mine if mine in ROLES and mine not in others else "your"


async def _status(db, user: UserPublic) -> JSONResponse:
    case = await my_case(db, user.user_id)
    mine, label = role_label(case, user.user_id)
    doc = await db.foundation_builder.find_one({"user_id": user.user_id}, {"_id": 0, "fields": 1, "finished_at": 1})
    body = {"label": label, "my_role": mine if mine in ROLES else None, "has_case": bool(case), "status": statement_status(doc)}
    return JSONResponse(body, headers=NO_STORE)


@router.get("/foundation-status/me")
async def foundation_status(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    return await _status(db, current)


@router.put("/case-role/me")
async def set_my_role(body: RoleBody, current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    case = await my_case(db, current.user_id)
    if not case:
        raise HTTPException(404, "You're not linked to a case yet.")
    await db[CASES].update_one(
        {"case_id": case["case_id"]}, {"$set": {"parents.$[me].role": body.role}},
        array_filters=[{"me.user_id": current.user_id}],
    )
    return await _status(db, current)
