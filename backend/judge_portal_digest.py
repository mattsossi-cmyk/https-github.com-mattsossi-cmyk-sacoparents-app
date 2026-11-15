"""Weekly in-portal digest for judges: every referred case grouped by hearing date, with this week's filings, unsigned
Important Notices and orders still awaiting acceptance. Procedural status only — never message text or parent answers.
Snapshot stored per judge per ISO week (court_digests) by the Monday cron; the portal can also rebuild it on demand."""
import uuid
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from core import db
from court_workflow import hearing_alert, referral_stage

BUCKETS = (("week", "Hearing within 7 days"), ("month", "Hearing within 30 days"), ("later", "Later hearings"), ("past", "Hearing date passed"), ("none", "No hearing date set"))


def _bucket(hd: str | None, today: date) -> str:
    if not hd:
        return "none"
    try:
        d = date.fromisoformat(hd[:10])
    except ValueError:
        return "none"
    days = (d - today).days
    return "past" if days < 0 else "week" if days <= 7 else "month" if days <= 30 else "later"


def _unsigned(case: dict | None) -> list[str]:
    """Parents who have not signed the current Important Notices (same rule as the judge's 'A signed · B not signed' badge)."""
    if not case or case.get("closed_at"):
        return []
    acks = case.get("court_notice_ack") or {}
    return [r.upper() for r in ("a", "b") if not acks.get(r)]


def _row(x: dict, case: dict | None, since: str) -> dict:
    filed = x.get("filed_report") or {}
    subs = [s for s in ((case or {}).get("court_submissions") or []) if (s.get("at") or "") >= since]
    return {"ref_id": x["id"], "cause_number": x.get("cause_number"), "case_code": x.get("case_code") or (case or {}).get("case_code"), "professional_name": x.get("professional_name"),
            "hearing_date": x.get("hearing_date") or None, "hearing_alert": hearing_alert(x), "stage": referral_stage(x, case).get("label"), "status": x.get("status"),
            "filed_this_week": bool(filed.get("filed_at") and filed["filed_at"] >= since) or bool(subs), "filed_at": filed.get("filed_at"),
            "unsigned_notices": _unsigned(case), "pending_acceptance": x.get("status") == "pending", "protective_order": bool(x.get("protective_order")),
            "parents_joined": sum(1 for r in ("a", "b") if (((case or {}).get("participants") or {}).get(r) or {}).get("user_id"))}


async def build_portal_digest(judge_id: str) -> dict:
    now = datetime.now(timezone.utc)
    today = now.date()
    since = (now - timedelta(days=7)).isoformat()
    refs = await db.court_referrals.find({"judge_id": judge_id, "status": {"$ne": "declined"}}, {"_id": 0}).sort("hearing_date", 1).to_list(300)
    case_ids = [x["case_id"] for x in refs if x.get("case_id")]
    cases = {c["id"]: c async for c in db.joint_reports.find({"id": {"$in": case_ids}}, {"_id": 0, "participants": 1, "court_notice_ack": 1, "court_submissions": 1, "case_code": 1, "id": 1, "closed_at": 1, "responses": 1, "report_generated_at": 1, "professional_statement": 1, "court_referral_id": 1, "status": 1, "invites_sent_at": 1})} if case_ids else {}
    rows = [_row(x, cases.get(x.get("case_id") or ""), since) for x in refs]
    groups = []
    for key, label in BUCKETS:
        items = sorted([r for r in rows if _bucket(r["hearing_date"], today) == key], key=lambda r: (r["hearing_date"] or "9999", r["cause_number"] or ""))
        if items:
            groups.append({"key": key, "label": label, "items": items})
    totals = {"cases": len(rows), "hearings_7d": sum(1 for r in rows if _bucket(r["hearing_date"], today) == "week"), "not_filed_7d": sum(1 for r in rows if r["hearing_alert"]), "filed_this_week": sum(1 for r in rows if r["filed_this_week"]),
              "unsigned_notices": sum(len(r["unsigned_notices"]) for r in rows), "pending_acceptance": sum(1 for r in rows if r["pending_acceptance"])}
    monday = today - timedelta(days=today.weekday())
    return {"week": monday.isoformat(), "built_at": now.isoformat(), "totals": totals, "groups": groups}


async def store_weekly_digests() -> int:
    """Monday cron: snapshot every approved judge's digest for this week and drop one in-portal notification (idempotent per week)."""
    monday = (date.today() - timedelta(days=date.today().weekday())).isoformat()
    n = 0
    async for j in db.users.find({"role": "judge", "approved": True}, {"_id": 1}):
        if not await db.court_referrals.count_documents({"judge_id": j["_id"], "status": {"$ne": "declined"}}):
            continue
        d = await build_portal_digest(j["_id"])
        await db.court_digests.update_one({"judge_id": j["_id"], "week": monday}, {"$set": {"digest": d, "built_at": d["built_at"], "source": "cron"}}, upsert=True)
        t = d["totals"]
        await db.court_notifications.update_one({"judge_id": j["_id"], "kind": "weekly_digest", "week": monday},
                                                {"$setOnInsert": {"id": str(uuid.uuid4()), "judge_id": j["_id"], "ref_id": None, "kind": "weekly_digest", "week": monday, "at": d["built_at"], "read_at": None,
                                                                  "text": f"Your weekly digest is ready: {t['cases']} case(s) · {t['hearings_7d']} hearing(s) within 7 days · {t['filed_this_week']} filed this week · {t['unsigned_notices']} unsigned notice(s) · {t['pending_acceptance']} awaiting acceptance."}}, upsert=True)
        n += 1
    return n


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    def _judge(user: dict) -> None:
        if user.get("role") != "judge":
            raise HTTPException(status_code=403, detail="Court users only")

    async def _live(user: dict, source: str) -> dict:
        """Always live (new referrals and filings appear at once); the Monday cron snapshot time rides along for the label."""
        d = await build_portal_digest(user["_id"])
        snap = await db.court_digests.find_one({"judge_id": user["_id"], "week": d["week"], "source": "cron"}, {"_id": 0, "built_at": 1})
        return {**d, "source": source, "snapshot_at": (snap or {}).get("built_at")}

    @r.get("/court-dashboard/digest")
    async def get_digest(user=Depends(get_current_user)):
        _judge(user)
        return await _live(user, "live")

    @r.post("/court-dashboard/digest/refresh")
    async def refresh_digest(user=Depends(get_current_user)):
        _judge(user)
        return await _live(user, "refreshed")

    return r
