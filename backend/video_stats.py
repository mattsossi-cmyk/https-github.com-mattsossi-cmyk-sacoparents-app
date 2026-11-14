"""Anonymous watch counters for the narrated overview video + an OG-tagged share page for /overview + weekly admin digest.
No user id, IP, cookie or user agent is stored: each event is {video, page, event, day}; each share-link visit is {video, kind, day}."""
import os
import re
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from core import app_url

CAPTIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "captions")

VIDEOS = {"align-overview", "judge-walkthrough", "court-ordered-parents"}
PAGES = {"landing", "dashboard", "overview", "court-dashboard", "court-ordered", "parent-dashboard"}
EVENTS = ("play", "q25", "q50", "q75", "complete")
PAGE_LABEL = {"landing": "Landing page", "dashboard": "Dashboard", "overview": "/overview page", "court-dashboard": "Judicial Portal (judge walkthrough)", "court-ordered": "/court-ordered (parents' explainer)", "parent-dashboard": "Parent dashboard (parents' explainer)", "total": "All pages"}
# link-preview fetchers (LinkedIn, Facebook, Slack, X, iMessage...) are counted apart from people; the UA string itself is never stored
BOT_RE = re.compile(r"bot|crawl|spider|slurp|preview|embed|facebookexternalhit|linkedin|twitter|slack|whatsapp|telegram|discord|skype|pinterest|curl|wget|python-requests|httpx|headless", re.I)
SHARE_KINDS = ("visitor", "preview_bot", "bio_link")
ARRIVAL_SOURCES = {"go": "bio_link"}  # /go (Instagram bio short link) -> counted as bio_link arrivals
SHARE = {"align-overview": {"title": "SA CoParents Align — how it works, in under two minutes",
                            "description": "Two private parent assessments become one child-focused Joint Report, with the professional in control from start to finish. Built for San Antonio family professionals.",
                            "image": "/overview-og.jpg", "path": "/overview"}}


class VideoEventIn(BaseModel):
    video: str
    page: str
    event: str


class ArrivalIn(BaseModel):
    source: str


async def _table(db, match: dict) -> dict:
    rows = await db.video_events.aggregate([{"$match": match}, {"$group": {"_id": {"page": "$page", "event": "$event"}, "n": {"$sum": 1}}}]).to_list(200)
    table = {p: {e: 0 for e in EVENTS} for p in sorted(PAGES)}
    for row in rows:
        table[row["_id"]["page"]][row["_id"]["event"]] = row["n"]
    table["total"] = {e: sum(table[p][e] for p in PAGES) for e in EVENTS}
    return table


