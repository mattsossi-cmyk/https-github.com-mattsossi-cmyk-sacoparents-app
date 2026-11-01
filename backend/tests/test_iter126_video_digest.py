"""Weekly anonymous overview-video digest for admins: 7-day window in stats, admin-only send-test, cron hook idempotent per week."""
import os
import sys
from datetime import datetime, timezone

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def _admin():
    u = new_user(API, "professional", "Digest Admin")
    MONGO.users.update_one({"email": u.email}, {"$set": {"role": "admin"}})
    return u


def test_stats_include_7_day_window_and_digest_marker():
    requests.post(f"{API}/video-stats/event", json={"video": "align-overview", "page": "landing", "event": "play"}, timeout=10)
    d = _admin().get(f"{API}/video-stats").json()
    assert "last_7_days" in d and d["last_7_days"]["landing"]["play"] >= 1
    assert d["last_7_days"]["total"]["play"] <= d["last_30_days"]["total"]["play"] <= d["all_time"]["total"]["play"]
    assert "digest_last_sent" in d


def test_send_test_is_admin_only_and_contains_no_personal_data():
    pro = new_user(API, "professional", "Digest Pro")
    assert pro.post(f"{API}/video-stats/digest/send-test").status_code == 403
    assert requests.post(f"{API}/video-stats/digest/send-test", timeout=10).status_code in (401, 403)
    r = _admin().post(f"{API}/video-stats/digest/send-test")
    assert r.status_code == 200, r.text
    from video_stats import digest_html, EVENTS  # noqa: E402
    zero = {p: {e: 3 for e in EVENTS} for p in ("landing", "dashboard", "overview", "total")}
    html = digest_html("Admin", zero, zero, "SA CoParents Align")
    assert "anonymous aggregate counts" in html and "Plays (7d)" in html and "@" not in html


def test_weekly_cron_hook_marks_digest_once_per_week():
    secret = ENV["WEBHOOK_CRON_SECRET"]
    week = datetime.now(timezone.utc).strftime("%G-W%V")
    assert requests.post(f"{API}/cron/weekly-summary", json={}, timeout=10).status_code == 401
    for run in ("a", "b"):  # second trigger in the same week must not send again
        r = requests.post(f"{API}/cron/weekly-summary", json={"run_id": f"test-video-digest-{week}-{os.getpid()}-{run}"}, headers={"Authorization": f"Bearer {secret}"}, timeout=10)
        assert r.status_code == 200, r.text
        import time
        for _ in range(20):
            marks = list(MONGO.cron_runs.find({"job": "video-digest-sent", "week": week}))
            if marks:
                break
            time.sleep(0.5)
        assert len(marks) == 1, marks
    assert set(marks[0]) <= {"_id", "job", "week", "admins", "at"} and isinstance(marks[0]["admins"], int)
