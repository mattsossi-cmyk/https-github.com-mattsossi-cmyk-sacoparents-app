"""Share-link visit counters: anonymous {video, kind, day} per hit on /api/share/<video>; people vs link-preview bots; surfaced in stats + digest."""
import os
import sys

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
HUMAN_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"


def test_share_hits_are_counted_anonymously_by_kind():
    before = MONGO.share_visits.count_documents({})
    assert requests.get(f"{API}/share/align-overview", headers={"User-Agent": HUMAN_UA}, timeout=10, allow_redirects=False).status_code == 200
    assert requests.get(f"{API}/share/align-overview", headers={"User-Agent": "LinkedInBot/1.0 (compatible; Mozilla/5.0; Apache-HttpClient +http://www.linkedin.com)"}, timeout=10, allow_redirects=False).status_code == 200
    assert requests.get(f"{API}/share/nope", timeout=10).status_code == 404
    assert MONGO.share_visits.count_documents({}) == before + 2
    docs = list(MONGO.share_visits.find().sort("_id", -1).limit(2))
    assert {d["kind"] for d in docs} == {"visitor", "preview_bot"}
    for d in docs:
        assert set(d) == {"_id", "video", "kind", "day"}  # no IP, UA, referrer or cookie


def test_stats_and_digest_include_share_counts():
    admin = new_user(API, "professional", "Share Admin")
    MONGO.users.update_one({"email": admin.email}, {"$set": {"role": "admin"}})
    d = admin.get(f"{API}/video-stats").json()
    assert d["share_kinds"] == ["visitor", "preview_bot", "bio_link"]
    for w in ("last_7_days", "last_30_days", "all_time"):
        assert d[w]["share"]["visitor"] >= 1 and d[w]["share"]["preview_bot"] >= 1
    assert d["last_7_days"]["share"]["visitor"] <= d["all_time"]["share"]["visitor"]
    from video_stats import digest_html, EVENTS  # noqa: E402
    t = {p: {e: 1 for e in EVENTS} for p in ("landing", "dashboard", "overview", "total")}
    t["share"] = {"visitor": 4, "preview_bot": 2}
    html = digest_html("Admin", t, t, "SA CoParents Align")
    assert "4</strong> visitors in the last 7 days" in html and "2 link-preview fetches" in html
    assert admin.post(f"{API}/video-stats/digest/send-test").status_code == 200


def test_go_arrivals_are_counted_as_bio_link():
    assert requests.post(f"{API}/video-stats/arrival", json={"source": "newsletter"}, timeout=10).status_code == 400
    assert requests.post(f"{API}/video-stats/arrival", json={"source": "go"}, timeout=10).status_code == 200
    doc = MONGO.share_visits.find_one({"kind": "bio_link"}, sort=[("_id", -1)])
    assert doc and set(doc) == {"_id", "video", "kind", "day"}
    admin = new_user(API, "professional", "Go Admin")
    MONGO.users.update_one({"email": admin.email}, {"$set": {"role": "admin"}})
    d = admin.get(f"{API}/video-stats").json()
    assert "bio_link" in d["share_kinds"] and d["last_7_days"]["share"]["bio_link"] >= 1
    from video_stats import digest_html, EVENTS  # noqa: E402
    t = {p: {e: 0 for e in EVENTS} for p in ("landing", "dashboard", "overview", "total")}
    t["share"] = {"visitor": 0, "preview_bot": 0, "bio_link": 3}
    assert "3</strong> arrivals in the last 7 days" in digest_html("Admin", t, t, "SA CoParents Align")
