# Iter147: per-parent pause of automatic link re-sends; hearing-day "report not filed" email + bell notice to the judge
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents, run_backend_async  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-P{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _comms(sess, case_id):
    c = sess.get(f"{API}/joint/reports/{case_id}/communications").json()
    return c if isinstance(c, list) else c.get("items", [])


def test_professional_can_pause_auto_resend_for_one_parent():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"])
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").status_code == 200
    r = pro.patch(f"{API}/joint/reports/{ref['case_id']}/parents/b/auto-resend", json={"enabled": False})
    assert r.status_code == 200 and r.json()["auto_resend"] is False
    case = {j["id"]: j for j in pro.get(f"{API}/joint/reports").json()}[ref["case_id"]]
    assert case["auto_resend_paused"] == {"b": True}
    # another professional cannot touch it
    assert new_user(API, "professional", "P2").patch(f"{API}/joint/reports/{ref['case_id']}/parents/b/auto-resend", json={"enabled": True}).status_code in (403, 404)
    later = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    import json
    out = json.loads(run_backend_async(f"""
from datetime import datetime
from core import db
from link_nudges import run_unopened_link_nudges
await run_unopened_link_nudges(datetime.fromisoformat({later!r}))
a = await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation", "to_role": "Parent A"}})
b = await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation", "to_role": "Parent B"}})
print(json.dumps({{"a": a, "b": b}}))
"""))
    assert out == {"a": 2, "b": 1}, out   # A re-sent automatically, B (paused) untouched
    # resume → next eligible run re-sends B too
    assert pro.patch(f"{API}/joint/reports/{ref['case_id']}/parents/b/auto-resend", json={"enabled": True}).json()["auto_resend"] is True
    hist = pro.get(f"{API}/joint/reports/{ref['case_id']}/activity").json()["lifecycle"]
    assert any("paused for Parent B" in e["action"] for e in hist) and any("resumed for Parent B" in e["action"] for e in hist)


def test_hearing_day_notice_emails_judge_with_thread_link_once():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    today = date.today().isoformat()
    unfiled = _refer(judge, pro, requested_reports=["agreement"], hearing_date=today)
    assert pro.post(f"{API}/professional/court-referrals/{unfiled['id']}/accept").status_code == 200
    pending = _refer(judge, pro, requested_reports=["agreement"], hearing_date=today)
    tomorrow = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=1)).isoformat())
    import json
    out = json.loads(run_backend_async("""
from core import db, app_url, logger
from email_utils import send_email, EMAIL_FROM_NAME
from court_workflow import run_hearing_day_notices
n1 = await run_hearing_day_notices(db, send_email, app_url, EMAIL_FROM_NAME, logger)
n2 = await run_hearing_day_notices(db, send_email, app_url, EMAIL_FROM_NAME, logger)
print(json.dumps({"n1": n1, "n2": n2}))
"""))
    assert out["n1"] >= 2 and out["n2"] == 0   # once per referral
    for ref, stage in ((unfiled, "not yet filed the report"), (pending, "not yet accepted the order")):
        comms = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/communications").json()
        items = comms if isinstance(comms, list) else comms.get("items", [])
        ht = [c for c in items if c.get("kind") == "hearing_today" and c.get("to_role") == "Court"]
        assert len(ht) == 1 and "Hearing today" in ht[0]["subject"], items
        assert any(l.endswith(f"/court/case/{ref['id']}#thread") for l in (ht[0].get("links") or [])), ht[0].get("links")
        # the professional gets the same-morning alert with a one-click File with court link to their order
        pt = [c for c in items if c.get("kind") == "hearing_today" and c.get("to_role") == "Professional"]
        assert len(pt) == 1 and "your report is not filed" in pt[0]["subject"], items
        assert any(f"order={ref['id']}#file-{ref['id']}" in l for l in (pt[0].get("links") or [])), pt[0].get("links")
    tcomms = judge.get(f"{API}/court-dashboard/referrals/{tomorrow['id']}/communications").json()
    titems = tcomms if isinstance(tcomms, list) else tcomms.get("items", [])
    assert not any(c.get("kind") == "hearing_today" for c in titems)
    notes = judge.get(f"{API}/court-dashboard/notifications").json()["items"]
    today_notes = [n for n in notes if n["kind"] == "hearing_today"]
    assert len(today_notes) == 2 and all("Hearing today" in n["text"] for n in today_notes) and {n["ref_id"] for n in today_notes} == {unfiled["id"], pending["id"]}
    # a different judge never sees these
    other = new_user(API, "judge", "J2").get(f"{API}/court-dashboard/notifications").json()["items"]
    assert not any(n["kind"] == "hearing_today" for n in other)
