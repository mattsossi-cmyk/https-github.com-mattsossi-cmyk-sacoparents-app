"""Admin-only data for /admin/safety: amber/red safety-check reviews, active Safety Holds, parents on the safety
pathway, Self Journey switches and the action log.

Clearing a hold uses POST /api/coparenting-agreement/holds/{case_id}/clear (reason required, logged).
Lifting a flag needs a reason, is logged in safety_flag_lifts, and resets that parent's Self Journey safety result
so a new concern counts again. An amber review is moved to the safety pathway or kept on the standard path; a red one
is marked reviewed. Parents are never told; nothing here reaches exports, notifications or integrations.
"""
import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response

from auth import UserPublic, get_db
from case_safety import CASES, case_ids_for
from email_service import EmailNotConfigured, EmailSendError, send_safety_test_alert
from foundation_hookup import HOLD_LOG, HOLDS, _now, latch_holds_for
from journey_settings import DEFAULTS, LOG as SETTINGS_LOG, journey_settings, set_journey_setting
from safety_branching import display
from safety_export_pdf import build_safety_export_pdf
from safety_gate import BLOCKED_LEVEL_CEILING, LIFTS, flag_sources, lifted_by_admin, lifted_by_professional
from safety_review_alerts import LOG as ALERTS, safety_page_link
from safety_reviewers import LOG as REVIEWERS_LOG, require_reviewer
from self_assessment_reminders import is_safety_flagged
from self_journey import REVIEWS

router = APIRouter(prefix="/admin/safety", tags=["admin-safety"])
NO_STORE = {"Cache-Control": "no-store"}
CAP = 500
EXPORTS_LOG = "safety_exports_log"
NOTES = "safety_review_notes"
# decision -> (status it applies to, log label)
DECISIONS = {"moved": ("pending", "Amber review: moved to safety pathway"),
             "kept": ("pending", "Amber review: kept on standard path"),
             "reviewed": ("open", "Red result reviewed")}
SETTING_NAMES = {"branching_safety": "Branching safety check", "short_coparenting": "Short co-parenting check",
                 "review_emails": "Reviewer email alerts"}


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
    decided = await db[REVIEWS].find({"decided_at": {"$ne": None}}, {"_id": 0, "user_id": 1, "status": 1, "decided_at": 1,
                                                                    "decided_by": 1, "decision_note": 1}).sort("decided_at", -1).to_list(30)
    settings = await db[SETTINGS_LOG].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    who = await _people(db, [r.get("decided_by") for r in decided] + [r.get("user_id") for r in decided] + [r.get("by") for r in settings])
    rows += [{"at": r.get("decided_at"), "action": DECISIONS[r["status"]][1], "target": (who.get(r.get("user_id")) or {}).get("name") or r.get("user_id"),
              "by": (who.get(r.get("decided_by")) or {}).get("email") or r.get("decided_by"), "reason": r.get("decision_note")}
             for r in decided if r.get("status") in DECISIONS]
    rows += [{"at": r.get("at"), "action": f"{SETTING_NAMES.get(r.get('name'), r.get('name'))} turned {'on' if r.get('value') else 'off'}",
              "target": "Self Journey", "by": (who.get(r.get("by")) or {}).get("email") or r.get("by"), "reason": None} for r in settings]
    exports = await db[EXPORTS_LOG].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    roles = await db[REVIEWERS_LOG].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    rows += [{"at": r.get("at"), "action": "Safety answers exported for the parent", "target": r.get("email"),
              "by": r.get("by"), "reason": f"Identity checked: {r.get('how')}"} for r in exports]
    rows += [{"at": r.get("at"), "action": f"Safety reviewer {r.get('action')}", "target": r.get("email"),
              "by": r.get("by"), "reason": None} for r in roles]
    notes = await db[NOTES].find({}, {"_id": 0}).sort("at", -1).to_list(30)
    owners = {r["review_id"]: r.get("user_id") async for r in db[REVIEWS].find(
        {"review_id": {"$in": [n["review_id"] for n in notes]}}, {"_id": 0, "review_id": 1, "user_id": 1})}
    nwho = await _people(db, [n.get("by") for n in notes] + list(owners.values()))
    rows += [{"at": n.get("at"), "action": "Follow-up note added", "target": (nwho.get(owners.get(n["review_id"])) or {}).get("name") or "Parent",
              "by": (nwho.get(n.get("by")) or {}).get("email") or n.get("by"), "reason": n.get("text")} for n in notes]
    return sorted(rows, key=lambda r: str(r["at"] or ""), reverse=True)[:30]


