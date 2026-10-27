"""Share a finished Foundation Statement with SACOparentsAlign: only when the parent taps "Share with Align".

GET  /api/foundation-share/align   {can_share, sending_on, shared_at, who_sees}
POST /api/foundation-share/align   sends this parent's own finished statement once; 409 while sending is switched off

Sending is OFF unless all of: WEBHOOKS_ENABLED=true, ALIGN_CASE_UPDATE_ENABLED=true, ALIGN_CASE_UPDATE_URL and
ALIGN_CASE_UPDATE_KEY set, and Align's confirmed request body filled in below (CONFIRMED_BODY). Never logs content.
"""
from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from auth import UserPublic, get_current_user, get_db
from foundation_builder_routes import statement_status
from foundation_status_routes import my_case
from webhook_switch import webhooks_on

log = logging.getLogger(__name__)
router = APIRouter(tags=["integrations"])
_COLL = "foundation_align_shares"
NO_STORE = {"Cache-Control": "no-store"}
WHO_SEES = "Your assigned professional on SA CoParents Align, and Align administrators only when needed, will see it."
OFF = "Sharing with Align is switched off right now. Nothing was sent."
# Align's confirmed case-update body is not in this app yet. Until it is added here, sending stays off.
CONFIRMED_BODY: Optional[Dict[str, str]] = None


def case_update_body(case_id: str, user_id: str, fields: Dict[str, str], finished_at: str) -> Dict[str, Any]:
    if not CONFIRMED_BODY:
        raise RuntimeError("Align's confirmed case-update body has not been added.")
    values = {"case_id": case_id, "parent_user_id": user_id, "foundation_statement": fields, "finished_at": finished_at}
    return {align_key: values[ours] for align_key, ours in CONFIRMED_BODY.items()}


def sending_on() -> bool:
    return (webhooks_on() and os.environ.get("ALIGN_CASE_UPDATE_ENABLED") == "true" and bool(CONFIRMED_BODY)
            and bool(os.environ.get("ALIGN_CASE_UPDATE_URL")) and bool(os.environ.get("ALIGN_CASE_UPDATE_KEY")))


async def _state(db, user_id: str) -> Dict[str, Any]:
    doc = await db.foundation_builder.find_one({"user_id": user_id}, {"_id": 0, "user_id": 0}) or {}
    case = await my_case(db, user_id)
    shared = await db[_COLL].find_one({"user_id": user_id}, {"_id": 0, "shared_at": 1}) or {}
    return {"doc": doc, "case": case, "shared_at": shared.get("shared_at"),
            "can_share": statement_status(doc) == "finished" and bool(case)}


@router.get("/foundation-share/align")
async def share_status(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    s = await _state(db, current.user_id)
    body = {"can_share": s["can_share"], "sending_on": sending_on(), "shared_at": s["shared_at"], "who_sees": WHO_SEES}
    return JSONResponse(body, headers=NO_STORE)


@router.post("/foundation-share/align")
async def share_with_align(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    s = await _state(db, current.user_id)
    if not s["can_share"]:
        raise HTTPException(400, "Mark your Foundation Statement as finished first.")
    if not sending_on():
        raise HTTPException(409, OFF)
    body = case_update_body(s["case"]["case_id"], current.user_id, s["doc"].get("fields") or {}, s["doc"]["finished_at"])
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(os.environ["ALIGN_CASE_UPDATE_URL"], json=body,
                                  headers={"Authorization": f"Bearer {os.environ['ALIGN_CASE_UPDATE_KEY']}"})
        r.raise_for_status()
    except httpx.HTTPError as exc:
        log.warning("Foundation Statement share to Align failed: %s", type(exc).__name__)
        raise HTTPException(502, "Align couldn't be reached. Nothing was shared. Please try again later.")
    at = datetime.now(timezone.utc).isoformat()
    await db[_COLL].update_one({"user_id": current.user_id}, {"$set": {"shared_at": at, "case_id": s["case"]["case_id"]}},
                               upsert=True)
    return JSONResponse({"shared_at": at}, headers=NO_STORE)
