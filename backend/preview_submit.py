"""Submits a parent's shared proposals (never the private statement) to the preview API for one test case.

Reads PREVIEW_ENDPOINT, MOTHER_TOKEN, FATHER_TOKEN and INTEGRATION_SHARED_SECRET from the environment; they are never
hardcoded, logged or returned. Each statement goes with its own parent's token (mother -> MOTHER_TOKEN, father ->
FATHER_TOKEN); any other parent value is rejected.
Format: the signed bearer request first (HMAC-SHA256 of "<timestamp>.<body>"); if that is refused, one retry in
SA CoParents Align's confirmed case-update format (x-integration-key header, token in the body, no case or parent).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, Tuple

import httpx

CASE_ID = "SA-26-AGR-VXZC7F"
ENV_KEYS = ("PREVIEW_ENDPOINT", "MOTHER_TOKEN", "FATHER_TOKEN", "INTEGRATION_SHARED_SECRET")
TITLES = {"mother": "Mother's Foundation Statement", "father": "Father's Foundation Statement"}
REFUSED = {400, 401, 403, 404, 405, 409, 415, 422}
MAX_CONTENT = 5000


def configured() -> bool:
    return all(os.environ.get(k) for k in ENV_KEYS) and os.environ["PREVIEW_ENDPOINT"].strip().lower().startswith("https://")


def _config() -> Tuple[str, Dict[str, str], bytes]:
    tokens = {"mother": os.environ["MOTHER_TOKEN"], "father": os.environ["FATHER_TOKEN"]}
    return os.environ["PREVIEW_ENDPOINT"], tokens, os.environ["INTEGRATION_SHARED_SECRET"].encode()


def statement_text(statement: Dict[str, Any]) -> str:
    answers = statement.get("answers") or {}
    lines = [f"{k}: {'yes' if v is True else v}" for k, v in answers.items() if v not in (None, "", False)]
    return "\n".join(lines)[:MAX_CONTENT]


def _signed_request(parent: str, statement: Dict[str, Any], token: str, secret: bytes):
    body = json.dumps({"case": CASE_ID, "parent": parent, "statement": statement})
    ts = str(int(time.time()))
    sig = hmac.new(secret, f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    headers = {"Authorization": f"Bearer {token}", "X-Timestamp": ts, "X-Signature": sig,
               "Content-Type": "application/json"}
    return body, headers


def _align_request(parent: str, statement: Dict[str, Any], token: str, secret: bytes):
    fs = {"title": TITLES[parent], "content": statement_text(statement)}
    if statement.get("signed_at"):
        fs["completed_at"] = statement["signed_at"]
    body = json.dumps({"token": token, "status": "foundation", "foundation_statement": fs})
    return body, {"x-integration-key": secret.decode(), "Content-Type": "application/json"}


def _safe_reply(r: httpx.Response, hide: Tuple[str, ...]) -> str:
    text = r.text[:300]
    for h in hide:
        if h:
            text = text.replace(h, "[hidden]")
    return text


async def submit_statement(parent: str, statement: Dict[str, Any]) -> Dict[str, Any]:
    if parent not in TITLES:
        raise ValueError("parent must be 'mother' or 'father'")
    endpoint, tokens, secret = _config()
    hide = (tokens["mother"], tokens["father"], secret.decode())
    attempts = []
    async with httpx.AsyncClient(timeout=15) as client:
        for fmt, build in (("signed", _signed_request), ("align", _align_request)):
            body, headers = build(parent, statement, tokens[parent], secret)
            r = await client.post(endpoint, content=body, headers=headers)
            attempts.append({"format": fmt, "status": r.status_code})
            if r.status_code < 300:
                return {"ok": True, "format": fmt, "attempts": attempts, "reply": _safe_reply(r, hide)}
            if r.status_code not in REFUSED:
                break
    return {"ok": False, "format": None, "attempts": attempts, "reply": _safe_reply(r, hide)}
