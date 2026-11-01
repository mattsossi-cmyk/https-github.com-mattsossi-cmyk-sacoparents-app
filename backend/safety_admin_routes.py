"""Admin-only data for /admin/safety: active Safety Holds, parents on the safety pathway, and the action log.

Clearing a hold uses POST /api/coparenting-agreement/holds/{case_id}/clear (reason required, logged).
Lifting a flag needs a reason, is logged in safety_flag_lifts, and resets that parent's Self Journey safety result
so a new concern counts again. Parents are never told; nothing here reaches exports, notifications or integrations.
"""
from typing import Any, Dict, Iterable

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from analytics_routes import require_admin
from auth import UserPublic, get_db
from case_safety import CASES, case_ids_for
from foundation_hookup import HOLD_LOG, HOLDS, _now
from safety_gate import BLOCKED_LEVEL_CEILING, LIFTS, flag_sources, lifted_by_admin, lifted_by_professional
from self_assessment_reminders import is_safety_flagged

router = APIRouter(prefix="/admin/safety", tags=["admin-safety"])
NO_STORE = {"Cache-Control": "no-store"}
CAP = 500


async def _people(db, ids: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    ids = [i for i in set(ids) if i]
    rows = await db.users.find({"user_id": {"$in": ids}}, {"_id": 0, "user_id": 1, "name": 1, "email": 1}).to_list(len(ids) + 1)
    return {r["user_id"]: r for r in rows}


async def _holds(db):
    holds = await db[HOLDS].find({"active": True}, {"_id": 0, "case_id": 1, "held_at": 1}).sort("held_at", -1).to_list(CAP)
    cases = {c["case_id"]: c async for c in db[CASES].find({"case_id": {"$in": [h["case_id"] for h in holds]}},
                                                         {"_id": 0, "case_id": 1, "parents.name": 1, "parents.user_id": 1})}
    names = await _people(db, [p.get("user_id") for c in cases.values() for p in c.get("parents") or []])
    for h in holds:
        h["parents"] = [(names.get(p.get("user_id")) or {}).get("name") or p.get("name") or "Parent"
                        for p in (cases.get(h["case_id"]) or {}).get("parents") or []]
    return holds


async def _flagged(db, held_ids):
    ids = set(await db.self_journeys.distinct("user_id", {"concern_at": {"$ne": None}}))
    ids |= set(await db.portal_state.distinct("user_id", {"safety_ack.flagged": True}))
    ids |= set(await db.safety_assessments.distinct("user_id", {"result.level": {"$lte": BLOCKED_LEVEL_CEILING}}))
    ids.discard(None)
    # Demo (guest) sessions are left out: they can't take the check or join a case's agreement.
    people = {u["user_id"]: u async for u in db.users.find({"user_id": {"$in": list(ids)}, "is_guest": {"$ne": True}},
                                                           {"_id": 0, "user_id": 1, "name": 1, "email": 1})}
    out = []
    for uid in sorted(people)[:CAP]:
        src = await flag_sources(db, uid)
        if not src or await lifted_by_professional(db, uid) or await lifted_by_admin(db, uid, src):
            continue
        p = people[uid]
        out.append({"user_id": uid, "name": p.get("name"), "email": p.get("email"), "sources": sorted(src),
                    "since": max((str(v) for v in src.values() if v), default=None),
                    "on_hold": bool(set(await case_ids_for(db, uid)) & held_ids)})
    return sorted(out, key=lambda r: r["since"] or "", reverse=True), len(people) > CAP


async def _log(db):
    holds = await db[HOLD_LOG].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    lifts = await db[LIFTS].find({}, {"_id": 0}).sort("lifted_at", -1).to_list(30)
    who = await _people(db, [r.get("by") for r in holds + lifts] + [r.get("user_id") for r in lifts])
    email = lambda uid: (who.get(uid) or {}).get("email") or uid  # noqa: E731
    rows = [{"at": r.get("at"), "action": "Hold placed" if r.get("action") == "held" else "Hold cleared",
             "target": f"Case {r.get('case_id')}", "by": email(r["by"]) if r.get("by") else "Automatic",
             "reason": r.get("reason")} for r in holds]
    rows += [{"at": r.get("lifted_at"), "action": "Flag lifted", "target": (who.get(r.get("user_id")) or {}).get("name") or r.get("user_id"),
              "by": email(r.get("by")), "reason": r.get("reason")} for r in lifts]
    return sorted(rows, key=lambda r: str(r["at"] or ""), reverse=True)[:30]


@router.get("/overview")
async def overview(_admin: UserPublic = Depends(require_admin), db=Depends(get_db)):
    holds = await _holds(db)
    flagged, truncated = await _flagged(db, {h["case_id"] for h in holds})
    body = {"holds": holds, "flagged": flagged, "flagged_truncated": truncated, "log": await _log(db)}
    return JSONResponse(jsonable_encoder(body), headers=NO_STORE)


@router.post("/flags/{user_id}/lift")
async def lift_flag(user_id: str, body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_admin),
                    db=Depends(get_db)):
    reason = str(body.get("reason") or "").strip()[:500]
    if len(reason) < 5:
        raise HTTPException(400, "Please give a short reason for lifting this flag.")
    if not await is_safety_flagged(db, user_id):
        raise HTTPException(404, "This parent isn't on the safety pathway.")
    await db[LIFTS].insert_one({"user_id": user_id, "lifted_at": _now(), "by": admin.user_id, "reason": reason})
    # Their Self Journey asks for the safety check again, so a new concern is a new flag.
    await db.self_journeys.update_one({"user_id": user_id, "state.safety": "concern"}, {"$set": {"state.safety": "none"}})
    return JSONResponse({"lifted": True}, headers=NO_STORE)
