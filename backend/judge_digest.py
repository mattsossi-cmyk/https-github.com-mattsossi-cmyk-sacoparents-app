"""Monday judicial digest: every referred case's stage, hearing date, unanswered court messages, and parents who have not
confirmed the court-referred notices or opened the professional's messages within a week."""
from datetime import date, datetime, timedelta, timezone
from html import escape

from court_workflow import STAGES, court_stage, hearing_alert, hearing_overdue

ATTENTION_DAYS = 7


def _last_unanswered(msgs: list[dict]) -> dict | None:
    """The judge's latest message when the professional has not replied after it."""
    if not msgs:
        return None
    last = msgs[-1]
    return last if last["from_role"] == "court" else None


def parent_attention(case: dict | None, unopened: dict | None, today: datetime | None = None) -> list[str]:
    """Procedural flags only: 'Parent A has not confirmed the notices (joined 9 days ago)', 'Parent B has not opened the professional's messages for 8 days'."""
    if not case or case.get("closed_at") or case.get("archived"):
        return []
    now = today or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=ATTENTION_DAYS)).isoformat()
    out = []
    for role in ("a", "b"):
        p = (case.get("participants") or {}).get(role) or {}
        joined_at = p.get("accepted_at") or p.get("joined_at")
        if p.get("user_id") and joined_at and joined_at <= cutoff and not ((case.get("court_notice_ack") or {}).get(role)) and case.get("court_referral_id"):
            days = max(ATTENTION_DAYS, (now - datetime.fromisoformat(joined_at)).days)
            out.append(f"Parent {role.upper()} has not confirmed the court-referred notices (joined {days} days ago)")
        oldest = (unopened or {}).get(role)
        if oldest and oldest <= cutoff:
            out.append(f"Parent {role.upper()} has not opened the professional's messages for {(now - datetime.fromisoformat(oldest)).days} days")
    return out


def _row_html(x: dict, case: dict | None, unanswered: dict | None, attention: list[str], app_url: str) -> str:
    stage = court_stage(case)["label"] if case else ("Declined" if x["status"] == "declined" else STAGES[0])
    if x.get("status") == "closed":
        stage = "Closed by professional"
    hd = x.get("hearing_date") or "—"
    flag = f' <span style="color:#b91c1c;font-weight:bold">{escape(hearing_alert(x)["text"]) if hearing_alert(x) else "OVERDUE"}</span>' if hearing_overdue(x) else ""
    unans = f"Unanswered since {unanswered['at'][:10]}" if unanswered else "—"
    att = "<br>".join(f'<span style="color:#92400e">{escape(a, quote=False)}</span>' for a in attention) or "—"
    return (f'<tr><td style="padding:6px 8px;border-bottom:1px solid #eee"><a href="{app_url}/court/case/{x["id"]}" style="color:#5B2A86;font-weight:bold">Cause No. {escape(x.get("cause_number", ""))}</a>'
            f'<br><span style="font-size:11px;color:#888">{escape(x.get("case_code") or "")}</span></td>'
            f'<td style="padding:6px 8px;border-bottom:1px solid #eee">{escape(x.get("professional_name", ""))}</td>'
            f'<td style="padding:6px 8px;border-bottom:1px solid #eee">{escape(stage)}</td>'
            f'<td style="padding:6px 8px;border-bottom:1px solid #eee">{escape(hd)}{flag}</td>'
            f'<td style="padding:6px 8px;border-bottom:1px solid #eee">{escape(unans)}</td>'
            f'<td style="padding:6px 8px;border-bottom:1px solid #eee;font-size:12px">{att}</td></tr>')


