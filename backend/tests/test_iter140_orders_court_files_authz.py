# Iter140: extends iter139 — authorization / validation edge cases for court-order files, filed report, timeline, notifications
import io
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402
from test_iter139_orders_court_files import API, PDF, _orders, _refer, _upload  # noqa: E402


def _chunk(sess, url, blob=PDF, uid=None, index=0, total=1, name="x.pdf"):
    return sess.post(url, data={"upload_id": uid or uuid.uuid4().hex, "index": index, "total": total, "filename": name},
                     files={"chunk": ("p", io.BytesIO(blob), "application/octet-stream")})


# Upload validation: bad upload ids / totals, role checks on chunk endpoints
def test_chunk_validation_and_role_checks():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["medical"])
    url = f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf/chunk"
    assert _chunk(judge, url, uid="bad!id").status_code == 400
    assert _chunk(judge, url, total=21).status_code == 400
    assert _chunk(judge, url, index=1, total=1).status_code == 400
    assert _chunk(pro, url).status_code == 403  # professional cannot attach the court order
    # pro report upload: pending order rejected
    assert _chunk(pro, f"{API}/professional/orders/{ref['id']}/report/chunk").status_code == 400
    # judge cannot use pro endpoints
    assert _chunk(judge, f"{API}/professional/orders/{ref['id']}/report/chunk").status_code == 403
    assert judge.get(f"{API}/professional/orders/{ref['id']}/timeline").status_code == 403
    assert pro.get(f"{API}/court-dashboard/cases/{ref['id']}/timeline").status_code == 403
    # instructions by other judge
    other_judge = new_user(API, "judge", "J2")
    assert other_judge.patch(f"{API}/court-dashboard/referrals/{ref['id']}/instructions", json={"note": "x"}).status_code in (403, 404)
    assert pro.patch(f"{API}/court-dashboard/referrals/{ref['id']}/instructions", json={"note": "x"}).status_code == 403


# Other professional can't see/act on the order; judge notifications are per-judge
def test_other_pro_denied_and_notifications_scoped():
    judge, pro, other = new_user(API, "judge", "J"), new_user(API, "professional", "P"), new_user(API, "professional", "P2")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    assert other.get(f"{API}/professional/orders/{ref['id']}/timeline").status_code == 404
    assert other.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code in (403, 404)
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert _chunk(other, f"{API}/professional/orders/{ref['id']}/report/chunk").status_code == 404
    _upload(pro, f"{API}/professional/orders/{ref['id']}/report/chunk", name="Draft.pdf")
    # draft is visible to pro only
    r = pro.get(f"{API}/professional/orders/{ref['id']}/filed-report")
    assert r.status_code == 200 and r.content == PDF
    assert other.get(f"{API}/professional/orders/{ref['id']}/filed-report").status_code == 404
    assert judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filed-report").status_code == 404  # not filed yet
    assert other.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 404
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert o["report_draft"]["filename"] == "Draft.pdf" and "storage_path" not in o["report_draft"]
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "n"}).status_code == 200
    other_judge = new_user(API, "judge", "J2")
    n = judge.get(f"{API}/court-dashboard/notifications").json()
    nid = next(x["id"] for x in n["items"] if x["ref_id"] == ref["id"])
    assert other_judge.get(f"{API}/court-dashboard/notifications").json()["items"] == []
    other_judge.post(f"{API}/court-dashboard/notifications/{nid}/read")
    assert judge.get(f"{API}/court-dashboard/notifications").json()["unread"] == 1  # other judge cannot mark it read
    assert pro.get(f"{API}/court-dashboard/notifications").status_code == 403
    # filed report visible to pro after filing
    assert pro.get(f"{API}/professional/orders/{ref['id']}/filed-report").status_code == 200
    # report upload rejected after filing
    assert _chunk(pro, f"{API}/professional/orders/{ref['id']}/report/chunk").status_code == 400


# Timeline never carries message text (court + per-parent threads)
def test_timeline_has_no_message_text():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], protective_order=True)
    secret = f"SECRET_{uuid.uuid4().hex[:6]}"
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/messages", json={"text": secret}).status_code == 200
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/joint/reports/{ref['case_id']}/threads/b/messages", json={"text": secret}).status_code == 200
    for tl in (pro.get(f"{API}/professional/orders/{ref['id']}/timeline").json()["items"],
               judge.get(f"{API}/court-dashboard/cases/{ref['id']}/timeline").json()["items"]):
        assert not any(secret in i["label"] for i in tl)
        assert any(i["label"] == "Message from the professional to Parent B" for i in tl)
        assert [i["at"] for i in tl] == sorted(i["at"] for i in tl)
