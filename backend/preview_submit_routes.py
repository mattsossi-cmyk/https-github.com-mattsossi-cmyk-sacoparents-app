"""Send button for the preview API, for the two test parents only. Sends only the proposals the parent chose to share
(agreement_logic.SHARED_FIELDS), never the private parts of the statement. Nothing about the content is logged.

GET  /api/preview-submit/me   {available: false} or {available, configured, role, signed, sentAt, preview}
POST /api/preview-submit/me   sends this parent's shared proposals once their statement is signed
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

import agreement_logic as logic
from auth import UserPublic, get_current_user, get_db
from foundation_status_routes import my_case, role_label
from preview_submit import CASE_ID, configured, submit_statement

router = APIRouter(prefix="/preview-submit", tags=["preview-submit"])
TEST_PARENTS = {"parent1@test.com": "mother", "parent2@test.com": "father"}
LOG = "preview_submissions"
NO_STORE = {"Cache-Control": "no-store"}


async def _test_role(db, user: UserPublic) -> Optional[str]:
    want = TEST_PARENTS.get((user.email or "").lower())
    if not want:
        return None
    _, label = role_label(await my_case(db, user.user_id), user.user_id)
    return want if label == want else None


async def _data(db, user_id: str) -> Dict[str, Any]:
    doc = await db.foundation_statements.find_one({"user_id": user_id}, {"_id": 0, "data": 1}) or {}
    return doc.get("data") or {}


def proposals(data: Dict[str, Any]) -> Dict[str, Any]:
    return {"kind": "proposals", "signed_at": data.get("signed_at") or None, "answers": logic.shared_subset(data)}


@router.get("/me")
async def preview(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    role = await _test_role(db, current)
    if not role:
        return JSONResponse({"available": False}, headers=NO_STORE)
    data = await _data(db, current.user_id)
    last = await db[LOG].find_one({"user_id": current.user_id, "ok": True}, {"_id": 0, "at": 1}, sort=[("at", -1)])
    body = {"available": True, "configured": configured(), "role": role, "signed": logic.is_signed(data),
            "sentAt": (last or {}).get("at"), "preview": {"case": CASE_ID, "parent": role, "statement": proposals(data)}}
    return JSONResponse(body, headers=NO_STORE)


@router.post("/me")
async def send(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    role = await _test_role(db, current)
    if not role:
        raise HTTPException(403, "Sending to the preview is only for the test parents.")
    if not configured():
        raise HTTPException(503, "Sending to the preview isn't set up yet.")
    data = await _data(db, current.user_id)
    if not logic.is_signed(data):
        raise HTTPException(400, "Please sign your Foundation Statement first.")
    try:
        res = await submit_statement(role, proposals(data))
    except httpx.HTTPError:
        raise HTTPException(502, "Couldn't reach the preview. Please try again.")
    at = datetime.now(timezone.utc).isoformat()
    await db[LOG].insert_one({"user_id": current.user_id, "role": role, "at": at, "ok": res["ok"],
                              "format": res["format"], "statuses": [a["status"] for a in res["attempts"]]})
    if not res["ok"]:
        raise HTTPException(502, f"The preview didn't accept it (status {res['attempts'][-1]['status']}).")
    return JSONResponse({"ok": True, "sentAt": at}, headers=NO_STORE)
