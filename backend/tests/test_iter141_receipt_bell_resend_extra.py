# Iter141 (testing agent): extra coverage for filing receipt, judge notifications read flow, resend-link edge cases
import io
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_case, new_user, ref_parents  # noqa: E402

from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/frontend/.env")
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-X{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _upload(pro, rid):
    return pro.post(f"{API}/professional/orders/{rid}/report/chunk", data={"upload_id": uuid.uuid4().hex, "index": 0, "total": 1, "filename": "Final.pdf"},
                    files={"chunk": ("p", io.BytesIO(PDF), "application/octet-stream")})


# Filing receipt: judge receipt before filing 404, notification created/unread, mark read, no storage_path leaks
def test_receipt_and_notifications_flow():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    assert judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filing-receipt").status_code == 404
    # cannot upload/file before accept
    assert _upload(pro, ref["id"]).status_code == 400
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400  # no draft
    before = judge.get(f"{API}/court-dashboard/notifications").json()
    assert _upload(pro, ref["id"]).json()["done"]
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "TEST_note", "no_parent_participation": True})
    assert r.status_code == 200 and "storage_path" not in r.text
    assert r.json()["status"] == "submitted"
    # second filing blocked
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400
    n = judge.get(f"{API}/court-dashboard/notifications").json()
    assert n["unread"] == before["unread"] + 1
    top = n["items"][0]
    assert top["ref_id"] == ref["id"] and top["kind"] == "report_filed" and top["read_at"] is None
    # mark read by another judge does nothing
    other = new_user(API, "judge", "J2")
    other.post(f"{API}/court-dashboard/notifications/{top['id']}/read")
    assert judge.get(f"{API}/court-dashboard/notifications").json()["unread"] == n["unread"]
    assert judge.post(f"{API}/court-dashboard/notifications/{top['id']}/read").json()["ok"]
    n2 = judge.get(f"{API}/court-dashboard/notifications").json()
    assert n2["unread"] == n["unread"] - 1
    assert pro.get(f"{API}/court-dashboard/notifications").status_code == 403
    # receipt content headers
    rec = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filing-receipt")
    assert rec.status_code == 200 and rec.content.startswith(b"%PDF") and len(rec.content) > 3000
    # no storage_path in orders list or judge dashboard listing
    assert "storage_path" not in pro.get(f"{API}/professional/orders").text
    assert "storage_path" not in json.dumps(judge.get(f"{API}/court-dashboard").json() if judge.get(f"{API}/court-dashboard").status_code == 200 else {})
    # timeline shows filing
    tl = pro.get(f"{API}/professional/orders/{ref['id']}/timeline").json()["items"]
    assert any("Final report filed with the court" in i["label"] for i in tl)


# Resend link: joined parent → 400, history entry, invitation comms
def test_resend_joined_parent_and_history():
    pro, pa, pb, d = new_case(API)
    rid = d["id"]
    r = pro.post(f"{API}/joint/reports/{rid}/parents/a/resend-link")
    assert r.status_code == 400, r.text
    # pending parent on a court case: history entry recorded
    judge, pro2 = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro2, requested_reports=["co_parenting"])
    pro2.post(f"{API}/professional/court-referrals/{ref['id']}/accept")
    cid = ref["case_id"]
    r = pro2.post(f"{API}/joint/reports/{cid}/parents/a/resend-link")
    assert r.status_code == 200 and r.json()["sent_to"]
    assert pa.post(f"{API}/joint/reports/{cid}/parents/a/resend-link").status_code in (403, 404)
    act = pro2.get(f"{API}/joint/reports/{cid}/activity")
    assert act.status_code == 200, act.text
    assert any("Private link re-sent to Parent A by the professional" in e.get("action", "") for e in act.json()["lifecycle"])
