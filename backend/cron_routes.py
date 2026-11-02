"""Platform cron webhook endpoints — iter223.

Handlers for the schedules declared in ``.emergent/crons.yml``. Each
endpoint:

* reads ``WEBHOOK_CRON_SECRET`` from backend env
* verifies ``Authorization: Bearer <secret>`` in constant time
* enqueues the real work as a background task
* returns 2xx immediately (< 5 s bound enforced by the dispatcher)
"""
from __future__ import annotations

import hmac
import logging
import os
from datetime import datetime
from typing import Any, Dict, Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Request

from auth import get_db


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/cron", tags=["cron"])


def _cron_secret() -> str:
    return (os.environ.get("WEBHOOK_CRON_SECRET") or "").strip()


def _verify_cron_auth(authorization: Optional[str]) -> None:
    secret = _cron_secret()
    if not secret:
        # If the platform secret isn't configured, refuse every call
        # rather than leak an accidentally-open cron endpoint.
        raise HTTPException(status_code=401, detail="cron secret not configured")
    provided = ""
    if authorization and authorization.lower().startswith("bearer "):
        provided = authorization.split(None, 1)[1].strip()
    if not provided or not hmac.compare_digest(provided, secret):
        raise HTTPException(status_code=401, detail="invalid cron auth")


@router.post("/guided-draft-nudge")
async def guided_draft_nudge_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Weekly nudge to parents with stale Guided Journey drafts.

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)

    # Idempotency key — dispatcher provides X-Webhook-Id. We don't
    # need to hard-block dupes here because the underlying sweep uses
    # a per-parent-per-week dedupe collection.
    run_id = request.headers.get("X-Webhook-Id") or "manual"

    from guided_draft_nudge import send_guided_draft_nudges

    portal_url = os.environ.get("PORTAL_PUBLIC_URL") or None

    async def _run() -> None:
        try:
            stats = await send_guided_draft_nudges(db, portal_url=portal_url)
            logger.info(
                "guided-draft-nudge cron run_id=%s stats=%s", run_id, stats
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception(
                "guided-draft-nudge cron run_id=%s failed: %s", run_id, exc
            )

    background.add_task(_run)
    return {"ok": True, "run_id": run_id, "enqueued": "guided-draft-nudge"}


@router.post("/nudge-digest")
async def nudge_digest_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Weekly admin digest of last week's Guided Journey nudge batch.

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)
    run_id = request.headers.get("X-Webhook-Id") or "manual"

    from guided_draft_digest import send_nudge_digest

    async def _run() -> None:
        try:
            stats = await send_nudge_digest(db)
            logger.info(
                "nudge-digest cron run_id=%s stats=%s", run_id, stats
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception(
                "nudge-digest cron run_id=%s failed: %s", run_id, exc
            )

    background.add_task(_run)
    return {"ok": True, "run_id": run_id, "enqueued": "nudge-digest"}


@router.post("/self-assessment-reminders")
async def self_assessment_reminders_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Daily sweep (Self-Assessment retake EMAILS are off: in-app reminder on the Journey page only).

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)
    # Dedupe lives in `self_assessment_reminders` (one sent row per entry + kind).
    run_id = request.headers.get("X-Webhook-Id") or "manual"

    from amendment_reminders import send_amendment_reminders, send_proposal_reminders
    from court_agreement_alerts import flush_all
    from professional_digest import send_professional_digests
    from requested_reminders import send_requested_reminders

    async def _run() -> None:
        # No Self-Assessment retake emails: a co-parent could see them on a shared or monitored inbox.
        # Mondays (Central): weekly reminder for requested-but-unfinished Court-page assessments (5-cron limit).
        if datetime.now(ZoneInfo("America/Chicago")).weekday() == 0:
            try:
                logger.info("requested reminders run_id=%s stats=%s", run_id, await send_requested_reminders(db))
            except Exception as exc:  # noqa: BLE001
                logger.exception("requested reminders run_id=%s failed: %s", run_id, exc)
            try:
                logger.info("professional digest run_id=%s stats=%s", run_id, await send_professional_digests(db))
            except Exception as exc:  # noqa: BLE001
                logger.exception("professional digest run_id=%s failed: %s", run_id, exc)
        # Daily backstop (app is at the 5-cron limit): send agreement alerts queued inside a 6-hour window.
        try:
            logger.info("agreement alerts flushed run_id=%s sent=%s", run_id, await flush_all(db))
        except Exception as exc:  # noqa: BLE001
            logger.exception("agreement alert flush run_id=%s failed: %s", run_id, exc)
        # Once per amendment: a reminder to both parents when it has waited a week for signatures.
        try:
            logger.info("amendment reminders run_id=%s stats=%s", run_id, await send_amendment_reminders(db))
        except Exception as exc:  # noqa: BLE001
            logger.exception("amendment reminders run_id=%s failed: %s", run_id, exc)
        # Once per agreement: a week after one parent started it, a reminder to the parent who hasn't added proposals.
        try:
            logger.info("proposal reminders run_id=%s stats=%s", run_id, await send_proposal_reminders(db))
        except Exception as exc:  # noqa: BLE001
            logger.exception("proposal reminders run_id=%s failed: %s", run_id, exc)

    background.add_task(_run)
    return {"ok": True, "run_id": run_id, "enqueued": "self-assessment-reminders"}


