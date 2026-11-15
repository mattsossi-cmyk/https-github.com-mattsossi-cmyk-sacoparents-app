# Iter143 (testing agent): extra coverage for receipt email links, digest buckets/staleness/privacy, cron auth/race, resend-link text reasons
import io
import os
import sys
import time
import uuid
import threading
from datetime import date, timedelta

import requests
from dotenv import load_dotenv

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents  # noqa: E402

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"
CRON = {"Authorization": f"Bearer {os.environ['WEBHOOK_CRON_SECRET']}"}


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-T{uuid.uuid4().hex[:5]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _file(pro, ref):
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pro.post(f"{API}/professional/orders/{ref['id']}/report/chunk", data={"upload_id": uuid.uuid4().hex, "index": 0, "total": 1, "filename": "Final.pdf"}, files={"chunk": ("p", io.BytesIO(PDF), "application/octet-stream")})
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "x", "no_parent_participation": True})
    assert r.status_code == 200, r.text
    return r.json()


def _db():
    from pymongo import MongoClient
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


# Receipt email: links only /orders, logged on both sides, receipt PDF downloadable
def test_receipt_email_links_and_pdf():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    _file(pro, ref)
    pc = pro.get(f"{API}/joint/reports/{ref['case_id']}/communications")
    jc = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/communications")
    assert pc.status_code == 200 and jc.status_code == 200
    items = lambda r: r.json() if isinstance(r.json(), list) else r.json().get("items", [])
    p_rec = [c for c in items(pc) if c.get("kind") == "filing_receipt"]
    j_rec = [c for c in items(jc) if c.get("kind") == "filing_receipt"]
    print("pro-side:", p_rec, "judge-side:", j_rec)
    rec = (p_rec or j_rec)
    assert rec, "no filing_receipt"
    assert p_rec, "pro-side communications missing filing_receipt"
    assert j_rec, "judge-side communications missing filing_receipt"
    e = rec[0]
    assert e["to_role"] == "Professional" and "receipt" in e["subject"].lower()
    # API projection omits links/attachments; verify the stored log entry instead
    stored = _db().communications.find_one({"id": e["id"]}, {"_id": 0})
    links = stored.get("links")
    assert stored.get("attachments") and stored["attachments"][0].endswith(".pdf")
    assert all(l.rstrip("/").endswith("/orders") for l in links), links
    r = pro.get(f"{API}/professional/orders/{ref['id']}/filing-receipt")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf") and r.content[:4] == b"%PDF"
    r = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filing-receipt")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


# Digest: month bucket, privacy, professional 403, unauth 401
def test_digest_month_bucket_and_privacy():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    month = (date.today() + timedelta(days=20)).isoformat()
    r = _refer(judge, pro, requested_reports=["co_parenting"], hearing_date=month)
    d = judge.get(f"{API}/court-dashboard/digest").json()
    assert [g["key"] for g in d["groups"]] == ["month"]
    assert d["groups"][0]["items"][0]["ref_id"] == r["id"]
    assert set(d["totals"]) == {"cases", "hearings_7d", "not_filed_7d", "filed_this_week", "unsigned_notices", "pending_acceptance"}
    assert "built_at" in d and d["week"] == (date.today() - timedelta(days=date.today().weekday())).isoformat()
    s = str(d).lower()
    for bad in ("responses", "answers", "message", "token", "parent_a_email", "parent_b_email"):
        assert bad not in s, bad
    assert pro.get(f"{API}/court-dashboard/digest").status_code == 403
    assert pro.post(f"{API}/court-dashboard/digest/refresh").status_code == 403
    assert requests.get(f"{API}/court-dashboard/digest").status_code in (401, 403)


# Digest: a past hearing date should not be labeled "Hearing within 7 days"
def test_digest_past_hearing_not_in_week_bucket():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    past = (date.today() - timedelta(days=20)).isoformat()
    _refer(judge, pro, requested_reports=["co_parenting"], hearing_date=past)
    d = judge.post(f"{API}/court-dashboard/digest/refresh").json()
    print("groups for past hearing:", [(g["key"], g["label"]) for g in d["groups"]], d["totals"])
    assert d["groups"][0]["key"] != "week", "hearing 20 days in the past is grouped under 'Hearing within 7 days'"


# Digest: a new referral made after the first GET of the week shows up on the next GET (no stale snapshot)
def test_digest_not_stale_after_new_referral():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    _refer(judge, pro, requested_reports=["co_parenting"])
    d1 = judge.get(f"{API}/court-dashboard/digest").json()
    assert d1["totals"]["cases"] == 1
    _refer(judge, pro, requested_reports=["medical"])
    d2 = judge.get(f"{API}/court-dashboard/digest").json()
    print("second GET source:", d2["source"], "cases:", d2["totals"]["cases"])
    assert d2["totals"]["cases"] == 2, f"digest stale: GET returns stored snapshot (source={d2['source']}) with {d2['totals']['cases']} case(s)"


# Cron: 401 bad/missing secret; duplicate run_id acked; concurrent weekly-summary + judge-digest → one notification
def test_cron_auth_and_concurrent_runs_single_notification():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    _refer(judge, pro, requested_reports=["co_parenting"])
    assert requests.post(f"{API}/cron/judge-digest", json={"run_id": "x"}).status_code == 401
    assert requests.post(f"{API}/cron/judge-digest", json={"run_id": "x"}, headers={"Authorization": "Bearer wrong"}).status_code == 401
    rid = uuid.uuid4().hex
    env = {"event": "schedule.triggered", "schedule_id": "s", "run_id": rid, "data": None}
    codes = []

    def fire(path, run):
        codes.append(requests.post(f"{API}/cron/{path}", json={**env, "run_id": run}, headers=CRON).status_code)
    ts = [threading.Thread(target=fire, args=("judge-digest", uuid.uuid4().hex)), threading.Thread(target=fire, args=("weekly-summary", uuid.uuid4().hex))]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert codes == [200, 200], codes
    time.sleep(4)
    dup = requests.post(f"{API}/cron/judge-digest", json=env, headers=CRON)
    assert dup.status_code == 200
    notes = judge.get(f"{API}/court-dashboard/notifications").json()["items"]
    dg = [n for n in notes if n["kind"] == "weekly_digest"]
    print("weekly_digest notifications:", len(dg))
    assert len(dg) == 1, f"{len(dg)} weekly_digest notifications after concurrent crons"
    d = judge.get(f"{API}/court-dashboard/digest").json()
    assert d["source"] == "live" and d["snapshot_at"]  # always live; the Monday cron snapshot time rides along


# Resend link: no phone reason; access event action '(email)'; throttle 429
def test_resend_no_phone_and_access_event():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], parent_a_text_mode="link", parent_b_text_mode="neutral", parent_b_phone="2105550199")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    a = pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/a/resend-link")
    assert a.status_code == 200, a.text
    a = a.json()
    assert a["texted"] is False and a["text_skipped"] == "no mobile number on the order", a
    b = pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/b/resend-link").json()
    assert b["texted"] or b["text_skipped"] == "texting not configured", b
    assert pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/a/resend-link").status_code == 429
    ev = list(_db().access_events.find({"report_id": ref["case_id"], "action": {"$regex": "re-sent"}}, {"_id": 0, "action": 1}))
    acts = [e["action"] for e in ev]
    assert any("Parent A" in x and x.endswith("(email)") for x in acts), acts
    assert any("Parent B" in x and ("(email)" in x or "(email + text)" in x) for x in acts), acts
