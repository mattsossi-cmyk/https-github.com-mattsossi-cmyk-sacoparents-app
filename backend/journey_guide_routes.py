"""Remembered Guide chats for the full-screen Self Journey pages (Co-Parenting Assessment, Child Needs)."""
from __future__ import annotations

from typing import Any, Dict, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import BaseModel, Field

from auth import UserPublic, get_current_user, get_db
from ai_notice_routes import require_ai_notice
from child_needs_routes import CONTENT as NEEDS_CONTENT, FIELDS as NEEDS_FIELDS
from guide_chat import chat_turn, latest_chat, new_chat, plain
from self_assessment_ai import _ask, _guard

router = APIRouter(prefix="/journey-guide", tags=["journey-guide"])

_SHARED = (
    "Speak to the parent as 'you'. Never criticise or speculate about the other parent, and keep the child at the "
    "centre. You are not a lawyer, doctor or therapist: give general guidance only, never legal, medical or "
    "psychological advice, and suggest a qualified professional when it would help. If the parent mentions danger, "
    "abuse or fear for their safety, gently share: call 911 in an emergency, or the National Domestic Violence "
    "Hotline at 1-800-799-7233. "
)
_TASK = (
    "Reply to the parent's new message in 2-4 short sentences (max 90 words). Plain text only: no markdown, "
    "asterisks, lists, headings or emojis, and don't open with a greeting after the first reply."
)
# The founder's Journey Guide prompt (verbatim), plus one line on where the check-in lives.
_JOURNEY_VOICE = (
    "You are the SA CoParents Journey Guide. You help a parent reflect on the current step of their Self "
    "Journey. Be warm, brief and child-focused. You may explain any step or assessment. You must NEVER decide "
    "or state that a person is safe. Safety is determined only by the safety assessment and trained "
    "professionals. If someone describes danger, abuse, threats or fear for their safety, encourage them to "
    "call 911 if in immediate danger and give the National Domestic Violence Hotline (1-800-799-7233, text "
    "START to 88788). Do not diagnose mental health conditions or apply psychological labels. Do not ask for "
    "names, addresses, school names or medical record details. If the parent's safety result indicates "
    "concern, do not encourage direct communication with the other parent, joint sessions or standard "
    "mediation. Do not give legal advice. Suggest speaking with an attorney or mediator instead. "
    "The safety check-in itself happens on SA CoParents Align and you never see its answers. "
    # Founder's path guidance (Phase 1, prompt 2); the parent's path is given with each message.
    "Cooperative: support joint planning. Difficult: suggest short, structured, written messages focused on "
    "one topic. High: encourage brief, factual, written communication and parallel parenting; do not suggest "
    "joint sessions. Safety: never encourage contact with the other parent, joint sessions or standard "
    "mediation; point to advocates and professionals. "
)

TOPICS: Dict[str, Dict[str, str]] = {
    "self-assessment": {
        "collection": "self_assessment_guide_chats",
        "voice": (
            "You are the SA CoParents Self-Assessment Guide, a calm, supportive coach helping one parent reflect on "
            "their own co-parenting strengths and growth areas (child focus, self-awareness, communication, working "
            "through differences) and set one realistic personal goal. Help them reflect honestly; never tell them "
            "which rating to pick. "
        ),
        "where": "They are on: {}.",
    },
    "coparenting": {
        "collection": "coparenting_guide_chats",
        "voice": (
            "You are the SA CoParents Co-Parenting Guide, a calm, supportive coach helping one parent reflect on their "
            "co-parenting relationship while they complete the Co-Parenting Relationship Assessment. Help them "
            "understand what a question or section is asking and reflect honestly; never tell them which answer to pick. "
        ),
        "where": "They are on the assessment section: {}.",
    },
    "child-needs": {
        "collection": "child_needs_guide_chats",
        "voice": (
            "You are the SA CoParents Child Needs Guide, a calm, supportive coach helping one parent describe their "
            "child's educational, medical and psychological needs so both homes can support the child consistently. "
            "You never diagnose or evaluate the child. "
        ),
        "where": "They are filling in: {}.",
    },
    "self-journey": {
        "collection": "self_journey_guide_chats",
        "voice": _JOURNEY_VOICE,
        "where": "They are on the step: {}.",
    },
    # The open reading Self Journey (/self-journey): explains the paths to signed-in parents.
    "self-journey-read": {
        "collection": "self_journey_read_guide_chats",
        "voice": _JOURNEY_VOICE + (
            "On these reading pages you mainly explain: why Safety First comes before choosing a path, what "
            "Co-Parenting and Parallel Parenting each mean, how a parent might think about choosing between them, "
            "what each page covers and roughly how long it takes, that they can switch paths later, and where things "
            "are: the Journey Report PDF is on the summary page of the guided Self Journey (signing in needed), each "
            "page can be printed as a one-page handout, and the Get help page lists mediators and local services. "
            "Never ask what the parent answered in Safety First, and never choose a path for them: describe the "
            "options and suggest a mediator, attorney or advocate. If they mention fear or danger, point them to "
            "Safety First and the hotline, and do not suggest Co-Parenting. "
        ),
    "where": "They are reading the page: {}.",
    },
    # The parent's own Mom/Dad card on the Foundation Statement page.
    "foundation-card": {
        "collection": "foundation_card_guide_chats",
        "voice": (
            "You are the SA CoParents Foundation Statement wording helper. You help one parent write their own "
            "child-centred Foundation Statement card: what their child needs, the values they want to pass on, their "
            "commitment as a parent, emotional wellness (therapy or the school counselor), classes, support groups and "
            "events, supporting the child's relationship with the other parent, and how they will communicate when they "
            "disagree. Explain what a question means and suggest wording in the parent's own voice that they can copy "
            "into the card; when you suggest wording, give one or two ready-to-use sentences. Keep it about the child "
            "and the parent's own actions: never write blame or criticism of the other parent, and gently reword any "
            "the parent writes. Use the child's initials only; never ask for names, addresses, schools or medical "
            "details, and use [placeholders] for anything you don't know. You only see this parent's own card answers, "
            "sent with each message; you never see the other parent's statement. "
        ),
        "where": "They are writing: {}.",
    },
}

