"""Overview video: anonymous watch counters (no identity stored) + OG share page for /overview."""
import os
import sys

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def test_event_validation_and_anonymity():
    assert requests.post(f"{API}/video-stats/event", json={"video": "align-overview", "page": "landing", "event": "play"}, timeout=10).status_code == 200
    assert requests.post(f"{API}/video-stats/event", json={"video": "other", "page": "landing", "event": "play"}, timeout=10).status_code == 400
    assert requests.post(f"{API}/video-stats/event", json={"video": "align-overview", "page": "email", "event": "play"}, timeout=10).status_code == 400
    assert requests.post(f"{API}/video-stats/event", json={"video": "align-overview", "page": "landing", "event": "seek"}, timeout=10).status_code == 400
    doc = MONGO.video_events.find_one({"video": "align-overview"}, sort=[("_id", -1)])
    assert set(doc) == {"_id", "video", "page", "event", "day"}  # nothing identifying is stored


def test_stats_admin_only_and_aggregated():
    for ev in ("play", "play", "q25", "complete"):
        assert requests.post(f"{API}/video-stats/event", json={"video": "align-overview", "page": "overview", "event": ev}, timeout=10).status_code == 200
    pro = new_user(API, "professional", "Stats Pro")
    assert pro.get(f"{API}/video-stats").status_code == 403
    assert requests.get(f"{API}/video-stats", timeout=10).status_code in (401, 403)
    admin = new_user(API, "professional", "Stats Admin")
    MONGO.users.update_one({"email": admin.email}, {"$set": {"role": "admin"}})
    r = admin.get(f"{API}/video-stats")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["events"] == ["play", "q25", "q50", "q75", "complete"]
    for window in ("all_time", "last_30_days"):
        t = d[window]
        assert t["overview"]["play"] >= 2 and t["overview"]["q25"] >= 1 and t["overview"]["complete"] >= 1
        assert t["total"]["play"] == t["landing"]["play"] + t["dashboard"]["play"] + t["overview"]["play"]


def test_share_page_has_og_tags_and_forwards():
    r = requests.get(f"{API}/share/align-overview", timeout=10, allow_redirects=False)
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    html = r.text
    for needle in ('property="og:title"', 'property="og:image"', "/overview-og.jpg", 'content="video.other"', 'name="twitter:card"', 'http-equiv="refresh"', "/overview"):
        assert needle in html, needle
    assert requests.get(f"{API}/share/nope", timeout=10).status_code == 404
    base = API[: -len("/api")]
    assert requests.get(f"{base}/overview-og.jpg", timeout=15).status_code == 200
