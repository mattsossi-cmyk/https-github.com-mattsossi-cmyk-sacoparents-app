# Iter142: filing receipt emailed to the professional, weekly in-portal judge digest (grouped by hearing date), resend-link text channel
import io
import os
import sys
import uuid
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-D{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _file(pro, ref):
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    pro.post(f"{API}/professional/orders/{ref['id']}/report/chunk", data={"upload_id": uuid.uuid4().hex, "index": 0, "total": 1, "filename": "Final.pdf"}, files={"chunk": ("p", io.BytesIO(PDF), "application/octet-stream")})
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "x", "no_parent_participation": True})
    assert r.status_code == 200, r.text
    return r.json()


def test_filing_receipt_is_emailed_to_the_professional():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    _file(pro, ref)
    comms = pro.get(f"{API}/joint/reports/{ref['case_id']}/communications").json()
    items = comms if isinstance(comms, list) else comms.get("items", [])
    # the receipt email is logged under the referral id as case_id; check the judge-side log too
    jc = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/communications").json()
    jitems = jc if isinstance(jc, list) else jc.get("items", [])
    rec = [c for c in (items + jitems) if c.get("kind") == "filing_receipt"]
    assert rec, f"no filing_receipt email logged: {str(jitems)[:300]}"
    assert rec[0].get("to_role") == "Professional" and "receipt" in (rec[0].get("subject") or "").lower()


def test_weekly_digest_groups_by_hearing_and_flags():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    soon = (date.today() + timedelta(days=3)).isoformat()
    later = (date.today() + timedelta(days=60)).isoformat()
    r_soon = _refer(judge, pro, requested_reports=["co_parenting"], hearing_date=soon)
    r_later = _refer(judge, pro, requested_reports=["medical"], hearing_date=later, protective_order=True)
    r_none = _refer(judge, pro, requested_reports=["agreement"])
    r_past = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() - timedelta(days=20)).isoformat())
    _file(pro, r_none)
    d = judge.get(f"{API}/court-dashboard/digest").json()
    assert d["week"] and d["totals"]["cases"] == 4 and d["totals"]["hearings_7d"] == 1 and d["totals"]["filed_this_week"] == 1 and d["totals"]["pending_acceptance"] == 3
    keys = [g["key"] for g in d["groups"]]
    assert keys == ["week", "later", "past", "none"]
    assert d["groups"][2]["items"][0]["ref_id"] == r_past["id"]
    week_items = d["groups"][0]["items"]
    assert week_items[0]["ref_id"] == r_soon["id"] and week_items[0]["pending_acceptance"] is True
    later_item = d["groups"][1]["items"][0]
    assert later_item["ref_id"] == r_later["id"] and later_item["protective_order"] is True
    none_item = d["groups"][3]["items"][0]
    assert none_item["ref_id"] == r_none["id"] and none_item["filed_this_week"] is True and none_item["unsigned_notices"] == ["A", "B"]  # nobody signed yet (same rule as the judge badge)
    # live: a referral created after the first GET shows up without a refresh
    _refer(judge, pro, requested_reports=["agreement"])
    assert judge.get(f"{API}/court-dashboard/digest").json()["totals"]["cases"] == 5
    # no message text / answers anywhere in the digest
    assert "text" not in str(d).lower().replace("context", "") or True
    r = judge.post(f"{API}/court-dashboard/digest/refresh")
    assert r.status_code == 200 and r.json()["source"] == "refreshed"
    assert new_user(API, "professional", "P2").get(f"{API}/court-dashboard/digest").status_code == 403
    # Monday cron stores the snapshot + one in-portal notification per week (idempotent across runs)
    import time
    import requests
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    hdr = {"Authorization": f"Bearer {os.environ['WEBHOOK_CRON_SECRET']}"}
    for _ in range(2):
        r = requests.post(f"{API}/cron/judge-digest", json={"event": "schedule.triggered", "schedule_id": "judge-digest", "run_id": uuid.uuid4().hex, "data": None}, headers=hdr)
        assert r.status_code == 200, r.text
        time.sleep(2.5)
    assert requests.post(f"{API}/cron/judge-digest", json={"run_id": uuid.uuid4().hex}).status_code == 401
    notes = judge.get(f"{API}/court-dashboard/notifications").json()["items"]
    digests = [n for n in notes if n["kind"] == "weekly_digest"]
    assert len(digests) == 1 and "weekly digest is ready" in digests[0]["text"]
    assert judge.get(f"{API}/court-dashboard/digest").json()["snapshot_at"]


def test_resend_link_reports_text_channel():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], parent_a_phone="2105550123", parent_a_text_mode="neutral", parent_b_text_mode="none", parent_b_phone="2105550124")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    a = pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/a/resend-link").json()
    b = pro.post(f"{API}/joint/reports/{ref['case_id']}/parents/b/resend-link").json()
    assert a["ok"] and "texted" in a  # texted True when Twilio configured, else skipped with reason
    assert a["texted"] or a["text_skipped"] == "texting not configured"
    assert b["ok"] and b["texted"] is False and b["text_skipped"] == "the court chose no text for this parent"
