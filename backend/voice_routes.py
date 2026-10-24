"""Voice typing: a short recording becomes text for the parent to check. The audio is never saved or logged."""
from __future__ import annotations

import io
import logging
import os

from emergentintegrations.llm.openai import OpenAISpeechToText
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from ai_notice_routes import require_ai_notice
from models import UserPublic

router = APIRouter(prefix="/voice", tags=["voice"])
log = logging.getLogger(__name__)

MAX_BYTES = 10 * 1024 * 1024
EXTENSIONS = {"webm": "webm", "mp4": "mp4", "m4a": "m4a", "mpeg": "mp3", "mp3": "mp3", "wav": "wav", "x-m4a": "m4a", "aac": "m4a"}


def _extension(content_type: str) -> str:
    sub = (content_type or "").split(";")[0].strip().lower()
    if not sub.startswith("audio/"):
        raise HTTPException(status_code=415, detail="Please send a voice recording.")
    ext = EXTENSIONS.get(sub.split("/", 1)[1])
    if not ext:
        raise HTTPException(status_code=415, detail="This recording format isn't supported. Please type instead.")
    return ext


@router.post("/transcribe")
async def transcribe(audio: UploadFile = File(...), current: UserPublic = Depends(require_ai_notice)):
    ext = _extension(audio.content_type)
    data = await audio.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="That recording is too long. Please keep it under 2 minutes.")
    if len(data) < 500:
        raise HTTPException(status_code=422, detail="We didn't hear anything. Please try again.")
    buf = io.BytesIO(data)
    buf.name = f"voice.{ext}"
    try:
        stt = OpenAISpeechToText(api_key=os.environ["EMERGENT_LLM_KEY"])
        result = await stt.transcribe(file=buf, model="whisper-1", response_format="json", language="en")
    except Exception as exc:  # provider or format failure; never log the audio or words
        log.warning("voice transcribe failed: %s", type(exc).__name__)
        raise HTTPException(status_code=502, detail="We couldn't turn that into words. Please try again or type instead.")
    finally:
        buf.close()
        del data
    return {"text": (getattr(result, "text", "") or "").strip()}
