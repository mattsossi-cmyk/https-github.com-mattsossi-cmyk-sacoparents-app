"""Connects foundation_routes.py (Foundation Statements + Co-Parenting Agreement) to this app.

- A parent is the signed-in user on their joint case: family_id = the case_id both co-parents share, role = their own
  role on that case. No role, or both parents with the same role -> not set up (foundation_routes answers 403).
- notify_coparent -> an in-app notification for the other parent on the case.
- gate: a safety hold pauses the agreement for both parents with the same neutral message (never who or why), and an
  agreement can start (or be signed) only when both parents finished the safety check and the Self Journey.
  Hold = either parent's safety screening flagged family violence (self_assessment_reminders.is_safety_flagged, unless
  a professional lifted it), or SACOparentsAlign's case settings: the separate parallel-parenting path, or restricted.

GET /api/coparenting-agreement/readiness
  {state: "hold"} or {state: ready|waiting|not_ready|not_set_up, safetyCheck, mySelfJourney, coParentLinked,
   coParentSelfJourney, mySigned, hasAgreement}
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

import agreement_logic as logic
from auth import UserPublic, get_current_user, get_db
from case_safety import CASES, resolved_for_case
from foundation_routes import Parent
from foundation_status_routes import my_case, role_label
from journey_summary_routes import CELEBRATIONS
from notifications import notify_user
from self_assessment_reminders import is_safety_flagged

router = APIRouter(prefix="/coparenting-agreement", tags=["coparenting-agreement"])
NO_STORE = {"Cache-Control": "no-store"}
AGREEMENT_LINK = "/coparenting-agreement"
HOLD_MESSAGE = "This case can't continue in the self-guided path."
NOT_READY = "Both parents need to finish the safety check and the Self Journey before the agreement can go ahead."


async def foundation_user(current: UserPublic = Depends(get_current_user), db=Depends(get_db)) -> Dict[str, Any]:
    case = await my_case(db, current.user_id)
    _, label = role_label(case, current.user_id)
    return {"id": current.user_id, "parent_role": label if label in logic.ROLES else "",
            "family_id": (case or {}).get("case_id") or "", "full_name": current.name or ""}


def to_parent(user: Dict[str, Any]) -> Parent:
    return Parent(user_id=user["id"], role=user["parent_role"], family_id=user["family_id"],
                  name=user.get("full_name", ""))


def make_notifier(db):
    async def notify_coparent(family_id: str, to_role: str, message: str) -> None:
        case = await db[CASES].find_one({"case_id": family_id}, {"_id": 0, "parents": 1})
        for p in (case or {}).get("parents") or []:
            if p.get("role") == to_role and p.get("user_id"):
                await notify_user(db, p["user_id"], message, AGREEMENT_LINK)
    return notify_coparent


async def _celebrated(db, user_id) -> bool:
    return bool(user_id and await db[CELEBRATIONS].find_one({"user_id": user_id}, {"_id": 1}))


async def readiness(db, parent: Parent) -> Dict[str, Any]:
    case = await db[CASES].find_one({"case_id": parent.family_id}, {"_id": 0, "parents": 1}) or {}
    other = next((p.get("user_id") for p in case.get("parents") or []
                  if p.get("user_id") and p.get("user_id") != parent.user_id), None)
    res = await resolved_for_case(db, parent.family_id, "user", parent.user_id)
    if (res["referral"] == "parallel_parenting" or res["mode"] == "restricted"
            or await is_safety_flagged(db, parent.user_id) or (other and await is_safety_flagged(db, other))):
        return {"state": "hold"}
    safety, mine, theirs = res["setup_complete"], await _celebrated(db, parent.user_id), await _celebrated(db, other)
    state = "ready" if (safety and mine and theirs) else "waiting" if mine else "not_ready"
    return {"state": state, "safetyCheck": safety, "mySelfJourney": mine, "coParentLinked": bool(other),
            "coParentSelfJourney": theirs}


def make_gate(db):
    async def gate(parent: Parent, need: str) -> None:
        r = await readiness(db, parent)
        if r["state"] == "hold":
            raise HTTPException(403, HOLD_MESSAGE)
        if need == "start" and r["state"] != "ready":
            raise HTTPException(409, NOT_READY)
    return gate


@router.get("/readiness")
async def agreement_readiness(user: Dict[str, Any] = Depends(foundation_user), db=Depends(get_db)):
    parent = to_parent(user)
    if parent.role not in logic.ROLES or not parent.family_id:
        return JSONResponse({"state": "not_set_up"}, headers=NO_STORE)
    body = await readiness(db, parent)
    if body["state"] != "hold":
        stmt = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1}) or {}
        body["mySigned"] = logic.is_signed(stmt.get("data") or {})
        body["hasAgreement"] = bool(await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 1}))
    return JSONResponse(body, headers=NO_STORE)