async def _notes_for(db, review_ids) -> Dict[str, list]:
    rows = await db[NOTES].find({"review_id": {"$in": list(review_ids)}}, {"_id": 0}).sort("at", 1).to_list(2000)
    who = await _people(db, [r.get("by") for r in rows])
    out: Dict[str, list] = {}
    for r in rows:
        out.setdefault(r["review_id"], []).append({"at": r["at"], "by": (who.get(r["by"]) or {}).get("email") or r["by"],
                                                   "text": r["text"]})
    return out


async def _reviews(db, statuses, sort_by: str, limit: int):
    rows = await db[REVIEWS].find({"status": {"$in": statuses}}, {"_id": 0}).sort(sort_by, -1).to_list(limit)
    who = await _people(db, [r["user_id"] for r in rows] + [r.get("decided_by") for r in rows])
    notes = await _notes_for(db, [r["review_id"] for r in rows])
    out = []
    for r in rows:
        p = who.get(r["user_id"]) or {}
        row = {"review_id": r["review_id"], "user_id": r["user_id"], "name": p.get("name"), "email": p.get("email"),
               "tier": r["tier"], "status": r["status"], "created_at": r.get("created_at"), "items": display(r.get("answers") or {}),
               "combo_red": (r.get("flags") or {}).get("combo_red"), "note": r.get("note"), "contact": r.get("contact") or {},
               "notes": notes.get(r["review_id"], []), "escalated_at": r.get("escalated_at")}
        if r.get("decided_at"):
            row.update(decided_at=r["decided_at"], decision=DECISIONS[r["status"]][1], decision_note=r.get("decision_note"),
                       decided_by=(who.get(r.get("decided_by")) or {}).get("email") or r.get("decided_by"))
        out.append(row)
    return out


@router.get("/overview")
async def overview(_admin: UserPublic = Depends(require_reviewer), db=Depends(get_db)):
    holds = await _holds(db)
    flagged, truncated = await _flagged(db, {h["case_id"] for h in holds})
    body = {"holds": holds, "flagged": flagged, "flagged_truncated": truncated,
            "reviews": await _reviews(db, ["pending", "open"], "created_at", CAP),
            "decided": await _reviews(db, list(DECISIONS), "decided_at", 30),
            "settings": await journey_settings(db), "log": await _log(db)}
    return JSONResponse(jsonable_encoder(body), headers=NO_STORE)


@router.get("/waiting")
async def waiting_count(_reviewer: UserPublic = Depends(require_reviewer), db=Depends(get_db)):
    """Counts only, for the admin dashboard: amber reviews waiting for a decision, and how many for over 24 hours."""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
    return JSONResponse({"amber_waiting": await db[REVIEWS].count_documents({"status": "pending"}),
                         "over_24h": await db[REVIEWS].count_documents({"status": "pending", "created_at": {"$lt": cutoff}})},
                        headers=NO_STORE)


@router.post("/test-alert")
async def send_test_alert(reviewer: UserPublic = Depends(require_reviewer), db=Depends(get_db)):
    """Sends a test alert to the signed-in reviewer's own email only (at most once a minute)."""
    recent = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
    if await db[ALERTS].find_one({"kind": "test", "by": reviewer.user_id, "at": {"$gt": recent}}, {"_id": 1}):
        raise HTTPException(429, "A test alert was just sent. Please wait a minute before sending another.")
    ok = True
    try:
        await asyncio.to_thread(send_safety_test_alert, to_email=reviewer.email, link_url=safety_page_link())
    except (EmailSendError, EmailNotConfigured):
        ok = False
    await db[ALERTS].insert_one({"at": _now(), "kind": "test", "by": reviewer.user_id, "sent": int(ok), "failed": int(not ok)})
    if not ok:
        raise HTTPException(502, "Couldn't send the test alert just now. Please try again later.")
    return JSONResponse({"sent_to": reviewer.email}, headers=NO_STORE)


