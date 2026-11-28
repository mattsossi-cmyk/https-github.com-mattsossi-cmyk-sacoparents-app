"""Connects foundation_routes.py (Foundation Statements + Co-Parenting Agreement) to this app.

- A parent is the signed-in user on their joint case: family_id = the case_id both co-parents share, role = their own
  role on that case. No role, or both parents with the same role -> not set up (foundation_routes answers 403).
- notify_coparent -> an in-app notification for the other parent on the case.
- gate: a safety hold pauses the agreement for both parents with the same neutral message (never who or why), and an
  agreement can start (or be signed) only when both parents finished the safety check and the Self Journey.
  Hold = either parent's safety screening flagged family violence (the saved quick check or a saved safety assessment,
  see _flagged_since), or SA CoParents Align's case settings: the separate parallel-parenting path, or restricted.

GET /api/coparenting-agreement/readiness
  {state: "hold"} or {state: ready|waiting|not_ready|not_set_up, safetyCheck, mySelfJourney, coParentLinked,
   coParentSelfJourney, mySigned, hasAgreement}

A safety-flag hold is permanent for the self-guided path: it is saved for the case (never who flagged), so retaking the
safety check or anything the other parent does can't clear it. Only an admin can, and that is logged:
GET  /api/coparenting-agreement/holds                    admin: active holds (case ids and dates only)
POST /api/coparenting-agreement/holds/{case_id}/clear    admin: {reason}; a newer flag holds the case again
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import JSONResponse
from pymongo.errors import DuplicateKeyError

import agreement_logic as logic
from auth import UserPublic, get_current_user, get_db
from analytics_routes import require_admin  # noqa: F401
from safety_reviewers import require_reviewer
from case_safety import CASES, as_utc, case_ids_for, resolved_for_case
from foundation_routes import Parent
from foundation_status_routes import my_case, role_label
from journey_summary_routes import CELEBRATIONS
from notifications import notify_user
from safety_gate import BLOCKED_LEVEL_CEILING, LIFTS

router = APIRouter(prefix="/coparenting-agreement", tags=["coparenting-agreement"])
NO_STORE = {"Cache-Control": "no-store"}
AGREEMENT_LINK = "/coparenting-agreement"
HOLD_MESSAGE = "This case can't continue in the self-guided path."
NOT_READY = "Finish the safety check and your Self Journey before the agreement can go ahead."
HOLDS, HOLD_LOG = "agreement_holds", "agreement_hold_log"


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


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _utc(v: Any) -> Optional[datetime]:
    try:
        d = as_utc(v)
    except (TypeError, ValueError):
        return None
    return d if isinstance(d, datetime) else None


async def _flagged_since(db, user_id: Optional[str], after: Optional[str]) -> bool:
    """A flag on this parent's safety check (quick check or saved assessment), newer than `after` if given."""
    if not user_id:
        return False
    since = _utc(after) if after else None
    # Flags an admin has already lifted don't hold a case; only a newer one does.
    lift = await db[LIFTS].find_one({"user_id": user_id}, {"_id": 0, "lifted_at": 1}, sort=[("lifted_at", -1)])
    lifted_at = _utc((lift or {}).get("lifted_at"))
    if lifted_at and (since is None or lifted_at > since):
        since = lifted_at
    ps = await db.portal_state.find_one({"user_id": user_id}, {"_id": 0, "safety_ack": 1}) or {}
    ack = ps.get("safety_ack") or {}
    if ack.get("flagged"):
        when = _utc(ack.get("date"))
        # A missing or unreadable date counts (fail closed).
        if since is None or when is None or when > since:
            return True
    sj = await db.self_journeys.find_one({"user_id": user_id}, {"_id": 0, "concern_at": 1}) or {}
    if sj.get("concern_at"):
        when = _utc(sj["concern_at"])
        if since is None or when is None or when > since:
            return True
    q: Dict[str, Any] = {"user_id": user_id, "result.level": {"$lte": BLOCKED_LEVEL_CEILING}}
    latest = await db.safety_assessments.find_one(q, {"_id": 0, "created_at": 1}, sort=[("created_at", -1)])
    if not latest:
        return False
    if since is None:
        return True
    # A row without created_at is not counted after a clear: rows never change, so it would re-hold the case forever.
    made = _utc(latest.get("created_at"))
    return bool(made and made > since)


async def ensure_hold_indexes(db) -> None:
    await db[HOLDS].create_index("case_id", unique=True, name="agreement_holds_case_id_unique")


