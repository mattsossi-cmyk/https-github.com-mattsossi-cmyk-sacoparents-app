"""The parent's own Mom/Dad statement card: saved only when they tap Save, shared with Align only after they confirm.

GET    /api/foundation-card/me                 {values, saved_at, finished_at}
PUT    /api/foundation-card/me                 {values} -> saved to the parent's own account (all empty = deleted)
DELETE /api/foundation-card/me                 deletes the saved copy
GET    /api/foundation-card/me/align-preview   exactly what "Share with Align" would send (the invitation code left out)
POST   /api/foundation-card/me/share           marks the card finished, then one case-update (409 while sending is off)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from auth import UserPublic, get_current_user, get_db
from foundation_align_share import (MAX_CONTENT, NO_STORE, TITLES, WHO_SEES, _COLL, _lines, deliver, send_mode,
                                    sending_on, wrap_body)
from foundation_status_routes import my_case, role_label

router = APIRouter(prefix="/foundation-card", tags=["foundation-card"])
COLL = "foundation_cards"
KEYS = ("child", "needs", "values", "commit", "wellness", "classes", "support", "communicate")
MAX = {"child": 80}
OTHER = {"mother": "their dad", "father": "their mom"}


class CardBody(BaseModel):
    values: Dict[str, str]


def clean(values: Dict[str, str]) -> Dict[str, str]:
    return {k: (values.get(k) or "")[:MAX.get(k, 400)] for k in KEYS}


def labels(label: str) -> Dict[str, str]:
    return {
        "child": "Child's initials", "needs": "What my child needs most right now",
        "values": "The values I want to pass on", "commit": "My commitment as a parent",
        "wellness": "How I will support my child's emotional wellness, including therapy or the school counselor",
        "classes": "Classes, support groups and events I will go to",
        "support": f"How I will support my child's relationship with {OTHER.get(label, 'their other parent')}",
        "communicate": "How I will communicate when we disagree",
    }


def card_fields(v: Dict[str, str]) -> Dict[str, Any]:
    g = lambda k: (v.get(k) or "").strip()  # noqa: E731
    out = {"child_name": g("child"), "needs": _lines(g("needs")), "priorities": _lines(g("values")),
           "parent_commitment": g("commit"), "wellness_tech": _lines(g("wellness")),
           "commitments": [x for k in ("commit", "classes", "support", "communicate") for x in _lines(g(k))]}
    return {k: x for k, x in out.items() if x}


def card_body(token: str, label: str, v: Dict[str, str], finished_at: Optional[str], test: bool) -> Dict[str, Any]:
    title = TITLES.get(label, "Foundation Statement")
    names = labels(label)
    content = "\n\n".join([title] + [f"{names[k]}\n{v[k].strip()}" for k in KEYS if (v.get(k) or "").strip()])
    return wrap_body(token, title, content[:MAX_CONTENT], card_fields(v), finished_at, test)


def _filled(doc: Optional[Dict[str, Any]]) -> bool:
    return any((x or "").strip() for x in ((doc or {}).get("values") or {}).values())


async def _card(db, uid: str) -> Optional[Dict[str, Any]]:
    return await db[COLL].find_one({"user_id": uid}, {"_id": 0, "user_id": 0})


@router.get("/me")
async def get_card(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    doc = await _card(db, current.user_id) or {}
    body = {"values": {**{k: "" for k in KEYS}, **(doc.get("values") or {})}, "saved_at": doc.get("saved_at"),
            "finished_at": doc.get("finished_at")}
    return JSONResponse(body, headers=NO_STORE)


@router.put("/me")
async def save_card(body: CardBody, current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    values = clean(body.values)
    if not any(x.strip() for x in values.values()):
        await db[COLL].delete_one({"user_id": current.user_id})
        return JSONResponse({"values": values, "saved_at": None, "finished_at": None}, headers=NO_STORE)
    at = datetime.now(timezone.utc).isoformat()
    await db[COLL].update_one({"user_id": current.user_id}, {"$set": {"values": values, "saved_at": at}}, upsert=True)
    doc = await _card(db, current.user_id)
    return JSONResponse({"values": values, "saved_at": at, "finished_at": doc.get("finished_at")}, headers=NO_STORE)


@router.delete("/me")
async def delete_card(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    await db[COLL].delete_one({"user_id": current.user_id})
    return JSONResponse({"deleted": True}, headers=NO_STORE)


async def _ready(db, current: UserPublic):
    doc = await _card(db, current.user_id)
    if not _filled(doc):
        raise HTTPException(400, "Save your statement first.")
    case = await my_case(db, current.user_id)
    if not case:
        raise HTTPException(400, "Join your case first, then you can share with Align.")
    share = await db[_COLL].find_one({"user_id": current.user_id}, {"_id": 0}) or {}
    return doc, case, share


@router.get("/me/align-preview")
async def align_preview(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    doc, case, share = await _ready(db, current)
    _, label = role_label(case, current.user_id)
    test = send_mode() == "test"
    sent = card_body("", label, doc["values"], None, test)["foundation_statement"]
    body = {"title": sent["title"], "content": sent["content"], "fields": sent["fields"], "test": test,
            "sending_on": sending_on(current.email), "has_token": bool(share.get("align_token_enc")),
            "shared_at": share.get("shared_at"), "shared_from": share.get("shared_from"), "who_sees": WHO_SEES}
    return JSONResponse(body, headers=NO_STORE)


@router.post("/me/share")
async def share_card(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    doc, case, share = await _ready(db, current)
    finished_at = datetime.now(timezone.utc).isoformat()
    await db[COLL].update_one({"user_id": current.user_id}, {"$set": {"finished_at": finished_at}})
    values = doc["values"]
    at = await deliver(db, current, case, share, "card",
                       lambda token, label, test: card_body(token, label, values, finished_at, test))
    return JSONResponse({"shared_at": at, "finished_at": finished_at}, headers=NO_STORE)
