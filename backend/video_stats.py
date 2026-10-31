"""Anonymous watch counters for the narrated overview video + an OG-tagged share page for /overview.
No user id, IP, cookie or user agent is stored: each event is {video, page, event, day}."""
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from core import app_url

VIDEOS = {"align-overview"}
PAGES = {"landing", "dashboard", "overview"}
EVENTS = ("play", "q25", "q50", "q75", "complete")
SHARE = {"align-overview": {"title": "SA CoParents Align — how it works, in under two minutes",
                            "description": "Two private parent assessments become one child-focused Joint Report, with the professional in control from start to finish. Built for San Antonio family professionals.",
                            "image": "/overview-og.jpg", "path": "/overview"}}


class VideoEventIn(BaseModel):
    video: str
    page: str
    event: str


def build_router(db, get_current_user) -> APIRouter:
    r = APIRouter()

    @r.post("/video-stats/event")
    async def record(body: VideoEventIn):
        if body.video not in VIDEOS or body.page not in PAGES or body.event not in EVENTS:
            raise HTTPException(status_code=400, detail="Unknown video, page or event")
        await db.video_events.insert_one({"video": body.video, "page": body.page, "event": body.event, "day": datetime.now(timezone.utc).strftime("%Y-%m-%d")})
        return {"ok": True}

    @r.get("/video-stats")
    async def stats(user=Depends(get_current_user)):
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Administrators only")
        since = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
        out = {}
        for window, match in (("all_time", {}), ("last_30_days", {"day": {"$gte": since}})):
            rows = await db.video_events.aggregate([{"$match": match}, {"$group": {"_id": {"page": "$page", "event": "$event"}, "n": {"$sum": 1}}}]).to_list(200)
            table = {p: {e: 0 for e in EVENTS} for p in sorted(PAGES)}
            for row in rows:
                table[row["_id"]["page"]][row["_id"]["event"]] = row["n"]
            table["total"] = {e: sum(table[p][e] for p in PAGES) for e in EVENTS}
            out[window] = table
        return {"video": "align-overview", "events": list(EVENTS), **out}

    @r.get("/share/{video}", response_class=HTMLResponse)
    async def share(video: str):
        """Link-preview page for LinkedIn/email scrapers (static OG tags); humans are forwarded to the real page."""
        meta = SHARE.get(video)
        if not meta:
            raise HTTPException(status_code=404, detail="Unknown video")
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