async def latch_hold(db, case_id: str) -> None:
    """Turn the hold on for this case; only the call that actually turns it on writes the "held" log entry."""
    try:
        r = await db[HOLDS].update_one({"case_id": case_id, "active": {"$ne": True}},
                                       {"$set": {"case_id": case_id, "active": True, "held_at": _now()}}, upsert=True)
    except DuplicateKeyError:
        return
    if r.modified_count or r.upserted_id:
        await db[HOLD_LOG].insert_one({"case_id": case_id, "action": "held", "at": _now()})


async def latch_holds_for(db, user_id: str) -> None:
    """Called when a parent's safety check is saved as flagged: holds every case they're on, straight away."""
    for case_id in await case_ids_for(db, user_id):
        await latch_hold(db, case_id)


async def safety_hold(db, case_id: str, user_ids: List[Optional[str]]) -> bool:
    """Saved once either parent flags; stays until an admin clears it (then only a newer flag holds it again)."""
    hold = await db[HOLDS].find_one({"case_id": case_id}, {"_id": 0, "active": 1, "cleared_at": 1})
    if hold and hold.get("active"):
        return True
    after = (hold or {}).get("cleared_at")
    if not any([await _flagged_since(db, u, after) for u in user_ids]):
        return False
    await latch_hold(db, case_id)
    return True


async def readiness(db, parent: Parent) -> Dict[str, Any]:
    case = await db[CASES].find_one({"case_id": parent.family_id}, {"_id": 0, "parents": 1}) or {}
    other = next((p.get("user_id") for p in case.get("parents") or []
                  if p.get("user_id") and p.get("user_id") != parent.user_id), None)
    res = await resolved_for_case(db, parent.family_id, "user", parent.user_id)
    if (await safety_hold(db, parent.family_id, [parent.user_id, other])
            or res["referral"] == "parallel_parenting" or res["mode"] == "restricted"):
        return {"state": "hold"}
    safety, mine = res["setup_complete"], await _celebrated(db, parent.user_id)
    # The first parent can start; the co-parent adds their proposals whenever they're ready.
    state = "ready" if (safety and mine) else "not_ready"
    return {"state": state, "safetyCheck": safety, "mySelfJourney": mine, "coParentLinked": bool(other)}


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
        # Only what the co-parent chose to share is told; never whether they started or signed their private statement.
        stmt = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1}) or {}
        shares = {s["role"] async for s in db.foundation_shares.find({"family_id": parent.family_id}, {"_id": 0, "role": 1})}
        other = "father" if parent.role == "mother" else "mother"
        body["mySigned"] = logic.is_signed(stmt.get("data") or {})
        body["myShared"], body["coParentShared"] = parent.role in shares, other in shares
        agr = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0, "state": 1})
        body["hasAgreement"] = bool(agr)
        st = logic.normalized(agr["state"]) if agr else None
        body["step"] = logic.readiness_step(body["mySigned"], body["myShared"], st)
        body["agreementStatus"] = st["status"] if st else None
        body["needsResponse"] = logic.needs_response(st, parent.role) if st else 0
        if st:
            body["openTopics"] = logic.open_topics(st)
            body["agreementSigned"] = bool(st.get("original"))
    return JSONResponse(body, headers=NO_STORE)


@router.get("/holds")
async def list_holds(_admin: UserPublic = Depends(require_reviewer), db=Depends(get_db)):
    rows = await db[HOLDS].find({"active": True}, {"_id": 0, "case_id": 1, "held_at": 1}).to_list(501)
    return JSONResponse({"holds": rows[:500], "truncated": len(rows) > 500}, headers=NO_STORE)


@router.post("/holds/{case_id}/clear")
async def clear_hold(case_id: str, body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_reviewer),
                     db=Depends(get_db)):
    reason = str(body.get("reason") or "").strip()[:500]
    if len(reason) < 5:
        raise HTTPException(400, "Please give a short reason for clearing this hold.")
    res = await db[HOLDS].update_one({"case_id": case_id, "active": True},
                                     {"$set": {"active": False, "cleared_at": _now(), "cleared_by": admin.user_id}})
    if not res.matched_count:
        raise HTTPException(404, "There's no active hold for that case.")
    await db[HOLD_LOG].insert_one({"case_id": case_id, "action": "cleared", "by": admin.user_id, "reason": reason, "at": _now()})
    return JSONResponse({"cleared": True}, headers=NO_STORE)
