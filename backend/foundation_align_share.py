"""Share a finished Foundation Statement with SA CoParents Align: only when the parent taps "Share with Align".

GET    /api/foundation-share/align         {can_share, sending_on, shared_at, has_token, who_sees}
PUT    /api/foundation-share/align/token   save this parent's own Align invitation code (encrypted, never returned)
DELETE /api/foundation-share/align/token   remove it
POST   /api/foundation-share/align         one case-update per tap; 409 while sending is switched off

Align contract (memory/drafts/align_case_update_contract.md): POST ALIGN_CASE_UPDATE_URL, header x-integration-key =
INTEGRATION_SHARED_SECRET, body {token, status: "foundation", foundation_statement{completed_at, title, content, fields}}.
ALIGN_CASE_UPDATE_ENABLED: unset/"false" = OFF; "test" = only the two test parents can send, and every title and text
starts with "TEST" (preview test sends reach the live Align site); "true" = live for everyone. The old WEBHOOKS_ENABLED
switch is not used. Never logs content or tokens.
"""
from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from auth import UserPublic, get_current_user, get_db
from case_safety import decrypt, encrypt
from foundation_builder_routes import CONTENT, statement_status
from align_live_check import log_test_send
from foundation_status_routes import my_case, role_label

log = logging.getLogger(__name__)
router = APIRouter(tags=["integrations"])
_COLL = "foundation_align_shares"
NO_STORE = {"Cache-Control": "no-store"}
WHO_SEES = ("Only you will see it on SA CoParents Align until you choose to include it in your case there; "
            "the professionals on your case and your co-parent won't see it before then.")
OFF = "Sharing with Align is switched off right now. Nothing was sent."
MAX_CONTENT = 5000
LABELS = {f["key"]: f["label"] for f in CONTENT["fields"]}
TITLES = {"mother": "Mother's Foundation Statement", "father": "Father's Foundation Statement"}
# In "test" mode only these clearly marked test parents can send (test mother, test father).
TEST_SENDER_NAMES = {"parent1@test.com": "Test mother", "parent2@test.com": "Test father"}
TEST_SENDERS = set(TEST_SENDER_NAMES)
# Parent names are never sent: Align's token alone decides whose statement it is.
CONTENT_KEYS = ("child_info", "statement", "core_goals", "child_needs", "co_values", "commitments")


class TokenBody(BaseModel):
    token: str = Field(..., min_length=6, max_length=200)


def _lines(text: str) -> List[str]:
    return [re.sub(r"^\s*([-*\u2022]|\d+[.)])\s*", "", ln).strip() for ln in (text or "").splitlines() if ln.strip()]


def align_fields(f: Dict[str, str]) -> Dict[str, Any]:
    g = lambda k: (f.get(k) or "").strip()  # noqa: E731
    out = {
        "child_name": g("child_info"), "shared_purpose": g("statement"), "vision": g("core_goals"),
        "goals": _lines(g("core_goals")), "needs": _lines(g("child_needs")), "priorities": _lines(g("co_values")),
        "parent_commitment": g("commitments"), "commitments": _lines(g("commitments")),
    }
    return {k: v for k, v in out.items() if v}


def align_content(title: str, f: Dict[str, str]) -> str:
    parts = [title] + [f"{LABELS[k]}\n{f[k].strip()}" for k in CONTENT_KEYS if (f.get(k) or "").strip()]
    return "\n\n".join(parts)[:MAX_CONTENT]


def _mark(v: Any) -> Any:
    return [_mark(x) for x in v] if isinstance(v, list) else f"TEST: {v}"


def case_update_body(token: str, label: str, fields: Dict[str, str], finished_at: str, test: bool = False) -> Dict[str, Any]:
    title = TITLES.get(label, "Foundation Statement")
    return wrap_body(token, title, align_content(title, fields), align_fields(fields), finished_at, test)


def wrap_body(token: str, title: str, content: str, out: Dict[str, Any], finished_at: str, test: bool) -> Dict[str, Any]:
    if test:
        title = f"TEST \u2014 {title}"
        content = f"TEST CASE \u2014 not a real family.\n\n{content}"[:MAX_CONTENT]
        out = {k: _mark(v) for k, v in out.items()}
    return {"token": token, "status": "foundation", "foundation_statement": {
        "completed_at": finished_at, "title": title, "content": content, "fields": out}}


def send_mode() -> str:
    mode = (os.environ.get("ALIGN_CASE_UPDATE_ENABLED") or "").strip().lower()
    ready = bool(os.environ.get("ALIGN_CASE_UPDATE_URL")) and bool(os.environ.get("INTEGRATION_SHARED_SECRET"))
    return mode if ready and mode in ("test", "true") else "off"


def sending_on(email: str = "") -> bool:
    mode = send_mode()
    return mode == "true" or (mode == "test" and email.strip().lower() in TEST_SENDERS)