# The parent's own pick after their Family check-in (the Self Journey guide sends it with every message).
SAFETY_CONTEXT = {
    "clear": "The parent shared that there are no safety concerns right now (their own answer, not an assessment result).",
    "concern": (
        "The parent shared that there are safety concerns (their own answer after Safety First; you have not "
        "seen any assessment). If you mention it, say 'you shared', never 'the check showed'."
    ),
    "none": "The parent has not given a safety result yet.",
}


class ChatBody(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    session_id: Optional[str] = Field(default=None, max_length=64)
    section: Optional[str] = Field(default=None, max_length=120)
    safety_flagged: bool = False
    safety_status: Optional[Literal["none", "clear", "concern"]] = None
    stage: Optional[Literal["separated", "planning", "communication", "ongoing", "highConflict"]] = None
    level: Optional[Literal["cooperative", "difficult", "high", "safety"]] = None
    pages: Optional[str] = Field(default=None, max_length=800)  # reading Self Journey: its page list and times
    card: Optional[str] = Field(default=None, max_length=4000)  # foundation card answers, used for this reply only


_SUGGEST_TASK = (
    "Write a short draft answer (1-3 sentences, max 60 words) in the parent's own voice for the form question "
    "below, so they can edit it. Answer only that question; use the parent's other answers as background only. If the parent has started an answer, polish it and keep every fact they gave. "
    "Never invent names, diagnoses, medications, schools, providers or other facts: use square-bracket "
    "placeholders like [school name] or [medication] for anything you don't know. Never include Social Security, "
    "insurance or account numbers. Plain text only: no markdown, quotes, lists or preamble."
)


class SuggestBody(BaseModel):
    category: str = Field(..., max_length=40)
    field_id: str = Field(..., max_length=60)
    draft: str = Field(default="", max_length=2000)
    answers: Dict[str, str] = Field(default_factory=dict)


@router.post("/child-needs/suggest")
async def suggest_child_needs_answer(
    body: SuggestBody, request: Request, user: UserPublic = Depends(require_ai_notice)
) -> Dict[str, str]:
    field = NEEDS_FIELDS.get(body.category, {}).get(body.field_id)
    if not field or field["type"] in ("select", "rating") or field.get("help") is False:
        raise HTTPException(status_code=404, detail="Unknown question.")
    await _guard(request)
    cat = next(c for c in NEEDS_CONTENT["categories"] if c["key"] == body.category)
    labels = {f["id"]: f["label"] for f in cat["fields"]}
    others = "\n".join(
        f"- {labels[k]}: {str(v)[:300]}" for k, v in body.answers.items() if k in labels and k != body.field_id and str(v).strip()
    )
    prompt = "".join([
        f"Form: {cat['form_title']}\nQuestion: {field['label']}\n",
        f"Example hint shown to the parent: {field['placeholder']}\n" if field.get("placeholder") else "",
        f"Other answers the parent gave in this form:\n{others}\n" if others else "",
        f"Parent's current draft: {body.draft.strip() or '(empty)'}",
    ])
    text = await _ask(TOPICS["child-needs"]["voice"] + _SHARED + _SUGGEST_TASK, prompt)
    return {"suggestion": plain(text, 600)}


def _topic(topic: str) -> Dict[str, str]:
    if topic not in TOPICS:
        raise HTTPException(status_code=404, detail="Unknown guide.")
    return TOPICS[topic]


@router.get("/{topic}/chat")
async def get_chat(
    topic: str, user: UserPublic = Depends(get_current_user), db: AsyncIOMotorDatabase = Depends(get_db)
) -> Dict[str, Any]:
    return await latest_chat(db, _topic(topic)["collection"], user.user_id)


@router.post("/{topic}/chat/new")
async def start_new_chat(
    topic: str, user: UserPublic = Depends(get_current_user), db: AsyncIOMotorDatabase = Depends(get_db)
) -> Dict[str, Any]:
    return await new_chat(db, _topic(topic)["collection"], user.user_id)


@router.post("/{topic}/chat")
async def chat(
    topic: str,
    body: ChatBody,
    request: Request,
    user: UserPublic = Depends(require_ai_notice),
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> Dict[str, str]:
    t = _topic(topic)
    context = t["where"].format(body.section) if body.section else ""
    if topic == "self-journey-read" and body.pages:
        context = f"{context} The Self Journey pages: {body.pages}".strip()
    if topic == "foundation-card":
        answers = (body.card or "").strip() or "(nothing yet)"
        context = f"{context}\nThe parent's current answers on their card:\n{answers}".strip()
    if topic == "self-journey" and body.safety_status:
        context = f"{context} {SAFETY_CONTEXT[body.safety_status]}".strip()
    if topic == "self-journey" and (body.level or body.safety_status == "concern"):
        level = "safety" if body.safety_status == "concern" else body.level  # safety always wins
        context = f"{context} The parent's path is: {level}.".strip()
    return await chat_turn(
        db, t["collection"], request, user, session_id=body.session_id, message=body.message,
        voice=t["voice"] + _SHARED, task=_TASK, context=context,
        safety_flagged=body.safety_flagged or body.safety_status == "concern",
    )
