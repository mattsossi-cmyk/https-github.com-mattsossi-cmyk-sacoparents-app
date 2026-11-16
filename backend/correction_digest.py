"""Daily digest to professionals while any parent correction request on a draft Legal Lens Report is still open.
Runs inside the follow-up-reminder cron. Only case codes, parent labels, topics and waiting times are emailed — never a parent's words."""
from datetime import datetime, timezone
from html import escape

from core import _parse_iso, app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email

JOB = "correction-digest-sent"


def _days(iso: str | None, now: datetime) -> int:
    try:
        return max(0, (now - _parse_iso(iso)).days)
    except Exception:
        return 0


def _row(doc: dict, c: dict, now: datetime) -> str:
    d = _days(c.get("created_at"), now)
    when = "today" if d == 0 else f"{d} day{'s' if d != 1 else ''} waiting"
    return (f'<li><b>{escape(doc.get("case_code") or doc["id"][:8])}</b> · {escape(c.get("parent") or "Parent")} · {escape(c.get("topic") or "")} '
            f'<span style="color:#8a5a00">({when})</span> — <a href="{app_url()}/cases/{doc["id"]}/legal-report">open the builder</a></li>')


def _html(pro: dict, rows: list[str]) -> str:
    n = len(rows)
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
            f"<p>Hi {escape(pro.get('name') or 'there')},</p>"
            f"<p>{n} parent correction request{'s are' if n != 1 else ' is'} waiting on your draft Legal Lens Report{'s' if n != 1 else ''}. "
            "Each one must be marked applied or declined (with a short note to the parent) before the report can be signed.</p>"
            f"<ul>{''.join(rows)}</ul>"
            f'<p><a href="{app_url()}/dashboard" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 24px;text-decoration:none;border-radius:6px">Open my dashboard</a></p>'
            f'<p style="font-size:12px;color:#888">Daily reminder from {escape(EMAIL_FROM_NAME)} while any request stays open; it stops as soon as every request is answered. '
            "Parents' words are never included in email - read each request in the Report Builder.</p></td></tr></table>")


async def open_requests_by_pro(now: datetime) -> dict[str, list[str]]:
    from lens_v3 import corrections_view
    reps = await db.professional_reports.find({"format": "lens_v3", "status": "draft", "corrections.status": "open"}, {"_id": 0}).to_list(2000)
    if not reps:
        return {}
    docs = {d["id"]: d async for d in db.joint_reports.find({"id": {"$in": [r["case_id"] for r in reps]}, "archived": {"$ne": True}}, {"_id": 0})}
    by_pro: dict[str, list[str]] = {}
    for rep in reps:
        doc = docs.get(rep["case_id"])
        pro_id = doc and (doc.get("professional_id") or doc.get("created_by"))
        if not pro_id:
            continue
        for c in corrections_view(rep, doc):
            if c.get("status") == "open":
                by_pro.setdefault(pro_id, []).append(_row(doc, c, now))
    return by_pro


async def run_correction_digests(now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    today = now.date().isoformat()
    sent = 0
    for pro_id, rows in (await open_requests_by_pro(now)).items():
        if await db.cron_runs.find_one({"job": JOB, "pro_id": pro_id, "day": today}):
            continue
        pro = await db.users.find_one({"_id": pro_id}, {"email": 1, "name": 1, "role": 1})
        if not pro or not pro.get("email"):
            continue
        try:
            await send_email(to=pro["email"], subject=f"{len(rows)} parent correction request{'s' if len(rows) != 1 else ''} waiting - {EMAIL_FROM_NAME}", html=_html(pro, rows))
            await db.cron_runs.insert_one({"job": JOB, "pro_id": pro_id, "day": today, "count": len(rows), "at": now.isoformat()})
            sent += 1
        except Exception:
            logger.warning(f"Correction digest not sent to {pro['email']}")
    return sent