def _since(days: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")


async def _share_counts(db, match: dict) -> dict:
    rows = await db.share_visits.aggregate([{"$match": match}, {"$group": {"_id": "$kind", "n": {"$sum": 1}}}]).to_list(10)
    out = {k: 0 for k in SHARE_KINDS}
    for row in rows:
        if row["_id"] in out:
            out[row["_id"]] = row["n"]
    return out


async def _windows(db) -> dict:
    out = {}
    for window, days in (("all_time", None), ("last_30_days", 30), ("last_7_days", 7)):
        match = {} if days is None else {"day": {"$gte": _since(days)}}
        out[window] = await _table(db, match)
        out[window]["share"] = await _share_counts(db, match)
    return out


def digest_html(name: str, week: dict, all_time: dict, from_name: str) -> str:
    def row(p):
        w, a = week.get(p) or {e: 0 for e in EVENTS}, all_time.get(p) or {e: 0 for e in EVENTS}
        rate = f"{round(w['complete'] / w['play'] * 100)}%" if w["play"] else "—"
        bold = "font-weight:bold;" if p == "total" else ""
        return (f'<tr><td style="padding:6px 8px;border-top:1px solid #eee;{bold}">{PAGE_LABEL[p]}</td>'
                f'<td style="padding:6px 8px;border-top:1px solid #eee;text-align:right;{bold}">{w["play"]}</td>'
                f'<td style="padding:6px 8px;border-top:1px solid #eee;text-align:right;{bold}">{w["complete"]}</td>'
                f'<td style="padding:6px 8px;border-top:1px solid #eee;text-align:right;{bold}">{rate}</td>'
                f'<td style="padding:6px 8px;border-top:1px solid #eee;text-align:right;color:#666;{bold}">{a["play"]} / {a["complete"]}</td></tr>')
    rows = "".join(row(p) for p in ("landing", "dashboard", "overview", "court-dashboard", "court-ordered", "parent-dashboard", "total"))
    ws, als = week.get("share", {}), all_time.get("share", {})
    share_line = (f"<p style=\"font-size:14px\">Share link (<code>/api/share/align-overview</code>): <strong>{ws.get('visitor', 0)}</strong> visitor{'s' if ws.get('visitor', 0) != 1 else ''} in the last 7 days "
                  f"({ws.get('preview_bot', 0)} link-preview fetch{'es' if ws.get('preview_bot', 0) != 1 else ''} by social networks), {als.get('visitor', 0)} visitors all time. "
                  f"Bio link (<code>/go</code>): <strong>{ws.get('bio_link', 0)}</strong> arrival{'s' if ws.get('bio_link', 0) != 1 else ''} in the last 7 days, {als.get('bio_link', 0)} all time.</p>")
    return (
        '<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
        f"<p>Hi {escape(name or 'there')},</p>"
        f"<p>Your weekly count for the <strong>SA CoParents Align overview video</strong>: "
        f"<strong>{week['total']['play']}</strong> play{'s' if week['total']['play'] != 1 else ''} and "
        f"<strong>{week['total']['complete']}</strong> watched to the end in the last 7 days.</p>"
        '<table style="border-collapse:collapse;width:100%;font-size:14px"><tr style="text-align:left;font-size:12px;color:#666;text-transform:uppercase">'
        '<th style="padding:6px 8px">Page</th><th style="padding:6px 8px;text-align:right">Plays (7d)</th><th style="padding:6px 8px;text-align:right">Completed (7d)</th>'
        '<th style="padding:6px 8px;text-align:right">Completion</th><th style="padding:6px 8px;text-align:right">All time plays / completed</th></tr>'
        f"{rows}</table>{share_line}"
        f'<p><a href="{app_url()}/dashboard" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 24px;text-decoration:none;border-radius:6px;margin-top:12px">Open the admin dashboard</a></p>'
        f'<p style="font-size:12px;color:#888">Sent every Monday morning by {escape(from_name)} to administrators. These are anonymous aggregate counts only: '
        "no names, accounts, IP addresses, cookies or device details are collected or included.</p>"
        "</td></tr></table>"
    )


async def run_video_digest(db, send_email, from_name: str, logger) -> None:
    """Monday admin digest (called from the weekly-summary cron). Idempotent per ISO week."""
    now = datetime.now(timezone.utc)
    week = now.strftime("%G-W%V")
    if await db.cron_runs.find_one({"job": "video-digest-sent", "week": week}):
        return
    w = await _windows(db)
    week_t, all_t = w["last_7_days"], w["all_time"]
    admins = await db.users.find({"role": "admin"}, {"_id": 0, "email": 1, "name": 1}).to_list(20)
    sent = 0
    for a in admins:
        try:
            await send_email(to=a["email"], subject=f"Overview video this week: {week_t['total']['play']} plays, {week_t['total']['complete']} completed - {from_name}",
                             html=digest_html(a.get("name", ""), week_t, all_t, from_name), kind="video_digest", to_role="Admin")
            sent += 1
        except Exception as exc:
            logger.warning("video digest to admin failed: %s", exc)
    await db.cron_runs.insert_one({"job": "video-digest-sent", "week": week, "admins": sent, "at": now.isoformat()})


def build_router(db, get_current_user, send_email=None, from_name: str = "SA CoParents Align") -> APIRouter:
    r = APIRouter()

    @r.get("/media/captions/{name}.vtt")
    async def captions(name: str):
        """Serve WebVTT with the correct MIME type (static hosting returns octet-stream, which some browsers reject for <track>)."""
        if not re.fullmatch(r"[a-z0-9-]{1,60}", name) or not os.path.exists(os.path.join(CAPTIONS_DIR, f"{name}.vtt")):
            raise HTTPException(status_code=404, detail="Captions not found")
        return FileResponse(os.path.join(CAPTIONS_DIR, f"{name}.vtt"), media_type="text/vtt", headers={"Cache-Control": "public, max-age=3600"})

    def _admin(user):
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Administrators only")

    @r.post("/video-stats/event")
    async def record(body: VideoEventIn):
        if body.video not in VIDEOS or body.page not in PAGES or body.event not in EVENTS:
            raise HTTPException(status_code=400, detail="Unknown video, page or event")
        await db.video_events.insert_one({"video": body.video, "page": body.page, "event": body.event, "day": datetime.now(timezone.utc).strftime("%Y-%m-%d")})
        return {"ok": True}

    @r.post("/video-stats/arrival")
    async def arrival(body: ArrivalIn):
        """Anonymous arrival counter for short links such as /go (Instagram bio). Stores only {video, kind, day}."""
        kind = ARRIVAL_SOURCES.get(body.source)
        if not kind:
            raise HTTPException(status_code=400, detail="Unknown source")
        await db.share_visits.insert_one({"video": "align-overview", "kind": kind, "day": datetime.now(timezone.utc).strftime("%Y-%m-%d")})
        return {"ok": True}

    @r.get("/video-stats")
    async def stats(user=Depends(get_current_user)):
        _admin(user)
        out = await _windows(db)
        last = await db.cron_runs.find_one({"job": "video-digest-sent"}, {"_id": 0, "at": 1}, sort=[("at", -1)])
        return {"video": "align-overview", "events": list(EVENTS), "share_kinds": list(SHARE_KINDS), "digest_last_sent": (last or {}).get("at"), **out}

    @r.post("/video-stats/digest/send-test")
    async def send_test(user=Depends(get_current_user)):
        """Email the current admin this week's digest right now (does not affect the Monday schedule)."""
        _admin(user)
        w = await _windows(db)
        week_t, all_t = w["last_7_days"], w["all_time"]
        await send_email(to=user["email"], subject=f"[Test] Overview video this week: {week_t['total']['play']} plays, {week_t['total']['complete']} completed - {from_name}",
                         html=digest_html(user.get("name", ""), week_t, all_t, from_name), kind="video_digest", to_role="Admin")
        return {"ok": True}

    @r.get("/share/{video}", response_class=HTMLResponse)
    async def share(video: str, request: Request):
        """Link-preview page for LinkedIn/email scrapers (static OG tags); humans are forwarded to the real page."""
        meta = SHARE.get(video)
        if not meta:
            raise HTTPException(status_code=404, detail="Unknown video")
        kind = "preview_bot" if BOT_RE.search(request.headers.get("user-agent", "")) else "visitor"
        await db.share_visits.insert_one({"video": video, "kind": kind, "day": datetime.now(timezone.utc).strftime("%Y-%m-%d")})
        base = app_url().rstrip("/")
        url, img = f"{base}{meta['path']}", f"{base}{meta['image']}"
        t, d = escape(meta["title"]), escape(meta["description"])
        return HTMLResponse(f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{t}</title>
<meta name="description" content="{d}"><link rel="canonical" href="{url}">
<meta property="og:type" content="video.other"><meta property="og:site_name" content="SA CoParents Align"><meta property="og:title" content="{t}"><meta property="og:description" content="{d}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t}"><meta name="twitter:description" content="{d}"><meta name="twitter:image" content="{img}">
<meta http-equiv="refresh" content="0;url={url}"><script>location.replace({url!r})</script></head>
<body style="font-family:Arial,sans-serif;padding:24px"><p>Opening the SA CoParents Align overview… <a href="{url}">Continue</a></p></body></html>""")

    return r