@router.post("/reviews/{review_id}/notes")
async def add_review_note(review_id: str, body: Dict[str, Any] = Body(...), reviewer: UserPublic = Depends(require_reviewer),
                          db=Depends(get_db)):
    """Private follow-up note for the next reviewer, on any review. Notes can't be edited or deleted; parents never see them."""
    text = str(body.get("text") or "").strip()[:500]
    if len(text) < 5:
        raise HTTPException(400, "Please write a short note (5 characters or more).")
    if not await db[REVIEWS].find_one({"review_id": review_id}, {"_id": 1}):
        raise HTTPException(404, "Review not found.")
    await db[NOTES].insert_one({"note_id": f"note_{uuid.uuid4().hex[:12]}", "review_id": review_id, "at": _now(),
                                "by": reviewer.user_id, "text": text})
    return JSONResponse({"ok": True}, headers=NO_STORE)


@router.put("/settings")
async def update_setting(body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_reviewer), db=Depends(get_db)):
    name = body.get("name")
    if name not in DEFAULTS or not isinstance(body.get("value"), bool):
        raise HTTPException(400, "Unknown setting.")
    return JSONResponse(await set_journey_setting(db, name, body["value"], admin.user_id), headers=NO_STORE)


@router.post("/reviews/{review_id}/decide")
async def decide_review(review_id: str, body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_reviewer),
                        db=Depends(get_db)):
    decision, note = body.get("decision"), str(body.get("note") or "").strip()[:500]
    if len(note) < 5:
        raise HTTPException(400, "Please add a short note about your review.")
    review = await db[REVIEWS].find_one({"review_id": review_id}, {"_id": 0, "user_id": 1, "status": 1})
    if not review:
        raise HTTPException(404, "Review not found.")
    if decision not in DECISIONS or review["status"] != DECISIONS[decision][0]:
        raise HTTPException(409, "This review has already been decided, or that choice doesn't apply to it.")
    uid, now = review["user_id"], _now()
    await db[REVIEWS].update_one({"review_id": review_id}, {"$set": {"status": decision, "decided_at": now,
                                                                    "decided_by": admin.user_id, "decision_note": note}})
    if decision == "moved":
        # Same as a red result: the parent's journey goes to the safety pathway and their cases are held.
        await db.self_journeys.update_one({"user_id": uid}, {"$set": {"state.safety": "concern", "concern_at": now}}, upsert=True)
        await latch_holds_for(db, uid)
    elif decision == "kept" and not await db[REVIEWS].find_one({"user_id": uid, "status": "pending"}, {"_id": 1}):
        await db.self_journeys.update_one({"user_id": uid, "state.safety": "review"}, {"$set": {"state.safety": "clear"}})
    return JSONResponse({"status": decision}, headers=NO_STORE)


@router.post("/flags/{user_id}/lift")
async def lift_flag(user_id: str, body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_reviewer),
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


@router.post("/export")
async def export_parent_answers(body: Dict[str, Any] = Body(...), admin: UserPublic = Depends(require_reviewer),
                                db=Depends(get_db)):
    """Support: one verified parent's safety answers as a PDF to send them. Identity check is required and logged."""
    email = str(body.get("email") or "").strip().lower()
    how = str(body.get("how") or "").strip()[:300]
    if body.get("verified") is not True or len(how) < 5:
        raise HTTPException(400, "Confirm you've checked this parent's identity and say how.")
    user = await db.users.find_one({"email": email, "is_guest": {"$ne": True}}, {"_id": 0, "user_id": 1, "name": 1, "email": 1})
    if not user:
        raise HTTPException(404, "No parent account with that email.")
    uid, now = user["user_id"], _now()
    reviews = await db[REVIEWS].find({"user_id": uid}, {"_id": 0, "answers": 1, "note": 1, "contact": 1, "created_at": 1}).sort("created_at", 1).to_list(200)
    assessments = await db.safety_assessments.find({"user_id": uid}, {"_id": 0, "section_1": 1, "section_2": 1, "created_at": 1}).sort("created_at", 1).to_list(200)
    pdf = build_safety_export_pdf(user, reviews, assessments, now)
    await db[EXPORTS_LOG].insert_one({"at": now, "by": admin.email, "user_id": uid, "email": email, "how": how})
    return Response(pdf, media_type="application/pdf", headers={
        **NO_STORE, "Content-Disposition": 'attachment; filename="sacoparents-safety-answers.pdf"'})