async def _state(db, user_id: str) -> Dict[str, Any]:
    doc = await db.foundation_builder.find_one({"user_id": user_id}, {"_id": 0, "user_id": 0}) or {}
    case = await my_case(db, user_id)
    share = await db[_COLL].find_one({"user_id": user_id}, {"_id": 0, "shared_at": 1, "shared_from": 1, "align_token_enc": 1}) or {}
    return {"doc": doc, "case": case, "share": share, "has_token": bool(share.get("align_token_enc")),
            "can_share": statement_status(doc) == "finished" and bool(case)}


@router.get("/foundation-share/align")
async def share_status(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    s = await _state(db, current.user_id)
    body = {"can_share": s["can_share"], "sending_on": sending_on(current.email), "shared_at": s["share"].get("shared_at"),
            "shared_from": s["share"].get("shared_from") or ("builder" if s["share"].get("shared_at") else None),
            "has_token": s["has_token"], "who_sees": WHO_SEES}
    return JSONResponse(body, headers=NO_STORE)


@router.put("/foundation-share/align/token")
async def save_token(body: TokenBody, current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    token = body.token.strip()
    if not re.fullmatch(r"[A-Za-z0-9._~-]{6,200}", token):
        raise HTTPException(400, "That code doesn't look right. Please copy it exactly from your Align invitation.")
    await db[_COLL].update_one({"user_id": current.user_id}, {"$set": {"align_token_enc": encrypt({"token": token})}},
                               upsert=True)
    return JSONResponse({"has_token": True}, headers=NO_STORE)


@router.delete("/foundation-share/align/token")
async def delete_token(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    await db[_COLL].update_one({"user_id": current.user_id}, {"$unset": {"align_token_enc": ""}})
    return JSONResponse({"has_token": False}, headers=NO_STORE)


CASE_UPDATE_PATH = "/api/integrations/case-update"


def case_update_url() -> str:
    url = os.environ["ALIGN_CASE_UPDATE_URL"].strip().rstrip("/")
    return url if url.endswith(CASE_UPDATE_PATH) else url + CASE_UPDATE_PATH


async def _post(body: Dict[str, Any]) -> httpx.Response:
    async with httpx.AsyncClient(timeout=15) as client:
        return await client.post(case_update_url(), json=body,
                                 headers={"x-integration-key": os.environ["INTEGRATION_SHARED_SECRET"]})


@router.post("/foundation-share/align")
async def share_with_align(current: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    s = await _state(db, current.user_id)
    if not s["can_share"]:
        raise HTTPException(400, "Mark your Foundation Statement as finished first.")
    fields, finished_at = s["doc"].get("fields") or {}, s["doc"]["finished_at"]
    at = await deliver(db, current, s["case"], s["share"], "builder",
                       lambda token, label, test: case_update_body(token, label, fields, finished_at, test=test))
    return JSONResponse({"shared_at": at}, headers=NO_STORE)


async def deliver(db, current: UserPublic, case: Dict[str, Any], share: Dict[str, Any], source: str,
                  make_body: Callable[[str, str, bool], Dict[str, Any]]) -> str:
    """One case-update for this parent; each send replaces the earlier one on Align, whichever statement it came from."""
    if not sending_on(current.email):
        raise HTTPException(409, OFF)
    if not share.get("align_token_enc"):
        raise HTTPException(400, "Add your Align invitation code first.")
    _, label = role_label(case, current.user_id)
    token = decrypt(share["align_token_enc"])["token"]
    test = send_mode() == "test"
    body = make_body(token, label, test)
    sender = TEST_SENDER_NAMES.get(current.email.strip().lower(), "Test parent")
    try:
        r = await _post(body)
    except httpx.HTTPError as exc:
        log.warning("Foundation Statement share to Align failed: %s", type(exc).__name__)
        if test:
            await log_test_send(db, sender=sender, status=type(exc).__name__, reply={"detail": "No answer from Align"})
        raise HTTPException(502, "Align couldn't be reached. Nothing was shared. Please try again later.")
    if test:
        await log_test_send(db, sender=sender, status=r.status_code, reply=_reply(r))
    if r.status_code == 404:
        raise HTTPException(400, "Align didn't recognise your invitation code. Please check it and try again.")
    if r.status_code != 200:
        log.warning("Foundation Statement share to Align returned %s", r.status_code)
        raise HTTPException(502, "Align couldn't accept it right now. Nothing was shared. Please try again later.")
    at = datetime.now(timezone.utc).isoformat()
    await db[_COLL].update_one({"user_id": current.user_id},
                               {"$set": {"shared_at": at, "shared_from": source, "case_id": case["case_id"]}})
    return at


def _reply(r: httpx.Response) -> Dict[str, Any]:
    try:
        data = r.json()
    except ValueError:
        return {"detail": r.text[:200]}
    return data if isinstance(data, dict) else {"detail": str(data)[:200]}
