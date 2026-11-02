"""30-minute Self Journey: one private progress doc per parent (collection self_journeys), owner-only.

GET/PUT/DELETE /api/self-journey/{user_id}; POST /api/self-journey/{user_id}/safety-check (branching check answers);
GET /api/self-journey/safety-check/questions. state.safety: none | clear | review (amber, waiting for a reviewer; the
parent's screens are exactly the same as green) | concern. A concern is stamped (concern_at, a retake never removes it)
and holds the parent's cases. Branching answers are
kept only for amber or red, in safety_reviews, for admins; green answers are never stored. `locked` = this parent is on
the safety pathway (own flag or a Safety Hold on their case), never who or why.
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field

from auth import UserPublic, get_current_user
from case_safety import case_ids_for
from journey_settings import parent_config
from safety_branching import CHANNELS, clean, public_questions, score
from safety_review_alerts import notify_reviewers
from self_assessment_reminders import is_safety_flagged

MAX_STATE_BYTES = 200_000
COLL = "self_journeys"
REVIEWS = "safety_reviews"
SAFETY = {"none", "clear", "review", "concern"}
RESULT = {"red": "concern", "amber": "review", "green": "clear"}


class JourneyIn(BaseModel):
    state: Dict[str, Any]


class JourneyOut(BaseModel):
    state: Optional[Dict[str, Any]] = None
    updated_at: Optional[str] = None
    locked: bool = False
    config: Dict[str, bool] = {}


class ContactIn(BaseModel):
    channel: Optional[str] = None
    best_times: Optional[str] = Field(None, max_length=300)
    voicemail: Optional[bool] = None


class SafetyCheckIn(BaseModel):
    answers: Dict[str, str]
    note: Optional[str] = Field(None, max_length=1000)
    contact: Optional[ContactIn] = None


async def current_user_id(user: UserPublic = Depends(get_current_user)) -> str:
    # Demo (guest) sessions get a read-only preview in the app; nothing of theirs is read or saved here.
    if user.is_guest:
        raise HTTPException(status_code=403, detail="Sign in to start your Self Journey.")
    return user.user_id


async def ensure_self_journey_indexes(db) -> None:
    await db[COLL].create_index("user_id", unique=True, name="self_journeys_user_unique")
    await db[REVIEWS].create_index([("user_id", 1), ("status", 1)], name="safety_reviews_user_status")


def without_safety(doc: Dict[str, Any]) -> Dict[str, Any]:
    """Export copy: no safety outcome, no concern stamp, no "Safety" concern tag."""
    state = {k: v for k, v in (doc.get("state") or {}).items() if k not in ("safety", "safetyLater")}
    if isinstance(state.get("tags"), dict):
        state["tags"] = {k: [x for x in v if x != "Safety"] if isinstance(v, list) else v for k, v in state["tags"].items()}
    return {**{k: v for k, v in doc.items() if k != "concern_at"}, "state": state}


async def on_safety_pathway(db, user_id: str) -> bool:
    if await is_safety_flagged(db, user_id):
        return True
    ids = await case_ids_for(db, user_id)
    return bool(ids and await db.agreement_holds.find_one({"case_id": {"$in": ids}, "active": True}, {"_id": 1}))


async def review_pending(db, user_id: str) -> bool:
    return bool(await db[REVIEWS].find_one({"user_id": user_id, "status": "pending"}, {"_id": 1}))


async def latch(db, user_id: str) -> None:
    from foundation_hookup import latch_holds_for
    await latch_holds_for(db, user_id)


def build_self_journey_router(db) -> APIRouter:
    router = APIRouter(prefix="/self-journey", tags=["self-journey"])
    col = db[COLL]

    def _check_owner(user_id: str, me: str):
        if user_id != me:
            raise HTTPException(status_code=403, detail="Not allowed")

    @router.get("/safety-check/questions")
    async def safety_questions(_me: str = Depends(current_user_id)):
        return public_questions()

    @router.get("/{user_id}", response_model=JourneyOut)
    async def get_journey(user_id: str, me: str = Depends(current_user_id)):
        _check_owner(user_id, me)
        doc = await col.find_one({"user_id": user_id}, {"_id": 0, "state": 1, "updated_at": 1}) or {}
        return JourneyOut(state=doc.get("state"), updated_at=doc.get("updated_at"),
                          locked=await on_safety_pathway(db, user_id), config=await parent_config(db))

    @router.put("/{user_id}", response_model=JourneyOut)
    async def save_journey(user_id: str, body: JourneyIn, me: str = Depends(current_user_id)):
        _check_owner(user_id, me)
        if len(json.dumps(body.state).encode("utf-8")) > MAX_STATE_BYTES:
            raise HTTPException(status_code=413, detail="Journey too large")
        state = dict(body.state)
        if state.get("safety", "none") not in SAFETY:
            raise HTTPException(status_code=422, detail="Unknown safety result")
        # An amber result stays "review" until a reviewer decides; the parent's own screen can't change it.
        pending = await review_pending(db, user_id)
        if pending and state.get("safety") != "concern":
            state["safety"] = "review"
        elif not pending and state.get("safety") == "review":
            state["safety"] = "clear"
        prev = ((await col.find_one({"user_id": user_id}, {"_id": 0, "state": 1})) or {}).get("state") or {}
        new_concern = state.get("safety") == "concern" and prev.get("safety") != "concern"
        locked = new_concern or await on_safety_pathway(db, user_id)
        # "Working together" isn't offered on the safety pathway (an amber "review" looks the same as green).
        if (locked or state.get("safety") == "concern") and state.get("approach") == "coop":
            state["approach"] = None
        now = datetime.now(timezone.utc).isoformat()
        sets: Dict[str, Any] = {"user_id": user_id, "state": state, "updated_at": now}
        if new_concern:
            sets["concern_at"] = now
        update: Dict[str, Any] = {"$set": sets}
        # Dated Self Assessment ratings, only when they change, so parents can compare their progress.
        if state.get("ratings") and state["ratings"] != prev.get("ratings"):
            update["$push"] = {"ratings_history": {"$each": [{"at": now, "ratings": state["ratings"]}], "$slice": -24}}
        await col.update_one({"user_id": user_id}, update, upsert=True)
        if new_concern:
            await latch(db, user_id)
        return JourneyOut(state=state, updated_at=now, locked=locked, config=await parent_config(db))

    @router.post("/{user_id}/safety-check")
    async def submit_safety_check(user_id: str, body: SafetyCheckIn, background: BackgroundTasks,
                                  me: str = Depends(current_user_id)):
        _check_owner(user_id, me)
        answers = clean(body.answers)
        if not answers:
            raise HTTPException(status_code=422, detail="No answers")
        result = score(answers)
        tier = result["tier"]
        now = datetime.now(timezone.utc).isoformat()
        if tier != "green":
            contact = body.contact.model_dump() if body.contact else {}
            if contact.get("channel") not in CHANNELS:
                contact["channel"] = None
            await db[REVIEWS].insert_one({
                "review_id": f"rev_{uuid.uuid4().hex[:12]}", "user_id": user_id, "tier": tier, "answers": answers,
                "flags": {k: result[k] for k in ("red", "amber", "history", "skipped_red", "combo_red")},
                "note": (body.note or "").strip() or None, "contact": contact, "created_at": now,
                "status": "pending" if tier == "amber" else "open"})
            # Reviewers get "A safety review is waiting." after the parent's answer is saved; nothing reaches the parent.
            background.add_task(notify_reviewers, db)
        doc = await col.find_one({"user_id": user_id}, {"_id": 0, "state": 1}) or {}
        state = dict(doc.get("state") or {})
        prev = state.get("safety")
        safety = RESULT[tier]
        # A retake never undoes an earlier concern or a review that is still waiting.
        if prev == "concern":
            safety = "concern"
        elif safety == "clear" and await review_pending(db, user_id):
            safety = "review"
        state["safety"] = safety
        state.pop("safetyLater", None)
        sets: Dict[str, Any] = {"user_id": user_id, "state": state, "updated_at": now}
        if tier == "red":
            sets["concern_at"] = now
        await col.update_one({"user_id": user_id}, {"$set": sets}, upsert=True)
        if tier == "red":
            await latch(db, user_id)
        return {"safety": safety, "locked": await on_safety_pathway(db, user_id)}

    @router.delete("/{user_id}")
    async def clear_journey(user_id: str, me: str = Depends(current_user_id)):
        # Soft clear: answers go, the record and any safety stamp stay.
        _check_owner(user_id, me)
        now = datetime.now(timezone.utc).isoformat()
        await col.update_one({"user_id": user_id}, {"$set": {"state": None, "updated_at": now, "cleared_at": now}})
        return {"ok": True}

    return router