@router.post("/release-check")
async def release_check_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Daily smoke check of key pages + PDFs on the live app; emails admins on failure.

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)
    run_id = request.headers.get("X-Webhook-Id") or "manual"

    from release_check import origin_from_request, remember_origin, run_release_check

    origin = origin_from_request(request)
    await remember_origin(db, origin)

    async def _run() -> None:
        try:
            await run_release_check(db, base_url=origin, trigger="daily")
        except Exception as exc:  # noqa: BLE001
            logger.exception("release-check cron run_id=%s failed: %s", run_id, exc)
        try:
            from guest_cleanup import purge_expired_guests

            await purge_expired_guests(db)
        except Exception as exc:  # noqa: BLE001
            logger.exception("guest cleanup run_id=%s failed: %s", run_id, exc)

    background.add_task(_run)
    return {"ok": True, "run_id": run_id, "enqueued": "release-check"}


@router.post("/align-live-check")
async def align_live_check_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Hourly: is sacoparentsalign.com answering again? Emails the owner once, the first time it is.

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)
    run_id = request.headers.get("X-Webhook-Id") or "manual"
    from align_live_check import run_check

    async def _run() -> None:
        try:
            await run_check(db)
        except Exception as exc:  # noqa: BLE001
            logger.exception("align-live-check cron run_id=%s failed: %s", run_id, exc)
        try:
            from safety_review_alerts import escalate_red
            logger.info("red review escalation run_id=%s stats=%s", run_id, await escalate_red(db))
        except Exception as exc:  # noqa: BLE001
            logger.exception("red review escalation run_id=%s failed: %s", run_id, exc)

    background.add_task(_run)
    return {"ok": True, "run_id": run_id, "enqueued": "align-live-check"}


@router.post("/self-journey-weekly-note")
async def self_journey_weekly_note_cron(
    background: BackgroundTasks,
    request: Request,
    authorization: Optional[str] = Header(default=None),
    db=Depends(get_db),
) -> Dict[str, Any]:
    """Sunday 5pm Central: gentle note to parents who made Self Journey progress this week.

    # Cron endpoints must ack 2xx immediately; enqueue/background the actual work.
    """
    _verify_cron_auth(authorization)
    # Stopped at the founder's request: progress is shown only inside the app (shared / monitored inboxes).
    run_id = request.headers.get("X-Webhook-Id") or "manual"
    logger.info("self-journey-weekly-note cron run_id=%s skipped (emails stopped)", run_id)
    return {"ok": True, "run_id": run_id, "enqueued": None, "stopped": True}
