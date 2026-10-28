"""
SA CoParents - API routes for Foundation Statements and the Co-Parenting Agreement (FastAPI + MongoDB/Motor).

Add to the existing server, for example in server.py:

    from foundation_routes import create_foundation_router, ensure_indexes, Parent

    def to_parent(user) -> Parent:
        # Map the app's logged-in user to a Parent. role must be "mother" or "father";
        # family_id links the two co-parents (whatever the app already uses for that).
        return Parent(user_id=user["id"], role=user["parent_role"], family_id=user["family_id"],
                      name=user.get("full_name", ""))

    app.include_router(create_foundation_router(db, get_current_user, to_parent, notify_coparent))

    @app.on_event("startup")
    async def _foundation_indexes():
        await ensure_indexes(db)

All routes live under /api. Privacy rules enforced here:
  * A Foundation Statement is only ever read or written by its own parent.
  * Sharing copies only SHARED_FIELDS, and only after the parent has signed their statement.
  * Every agreement change goes through agreement_logic.apply_action with the logged-in
    parent's role, so nobody can accept or sign for the other parent.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import Response

import agreement_logic as logic
import foundation_pdf
from agreement_sections import sections


@dataclass
class Parent:
    user_id: str
    role: str        # "mother" or "father"
    family_id: str   # shared by the two co-parents
    name: str = ""


# notify(family_id, to_role, message) -> sends an in-app / push notification to the other parent.
Notifier = Callable[[str, str, str], Awaitable[None]]

MAX_RETRIES = 3


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def ensure_indexes(db) -> None:
    await db.foundation_statements.create_index("user_id", unique=True)
    await db.foundation_shares.create_index([("family_id", 1), ("role", 1)], unique=True)
    await db.coparenting_agreements.create_index("family_id", unique=True)


# gate(parent, need) -> raises HTTPException when the agreement is paused ("use") or can't start yet ("start").
Gate = Callable[[Parent, str], Awaitable[None]]


def create_foundation_router(db, get_current_user, to_parent: Callable[[Any], Parent],
                             notify: Optional[Notifier] = None, gate: Optional[Gate] = None) -> APIRouter:
    router = APIRouter(prefix="/api")

    async def current_parent(user=Depends(get_current_user)) -> Parent:
        parent = to_parent(user)
        if parent.role not in logic.ROLES or not parent.family_id:
            raise HTTPException(403, "Your account isn't set up as a Mother or Father in a family yet.")
        return parent

    async def tell_other(parent: Parent, message: str) -> None:
        if notify:
            other = "father" if parent.role == "mother" else "mother"
            await notify(parent.family_id, other, message)

    async def tell(parent: Parent, events) -> None:
        for to, message in events:
            if to == "other":
                await tell_other(parent, message)
            elif notify:
                for role in logic.ROLES:
                    await notify(parent.family_id, role, message)

    def first_name(parent: Parent) -> str:
        return (parent.name or logic.ROLE_LABEL[parent.role]).split(" ")[0]

    async def agreement_view(parent: Parent, doc: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not doc:
            return {"agreement": None, "viewer": parent.role, "rev": 0, "needsResponse": 0}
        state = logic.normalized(doc["state"])
        signing = logic.signing_view(state)
        return {
            "agreement": state,
            "viewer": parent.role,
            "rev": doc["rev"],
            "needsResponse": logic.needs_response(state, parent.role),
            "sections": sections(state["childSlots"]),
            "sectionStatus": logic.section_statuses(state),
            "openTopics": logic.open_topics(state),
            "signing": signing,
            "history": logic.history(state),
            "changes": logic.change_note((doc.get("approved") or {}).get(parent.role), state, signing, parent.role),
            "versionHash": signing.get("hash") or state.get("finalHash") or "",
        }

    # ---------------------------------------------------------------- Foundation Statement (private)

    @router.get("/foundation-statement")
    async def get_statement(parent: Parent = Depends(current_parent)):
        doc = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0})
        share = await db.foundation_shares.find_one({"family_id": parent.family_id, "role": parent.role}, {"_id": 0, "shared_at": 1})
        return {
            "role": parent.role,
            "data": (doc or {}).get("data", {}),
            "lastSigned": (doc or {}).get("last_signed"),
            "updatedAt": (doc or {}).get("updated_at"),
            "sharedAt": (share or {}).get("shared_at"),
        }

    @router.put("/foundation-statement")
    async def save_statement(body: Dict[str, Any] = Body(...), parent: Parent = Depends(current_parent)):
        try:
            data = logic.clean_statement(body.get("data"))
        except logic.AgreementError as e:
            raise HTTPException(400, str(e))
        prev = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1, "last_signed": 1})
        old = (prev or {}).get("data") or {}
        if logic.is_signed(old) and logic.is_signed(data) and logic.answers_changed(old, data):
            raise HTTPException(409, "Your statement is signed and locked. Tap \u201cEdit and re-sign\u201d to change it.")
        # The answers as last signed, so the owner can see what changed before signing again.
        snap = data if logic.is_signed(data) else old if logic.is_signed(old) else (prev or {}).get("last_signed")
        now = _now()
        await db.foundation_statements.update_one(
            {"user_id": parent.user_id},
            {"$set": {"user_id": parent.user_id, "family_id": parent.family_id, "role": parent.role,
                      "data": data, "updated_at": now, "last_signed": snap}},
            upsert=True,
        )
        return {"updatedAt": now, "signed": logic.is_signed(data)}

    @router.get("/foundation-statement/share-preview")
    async def share_preview(parent: Parent = Depends(current_parent)):
        doc = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1})
        data = (doc or {}).get("data", {})
        subset = logic.shared_subset(data)
        answered = sum(1 for v in subset.values() if not logic._is_empty(v))
        return {"signed": logic.is_signed(data), "answersToShare": answered, "fields": logic.SHARED_FIELDS}

    @router.post("/foundation-statement/share")
    async def share_statement(parent: Parent = Depends(current_parent)):
        doc = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1})
        data = (doc or {}).get("data", {})
        if not logic.is_signed(data):
            raise HTTPException(400, "Please sign your Foundation Statement before sharing.")
        if gate:
            await gate(parent, "start")

        now = _now()
        await db.foundation_shares.update_one(
            {"family_id": parent.family_id, "role": parent.role},
            {"$set": {"family_id": parent.family_id, "role": parent.role, "user_id": parent.user_id,
                      "data": logic.shared_subset(data), "shared_at": now}},
            upsert=True,
        )

        shares: Dict[str, Optional[Dict[str, Any]]] = {"mother": None, "father": None}
        async for s in db.foundation_shares.find({"family_id": parent.family_id}, {"_id": 0}):
            shares[s["role"]] = s["data"]
        names = {parent.role: parent.name}   # the account name, never anything from the private statement

        for _ in range(MAX_RETRIES):
            existing = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0})
            try:
                state = logic.apply_share(existing["state"] if existing else None, shares, names)
            except logic.AgreementError as e:
                raise HTTPException(409, str(e))
            if existing is None:
                try:
                    await db.coparenting_agreements.insert_one(
                        {"family_id": parent.family_id, "rev": 1, "state": state, "updated_at": now, "started_at": now})
                except Exception:   # the other parent created it at the same moment; retry as an update
                    continue
                new_doc = {"rev": 1, "state": state}
            else:
                res = await db.coparenting_agreements.update_one(
                    {"family_id": parent.family_id, "rev": existing["rev"]},
                    {"$set": {"state": state, "rev": existing["rev"] + 1, "updated_at": now}},
                )
                if res.matched_count == 0:
                    continue
                new_doc = {"rev": existing["rev"] + 1, "state": state}
            await tell_other(parent, f"{first_name(parent)} started your Co-Parenting Agreement. Sign your Foundation Statement "
                                     "and add your proposals so they can be compared." if existing is None
                             else f"{first_name(parent)} added their proposals to your Co-Parenting Agreement.")
            if existing is not None:
                await tell(parent, logic.signing_events(existing["state"], state, "share"))
            return await agreement_view(parent, new_doc)
        raise HTTPException(409, "The agreement was being updated at the same time. Please try again.")

    # ---------------------------------------------------------------- Co-Parenting Agreement (shared)

    @router.get("/coparenting-agreement")
    async def get_agreement(parent: Parent = Depends(current_parent)):
        if gate:
            await gate(parent, "use")
        doc = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0})
        return await agreement_view(parent, doc)

    @router.post("/coparenting-agreement/actions")
    async def agreement_action(payload: Dict[str, Any] = Body(...), parent: Parent = Depends(current_parent)):
        if gate:
            await gate(parent, "start" if payload.get("action") in ("sign", "sign_amendment") else "use")
        for _ in range(MAX_RETRIES):
            doc = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0})
            if not doc:
                raise HTTPException(404, "There's no Co-Parenting Agreement yet.")
            try:
                state = logic.apply_action(doc["state"], parent.role, payload)
            except logic.AgreementError as e:
                raise HTTPException(400, str(e))
            sets: Dict[str, Any] = {"state": state, "rev": doc["rev"] + 1, "updated_at": _now()}
            approved = dict(doc.get("approved") or {})
            snap = logic.approval_snapshot(logic.normalized(doc["state"]), payload.get("action"))
            if snap:
                approved[parent.role] = snap
                sets["approved"] = approved
            # When an amendment first waits for signatures (for the one-week reminder).
            pending = logic.pending_amendment(state)
            if pending != (doc.get("amend_ready") or {}).get("number"):
                sets["amend_ready"] = {"number": pending, "at": _now()} if pending else None
            res = await db.coparenting_agreements.update_one(
                {"family_id": parent.family_id, "rev": doc["rev"]},
                {"$set": sets},
            )
            if res.matched_count == 1:
                new_doc = {"rev": doc["rev"] + 1, "state": state, "approved": approved}
                action, v = payload.get("action"), state["version"]
                events = logic.signing_events(logic.normalized(doc["state"]), state, action)
                if events:
                    await tell(parent, events)
                elif action == "comment":
                    await tell_other(parent, f"{first_name(parent)} commented on your Co-Parenting Agreement.")
                else:
                    await tell_other(parent, f"{first_name(parent)} updated your Co-Parenting Agreement (now version {v}).")
                return await agreement_view(parent, new_doc)
        raise HTTPException(409, "The other parent changed the agreement at the same time. Please refresh and try again.")

    @router.delete("/coparenting-agreement")
    async def withdraw_agreement(parent: Parent = Depends(current_parent)):
        doc = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0})
        if not doc:
            return {"deleted": False}
        if not logic.can_withdraw(doc["state"]):
            raise HTTPException(409, "A signed agreement can't be deleted.")
        await db.coparenting_agreements.delete_one({"family_id": parent.family_id, "rev": doc["rev"]})
        await db.foundation_shares.delete_many({"family_id": parent.family_id})
        await tell_other(parent, f"{first_name(parent)} stopped sharing, so the draft Co-Parenting Agreement was deleted.")
        return {"deleted": True}

    async def _signed(parent: Parent) -> Dict[str, Any]:
        doc = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0, "state": 1})
        state = logic.normalized(doc["state"]) if doc else None
        if not state or not state.get("original"):
            raise HTTPException(409, "The final PDF is ready once both parents sign the same version.")
        return state

    # Only what both parents signed. Stays viewable and downloadable during a hold (signing and amendments don't).
    @router.get("/coparenting-agreement/signed")
    async def signed_agreement(parent: Parent = Depends(current_parent)):
        return logic.signed_view(await _signed(parent))

    @router.get("/coparenting-agreement/final.pdf")
    async def final_pdf(parent: Parent = Depends(current_parent)):
        state = await _signed(parent)
        last = (state["amendments"][-1] if state["amendments"] else state["original"])["versionId"]
        return Response(foundation_pdf.agreement_pdf(state), media_type="application/pdf", headers={
            "Content-Disposition": f'attachment; filename="co-parenting-agreement-{last}.pdf"',
            "Cache-Control": "no-store"})

    @router.get("/coparenting-agreement/mediator-handout.pdf")
    async def mediator_handout(parent: Parent = Depends(current_parent)):
        if gate:
            await gate(parent, "use")  # no new PDFs during a hold
        doc = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0, "state": 1})
        state = logic.normalized(doc["state"]) if doc else None
        if not state or not logic.handout_topics(state):
            raise HTTPException(409, "No topics are marked \u201cneeds a mediator\u201d right now.")
        find_url = os.environ["PUBLIC_APP_URL"].rstrip("/") + "/professionals"
        return Response(foundation_pdf.mediator_handout_pdf(state, find_url), media_type="application/pdf", headers={
            "Content-Disposition": 'attachment; filename="topics-for-our-mediator.pdf"', "Cache-Control": "no-store"})

    @router.get("/foundation-statement/pdf")
    async def statement_pdf(parent: Parent = Depends(current_parent)):
        doc = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1})
        return Response(foundation_pdf.statement_pdf(parent.role, (doc or {}).get("data") or {}), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{parent.role}s-foundation-statement.pdf"',
                                 "Cache-Control": "no-store"})

    # ---------------------------------------------------------------- "Download my information"

    @router.get("/my-information/foundation")
    async def export_mine(parent: Parent = Depends(current_parent)):
        """Add this to the existing download: the parent's own statement plus the shared agreement."""
        stmt = await db.foundation_statements.find_one({"user_id": parent.user_id}, {"_id": 0, "data": 1, "updated_at": 1})
        agr = await db.coparenting_agreements.find_one({"family_id": parent.family_id}, {"_id": 0, "state": 1})
        return {
            "foundationStatement": stmt,
            "coParentingAgreement": (agr or {}).get("state"),
        }

    return router
