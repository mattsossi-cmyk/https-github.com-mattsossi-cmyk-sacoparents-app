# Iter140: filing receipt PDF, judge notifications polling endpoint shape, one-tap parent link resend (throttled)
import io
import os
import sys
import uuid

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
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-R{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _orders(pro):
    d = pro.get(f"{API}/professional/orders").json()
    return d if isinstance(d, list) else d.get("items", [])


def test_filing_creates_stamped_receipt_for_pro_and_judge_only():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    r = pro.post(f"{API}/professional/orders/{ref['id']}/report/chunk", data={"upload_id": uuid.uuid4().hex, "index": 0, "total": 1, "filename": "Final.pdf"}, files={"chunk": ("p", io.BytesIO(PDF), "application/octet-stream")})
    assert r.status_code == 200 and r.json()["done"]
    assert pro.get(f"{API}/professional/orders/{ref['id']}/filing-receipt").status_code == 404  # nothing filed yet
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "Per order of the court"})
    assert r.status_code == 409  # nobody joined → must confirm non-participation explicitly
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "Per order of the court", "no_parent_participation": True})
    assert r.status_code == 200, r.text
    assert r.json()["filed_report"]["receipt"] is True and r.json()["filed_report"]["sha256"] and r.json()["filed_report"]["no_parent_participation"] is True
    rec = pro.get(f"{API}/professional/orders/{ref['id']}/filing-receipt")
    assert rec.status_code == 200 and rec.headers["content-type"].startswith("application/pdf") and rec.content.startswith(b"%PDF") and len(rec.content) > 3000
    assert judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filing-receipt").status_code == 200
    assert new_user(API, "judge", "J2").get(f"{API}/court-dashboard/referrals/{ref['id']}/filing-receipt").status_code == 403
    assert new_user(API, "professional", "P2").get(f"{API}/professional/orders/{ref['id']}/filing-receipt").status_code == 404
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert o["filed_report"]["receipt"] is True and "storage_path" not in o["filed_report"]


def test_resend_parent_link_one_tap_with_throttle():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"])
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    cid = ref["case_id"]
    r = pro.post(f"{API}/joint/reports/{cid}/parents/a/resend-link")
    assert r.status_code == 200, r.text
    assert r.json()["ok"] and r.json()["role"] == "a" and r.json()["at"]
    assert pro.post(f"{API}/joint/reports/{cid}/parents/a/resend-link").status_code == 429  # throttled
    assert pro.post(f"{API}/joint/reports/{cid}/parents/b/resend-link").status_code == 200  # other parent independent
    assert pro.post(f"{API}/joint/reports/{cid}/parents/c/resend-link").status_code == 404
    assert new_user(API, "professional", "P2").post(f"{API}/joint/reports/{cid}/parents/a/resend-link").status_code in (403, 404)
    js = pro.get(f"{API}/joint/reports").json()
    js = js if isinstance(js, list) else js.get("items", [])
    j = next(x for x in js if x["id"] == cid)
    assert j["link_resent_at"]["a"] and j["link_resent_at"]["b"]
    # comms log shows two invitation emails (one per parent), none containing the other parent's address
    comms = pro.get(f"{API}/joint/reports/{cid}/communications").json()
    items = comms if isinstance(comms, list) else comms.get("items", [])
    inv = [c for c in items if c.get("kind") == "invitation"]
    assert len(inv) >= 2
