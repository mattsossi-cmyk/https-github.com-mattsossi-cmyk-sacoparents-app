"""Read aloud in the Shimmer voice (OpenAI TTS via the Emergent LLM key) for the Self Journey chat boxes, page Listen
buttons and the three assessment results pages. Sent here: public page text, guide answers (ready-made, or written by
the same AI provider) and a parent's own assessment result wording (the parent is told on screen). Never a private
statement or the Safety First result (that stays on the phone's own voice). Nothing is saved: audio is cached in memory
only. Open to visitors (the reading Self Journey needs no account), so it is capped by size, per visitor and overall.
"""
from __future__ import annotations

import hashlib
import os
import re
import time
from collections import OrderedDict, defaultdict, deque

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/read-aloud", tags=["read-aloud"])

VOICE, MODEL = "shimmer", "tts-1"
MAX_CHARS = 1500
LIMIT, WINDOW = 60, 600  # new (uncached) texts per visitor per 10 minutes
GLOBAL_LIMIT = 600  # new texts for everyone per 10 minutes, in case a visitor hides behind changing headers
_CACHE: "OrderedDict[str, bytes]" = OrderedDict()
_CACHE_SIZE = 300
_HITS: "defaultdict[str, deque]" = defaultdict(deque)
_ALL: deque = deque()


class SpeakIn(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_CHARS)


SPOKEN = [(r"\b988\b", "9 8 8"), (r"\b911\b", "9 1 1"), (r"1-800-799-7233|800-799-7233", "1 800, 7 9 9, 72 33"),
          (r"\b88788\b", "8 8 7 8 8")]


def _clean(text: str) -> str:
    text = re.sub(r"[→↗›‹▶■✓☰⏱★]", " ", text)
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", " ", text)
    for pattern, said in SPOKEN:
        text = re.sub(pattern, said, text)
    return re.sub(r"\s+", " ", text).strip()


def _limited(request: Request) -> bool:
    who = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip() or (request.client.host if request.client else "?")
    now = time.monotonic()
    for key in [k for k, q in _HITS.items() if not q or now - q[-1] > WINDOW]:
        del _HITS[key]
    while _ALL and now - _ALL[0] > WINDOW:
        _ALL.popleft()
    hits = _HITS[who]
    while hits and now - hits[0] > WINDOW:
        hits.popleft()
    if len(hits) >= LIMIT or len(_ALL) >= GLOBAL_LIMIT:
        return True
    hits.append(now)
    _ALL.append(now)
    return False


@router.post("/speak")
async def speak(body: SpeakIn, request: Request):
    text = _clean(body.text)
    if not text:
        raise HTTPException(400, "Nothing to read.")
    key = hashlib.sha256(text.encode()).hexdigest()
    audio = _CACHE.get(key)
    if audio is None:
        if _limited(request):
            raise HTTPException(429, "Too many requests. Please try again in a few minutes.")
        from emergentintegrations.llm.openai import OpenAITextToSpeech
        try:
            audio = await OpenAITextToSpeech(api_key=os.environ["EMERGENT_LLM_KEY"]).generate_speech(
                text=text, model=MODEL, voice=VOICE, response_format="mp3")
        except Exception as exc:  # noqa: BLE001 — the browser falls back to the device voice
            raise HTTPException(503, "The reading voice isn't available right now.") from exc
        _CACHE[key] = audio
        if len(_CACHE) > _CACHE_SIZE:
            _CACHE.popitem(last=False)
    else:
        _CACHE.move_to_end(key)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "private, max-age=86400"})
