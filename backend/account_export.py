"""GET /api/me/information: a full copy of what this parent's account holds, for "Download my information".

Uses the same ownership rules as account deletion (account_purge). Leaves out sign-in secrets, codes, tokens and
encrypted values, and shared records that also hold the co-parent's information.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

from bson import ObjectId
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from account_purge import SKIP, _owner_filter
from auth import get_current_user, get_db
from models import UserPublic
from phi_access_routes import record_phi_access
from self_journey import without_safety

router = APIRouter(prefix="/me", tags=["me"])
# Technical records with no information about the parent beyond sign-in or delivery plumbing.
TECHNICAL = {
    "user_sessions", "magic_links", "gmail_oauth_states", "link_codes", "share_tokens", "safety_webhook_rejects",
    "safety_webhook_seen", "safety_webhook_tests", "foundation_statement_voice_cache", "reminder_preview_test_sends",
    "email_events",
}
SECRET_KEYS = {"hashed_password", "password", "password_hash", "token", "token_hash", "session_token", "code",
               "code_hash", "otp", "secret", "access_token", "refresh_token"}
# Safety answers, flags and plans are left out of the file (it may be opened on a shared device).
SAFETY_COLLECTIONS = {"safety_assessments", "safety_held_emails", "safety_audit_log", "case_safety", "agreement_holds",
                      "safety_review_notes", "safety_review_alerts",
                      "agreement_hold_log", "nd_assessments", "nd_coordinator_alerts", "safety_flag_lifts", "safety_reviews",
                      "safety_exports_log"}
SAFETY_KEYS = {"safety_ack", "safety_plan"}
# A record is safety material when one of these says "safety" (screen results, safety steps, safety pathway sends).
SAFETY_MARKS = ("source", "assessment", "category", "label", "group", "step_id")
# The guides always reply with the DV hotline when a parent mentions danger, abuse or fear.
HOTLINE = "799-7233"
NO_STORE = {"Cache-Control": "no-store"}


def _secret(key: str) -> bool:
    k = key.lower()
    return k in SECRET_KEYS or k in SAFETY_KEYS or k.startswith("safety") or k.endswith(("_enc", "_hash", "_token", "_secret"))


def _safety_row(v: Any) -> bool:
    if not isinstance(v, dict):
        return False
    if v.get("safety_flag") is True or v.get("safety_flagged") is True or v.get("source") == "nd_risk":
        return True
    files = v.get("files") if isinstance(v.get("files"), list) else []
    return any("safety" in str(v.get(k) or "").lower() for k in SAFETY_MARKS) or \
        any(isinstance(f, dict) and "safety" in str(f.get("name") or "").lower() for f in files)


def drop_safety_turns(msgs: list) -> list:
    """Leaves out each guide reply that shares the hotline, and the parent message it answered."""
    out: list = []
    for m in msgs:
        if isinstance(m, dict) and m.get("role") != "user" and HOTLINE in str(m.get("text") or m.get("content") or ""):
            if out and isinstance(out[-1], dict) and out[-1].get("role") == "user":
                out.pop()
            continue
        out.append(m)
    return out


def clean(v: Any) -> Any:
    if isinstance(v, dict):
        return {k: clean(x) for k, x in v.items() if k != "_id" and not _secret(k)}
    if isinstance(v, list):
        return [clean(x) for x in v if not _safety_row(x)]
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, ObjectId):
        return str(v)
    if isinstance(v, (bytes, bytearray)):
        return "(file)"
    return v


@router.get("/information")
async def my_information(request: Request, user: UserPublic = Depends(get_current_user), db=Depends(get_db)):
    doc = await db.users.find_one({"user_id": user.user_id}, {"_id": 0}) or {}
    sections: Dict[str, Any] = {}
    for coll in sorted(await db.list_collection_names()):
        if coll in SKIP or coll in TECHNICAL or coll in SAFETY_COLLECTIONS or coll.startswith("system."):
            continue
        rows = await db[coll].find(_owner_filter(coll, user.user_id, (user.email or "").lower())).to_list(500)
        if coll == "self_journey_progress":
            for r in rows:
                (r.get("progress") or {}).pop("safety", None)
        if coll == "self_journeys":
            rows = [without_safety(r) for r in rows]
        for r in rows:
            if isinstance(r.get("messages"), list):
                r["messages"] = drop_safety_turns(r["messages"])
        if coll == "coach_messages":
            rows = drop_safety_turns(rows)
        if rows:
            rows = clean(rows)
        if rows:
            sections[coll] = rows
    await record_phi_access(db, user_id=user.user_id, action="export", resource_type="account_information", request=request)
    body = {"exported_at": datetime.now(timezone.utc).isoformat(), "account": clean(doc), "sections": sections}
    return JSONResponse(body, headers=NO_STORE)
