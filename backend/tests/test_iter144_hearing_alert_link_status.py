# Iter144: hearing alert on order cards + Monday summary, and per-parent last-link delivery status (email / text / both)
import os
import sys
import uuid
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents, run_backend_async  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-H{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def test_hearing_alert_on_orders_and_monday_summary():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    soon = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=3)).isoformat())
    far = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=40)).isoformat())
    past = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() - timedelta(days=2)).isoformat())
    today = _refer(judge, pro, requested_reports=["agreement"], hearing_date=date.today().isoformat())
    items = {o["id"]: o for o in pro.get(f"{API}/professional/orders").json()["items"]}
    assert items[soon["id"]]["hearing_alert"] == {"days": 3, "text": "Hearing in 3 days — report not yet filed"}
    assert items[far["id"]]["hearing_alert"] is None
    assert items[past["id"]]["hearing_alert"]["text"] == "Hearing was 2 days ago — report not filed"
    assert items[today["id"]]["hearing_alert"]["text"] == "Hearing today — report not yet filed"
    # Monday summary carries the same alerts at the top (HTML built against the live DB in a fresh interpreter)
    me = pro.get(f"{API}/auth/me").json()
    import json
    rows = json.loads(run_backend_async(f"""
from cron_jobs import _hearing_rows
print(json.dumps(await _hearing_rows({me["id"]!r})))
"""))
    assert len(rows) == 3 and "Hearing in 3 days" in "".join(rows) and soon["cause_number"] in "".join(rows) and far["cause_number"] not in "".join(rows)


def test_link_delivery_status_per_parent():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], parent_a_phone="2105550123", parent_a_text_mode="neutral", parent_b_text_mode="none")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    before = {j["id"]: j for j in pro.get(f"{API}/joint/reports").json()}[ref["case_id"]]
    # court-opened case: links wait for the professional, so nothing has been delivered yet
    assert not (before.get("link_delivery") or {}).get("a", {}).get("email_at")
    a = pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/a/resend-link").json()
    assert a["ok"], a
    after = {j["id"]: j for j in pro.get(f"{API}/joint/reports").json()}[ref["case_id"]]
    assert after["link_delivery"]["a"]["email_at"] >= a["at"][:19]
    if a["texted"]:
        assert after["link_delivery"]["a"]["text_at"]
    else:
        assert after["link_delivery"]["a"]["text_at"] is None  # skipped texts never count as delivered
    assert after["link_delivery"]["b"] == {"email_at": None, "text_at": None}
    # a non-owner (another professional with their own list) never gets this case or its delivery map
    other_items = new_user(API, "professional", "P2").get(f"{API}/joint/reports").json()
    assert all(j["id"] != ref["case_id"] for j in other_items)
