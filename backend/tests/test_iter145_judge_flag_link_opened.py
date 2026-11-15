# Iter145: judge-side hearing flag (case list + weekly digest) and parent link-opened status
import os
import sys
import uuid
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents  # noqa: E402
import requests  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-F{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def test_judge_sees_not_filed_flag_in_list_and_digest():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    soon = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=2)).isoformat())
    far = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=30)).isoformat())
    rows = {x["id"]: x for x in judge.get(f"{API}/court-dashboard/referrals").json()}
    assert rows[soon["id"]]["hearing_alert"] == {"days": 2, "text": "Hearing in 2 days — report not yet filed"} and rows[soon["id"]]["overdue"] is True
    assert rows[far["id"]]["hearing_alert"] is None
    d = judge.get(f"{API}/court-dashboard/digest").json()
    assert d["totals"]["not_filed_7d"] == 1
    week = [g for g in d["groups"] if g["key"] == "week"][0]["items"]
    assert week[0]["ref_id"] == soon["id"] and week[0]["hearing_alert"]["days"] == 2
    # a different judge never sees these rows
    other = new_user(API, "judge", "J2").get(f"{API}/court-dashboard/digest").json()
    assert all(it["ref_id"] not in (soon["id"], far["id"]) for g in other["groups"] for it in g["items"])


def test_link_opened_status_tracks_parent_opens():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"])
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    inv = pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]
    a = [i for i in inv if i["role"] == "a"][0]
    assert a["last_opened_at"] is None and a["opens"] == 0
    token = a["link"].split("invite=")[-1]
    # parent opens the link (public lookup used by /join and the assessment app hand-off) twice
    anon = requests.Session()
    assert anon.get(f"{API}/joint/invitations/lookup/{token}").status_code == 200
    assert anon.get(f"{API}/joint/invitations/lookup/{token}").status_code == 200
    inv2 = {i["role"]: i for i in pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]}
    assert inv2["a"]["opens"] == 2 and inv2["a"]["first_opened_at"] and inv2["a"]["last_opened_at"] >= inv2["a"]["first_opened_at"]
    assert inv2["b"]["opens"] == 0 and inv2["b"]["last_opened_at"] is None
    # same facts on the dashboard list (pending_invitations) for the case professional
    case = {j["id"]: j for j in pro.get(f"{API}/joint/reports").json()}[ref["case_id"]]
    pend = {i["role"]: i for i in case["pending_invitations"]}
    assert pend["a"]["opens"] == 2 and pend["b"]["opens"] == 0
    # the acknowledgment page counts as an open too
    assert anon.get(f"{API}/invitations/{token}/notice").status_code == 200
    assert {i["role"]: i for i in pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]}["a"]["opens"] == 3