def build_digest(judge: dict, refs: list[dict], cases: dict, threads: dict, app_url: str, from_name: str, unopened: dict | None = None) -> dict:
    """Returns {"subject", "html", "counts"} for one judge. unopened = {case_id: {role: oldest unread professional message ISO}}."""
    rows, overdue, unanswered_n, attention_n = [], 0, 0, 0
    for x in refs:
        unans = _last_unanswered(threads.get(x["id"], []))
        unanswered_n += bool(unans)
        overdue += hearing_overdue(x)
        case = cases.get(x.get("case_id") or "")
        att = parent_attention(case, (unopened or {}).get(x.get("case_id") or ""))
        attention_n += len(att)
        rows.append(_row_html(x, case, unans, att, app_url))
    week = date.today().isoformat()
    headline = (f"{len(refs)} referred case{'s' if len(refs) != 1 else ''} · {overdue} hearing{'s' if overdue != 1 else ''} within 7 days awaiting submission · "
                f"{unanswered_n} court message{'s' if unanswered_n != 1 else ''} unanswered · {attention_n} parent item{'s' if attention_n != 1 else ''} needing attention")
    html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#222">'
            f"<p>Your Honor,</p><p>Weekly Judicial Portal digest for {escape(judge.get('name', ''))} — week of {week}.</p>"
            f'<p style="font-weight:bold">{headline}</p>'
            '<table style="border-collapse:collapse;width:100%;font-size:13px"><thead><tr style="background:#f3eefa;text-align:left">'
            '<th style="padding:6px 8px">Case</th><th style="padding:6px 8px">Professional</th><th style="padding:6px 8px">Stage</th><th style="padding:6px 8px">Hearing</th><th style="padding:6px 8px">Court messages</th><th style="padding:6px 8px">Parent attention (7+ days)</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
            f'<p><a href="{app_url}/court-dashboard" style="color:#5B2A86">Open the Judicial Portal</a></p>'
            '<p style="font-size:12px;color:#888">Procedural status only: whether a parent has confirmed the court-referred notices or opened the professional\'s messages. '
            'No message content or parent answers are included. SA CoParents Align makes no determination of credibility, parenting fitness, or legal conclusions.</p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(from_name)}.</p></td></tr></table>')
    return {"subject": f"Judicial Portal weekly digest - {len(refs)} referred case{'s' if len(refs) != 1 else ''}", "html": html,
            "counts": {"cases": len(refs), "overdue": overdue, "unanswered": unanswered_n, "attention": attention_n}}


async def unopened_by_case(db, case_ids: list[str]) -> dict:
    """{case_id: {role: oldest unread professional message ISO}}."""
    out: dict = {}
    if not case_ids:
        return out
    pipeline = [{"$match": {"case_id": {"$in": case_ids}, "from": "professional", "read_at": None}},
                {"$group": {"_id": {"c": "$case_id", "t": "$thread"}, "oldest": {"$min": "$at"}}}]
    async for row in db.parent_messages.aggregate(pipeline):
        out.setdefault(row["_id"]["c"], {})[row["_id"]["t"]] = row["oldest"]
    return out


async def run_judge_digests(db, send_email, app_url, email_from_name, logger) -> int:
    """One email per approved judge who has at least one open (non-declined) referral."""
    judges = await db.users.find({"role": "judge", "approved": True}, {"_id": 1, "name": 1, "email": 1}).to_list(1000)
    sent = 0
    for j in judges:
        refs = await db.court_referrals.find({"judge_id": j["_id"], "status": {"$ne": "declined"}}, {"_id": 0}).sort("created_at", -1).to_list(300)
        if not refs or not j.get("email"):
            continue
        case_ids = [x["case_id"] for x in refs if x.get("case_id")]
        cases = {c["id"]: c async for c in db.joint_reports.find({"id": {"$in": case_ids}}, {"_id": 0})} if case_ids else {}
        if case_ids:  # older cases have no participants.joined_at — fall back to the invitation's accepted_at
            async for inv in db.invitations.find({"report_id": {"$in": case_ids}, "status": "accepted"}, {"_id": 0, "report_id": 1, "role": 1, "accepted_at": 1}):
                p = ((cases.get(inv["report_id"]) or {}).get("participants") or {}).get(inv.get("role")) or {}
                if p and not p.get("joined_at") and inv.get("accepted_at"):
                    p["joined_at"] = inv["accepted_at"]
        threads: dict = {}
        async for m in db.court_messages.find({"referral_id": {"$in": [x["id"] for x in refs]}}, {"_id": 0}).sort("at", 1):
            threads.setdefault(m["referral_id"], []).append(m)
        d = build_digest(j, refs, cases, threads, app_url(), email_from_name, await unopened_by_case(db, case_ids))
        try:
            await send_email(to=j["email"], subject=d["subject"], html=d["html"], kind="judge_digest", to_role="Court")
            sent += 1
        except Exception as exc:
            logger.warning("judge digest failed for %s: %s", j["_id"], exc)
    return sent
