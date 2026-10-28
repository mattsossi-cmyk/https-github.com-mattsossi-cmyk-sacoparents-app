"""Share with Align for the Mother's and Father's Foundation Statement: only the proposals a parent can share
(agreement_logic.SHARED_FIELDS), never the private parts. Uses the parent's own Align invitation code and the same
switch and contract as foundation_align_share.py (nothing is sent while ALIGN_CASE_UPDATE_ENABLED keeps it off).

GET  /api/foundation-statement/align   {signed, sendingOn, hasToken, sharedAt, whoSees, answersToShare}
POST /api/foundation-statement/align   one case-update for this parent, once their statement is signed
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

import agreement_logic as logic
from auth import UserPublic, get_current_user, get_db
from foundation_align_share import MAX_CONTENT, TITLES, WHO_SEES, _COLL, deliver, sending_on, wrap_body
from foundation_pdf import LAYOUT
from foundation_status_routes import my_case, role_label

router = APIRouter(prefix="/foundation-statement", tags=["integrations"])
NO_STORE = {"Cache-Control": "no-store"}
SOURCE = "statement"


async def _parent(db, current: UserPublic) -> Tuple[Dict[str, Any], str, Dict[str, Any]]:
    case = await my_case(db, current.user_id)
    _, role = role_label(case, current.user_id)
    if not case or role not in logic.ROLES:
        raise HTTPException(403, "Your account isn't set up as a Mother or Father in a family yet.")
    doc = await db.foundation_statements.find_one({"user_id": current.user_id}, {"_id": 0, "data": 1}) or {}
    return case, role, doc.get("data") or {}


def proposals(role: str, data: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Readable text and the raw answers of the shareable proposals only."""
    answers = {k: v for k, v in logic.shared_subset(data).items() if not logic._is_empty(v)}
    lines = [TITLES[role], "Proposals for a Co-Parenting Agreement (the rest of the statement stays private)."]
    for sec in LAYOUT[role]:
        rows = []
        for f in sec["fields"]:
            v = answers.get(f.get("name"))
            if v is None:
                continue
            if f["type"] == "check":
                rows.append(f"- {f['label']}")
            elif f["type"] == "radio":
                rows.append(f"- {f['label']}: {f['options'].get(str(v), v)}")
            else:
                rows.append(f"- {f['label']}: {v} {f.get('unit') or ''}".rstrip())
        if rows:
            lines += ["", sec["title"]] + rows
    return "\n".join(lines)[:MAX_CONTENT], answers


@router.get("/align")
async def align_status(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    _, role, data = await _parent(db, current)
    share = await db[_COLL].find_one({"user_id": current.user_id}, {"_id": 0, "shared_at": 1, "shared_from": 1, "align_token_enc": 1}) or {}
    return JSONResponse({
        "signed": logic.is_signed(data), "sendingOn": sending_on(current.email), "hasToken": bool(share.get("align_token_enc")),
        "sharedAt": share.get("shared_at") if share.get("shared_from") == SOURCE else None,
        "whoSees": WHO_SEES, "answersToShare": len(proposals(role, data)[1]),
    }, headers=NO_STORE)


@router.post("/align")
async def share_with_align(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    case, role, data = await _parent(db, current)
    if not logic.is_signed(data):
        raise HTTPException(400, "Please sign your Foundation Statement first.")
    share = await db[_COLL].find_one({"user_id": current.user_id}, {"_id": 0}) or {}
    content, answers = proposals(role, data)
    at = await deliver(db, current, case, share, SOURCE,
                       lambda token, _label, test: wrap_body(token, TITLES[role], content, answers, data["signed_at"], test))
    return JSONResponse({"sharedAt": at}, headers=NO_STORE)
