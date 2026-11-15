# Iter139: order types, signed court order upload (judge/pro only), ask-the-court before accepting, filing with the court, protective order, timeline
import io
import os
import sys
import uuid

import requests

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _orders(pro):
    d = pro.get(f"{API}/professional/orders").json()
    return d if isinstance(d, list) else d.get("items", [])


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-O{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _upload(sess, url, blob=PDF, name="order.pdf", chunk=16):
    uid, parts = uuid.uuid4().hex, [blob[i:i + chunk] for i in range(0, len(blob), chunk)]
    last = None
    for i, p in enumerate(parts):
        last = sess.post(url, data={"upload_id": uid, "index": i, "total": len(parts), "filename": name}, files={"chunk": (f"part-{i}", io.BytesIO(p), "application/octet-stream")})
        assert last.status_code == 200, last.text
    return last.json()


def test_six_order_types_selectable_and_labelled():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["foundation", "agreement", "co_parenting", "medical", "psychological", "education"])
    labels = [x["label"] for x in ref["requested_reports"]]
    assert labels[0] == "Family Violence / Safety Assessment"  # always first
    assert labels[1:] == ["Foundation Statement", "Co-Parenting Agreement", "Co-Parenting Assessment", "Medical Assessment", "Mental Health Assessment", "Educational Assessment"]
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert [x["label"] for x in o["court_ordered"]["reports"]] == labels
    assert o["stage"] == "new" and o["court_order_pdf"] is None and o["protective_order"] is False


def test_court_order_pdf_visible_to_assigned_pro_and_referring_judge_only():
    judge, pro, other_pro, other_judge = new_user(API, "judge", "J"), new_user(API, "professional", "P"), new_user(API, "professional", "P2"), new_user(API, "judge", "J2")
    ref = _refer(judge, pro, requested_reports=["medical"], note="Initial scope")
    assert pro.get(f"{API}/professional/court-referrals/{ref['id']}/order-pdf").status_code == 404  # nothing attached yet
    done = _upload(judge, f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf/chunk", name="Signed Order 2026.pdf")
    assert done["done"] and done["court_order_pdf"]["filename"] == "Signed Order 2026.pdf" and done["court_order_pdf"]["size"] == len(PDF)
    assert "storage_path" not in done["court_order_pdf"]
    # pending order → the assigned professional already sees it
    r = pro.get(f"{API}/professional/court-referrals/{ref['id']}/order-pdf")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf") and r.content == PDF
    r = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf")
    assert r.status_code == 200 and r.content == PDF
    assert other_pro.get(f"{API}/professional/court-referrals/{ref['id']}/order-pdf").status_code == 404
    assert other_judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf").status_code == 403
    assert other_judge.post(f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf/chunk", data={"upload_id": uuid.uuid4().hex, "index": 0, "total": 1, "filename": "x.pdf"},
                            files={"chunk": ("p", io.BytesIO(PDF), "application/octet-stream")}).status_code in (403, 404)
    # non-PDF rejected
    uid = uuid.uuid4().hex
    r = judge.post(f"{API}/court-dashboard/referrals/{ref['id']}/order-pdf/chunk", data={"upload_id": uid, "index": 0, "total": 1, "filename": "x.pdf"}, files={"chunk": ("p", io.BytesIO(b"hello"), "text/plain")})
    assert r.status_code == 400
    # instructions
    r = judge.patch(f"{API}/court-dashboard/referrals/{ref['id']}/instructions", json={"note": "Please address summer schedule"})
    assert r.status_code == 200 and r.json()["instructions_updated_at"]
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert o["court_ordered"]["note"] == "Please address summer schedule" and o["court_order_pdf"]["filename"] == "Signed Order 2026.pdf"


def test_ask_the_court_before_accepting_and_timeline():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"])
    r = pro.post(f"{API}/professional/court-referrals/{ref['id']}/messages", json={"text": "Is a joint session expected before the hearing?"})
    assert r.status_code == 200, r.text
    msgs = judge.get(f"{API}/court-dashboard/cases/{ref['id']}/messages").json()
    assert any("joint session" in m.get("text", "") for m in msgs.get("messages", msgs if isinstance(msgs, list) else []))
    assert judge.post(f"{API}/court-dashboard/cases/{ref['id']}/messages", json={"text": "Yes, one joint session."}).status_code == 200
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    tl = pro.get(f"{API}/professional/orders/{ref['id']}/timeline").json()["items"]
    labels = [i["label"] for i in tl]
    assert labels[0].startswith("Court order received")
    assert any(l.startswith("Question / message from the professional to the court") for l in labels)
    assert any(l.startswith("Message from the court to the professional") for l in labels)
    assert any(l.startswith("Order accepted by") for l in labels)
    assert not any("joint session" in l for l in labels)  # never the text
    assert [i["at"] for i in tl] == sorted(i["at"] for i in tl)
    jt = judge.get(f"{API}/court-dashboard/cases/{ref['id']}/timeline").json()["items"]
    assert len(jt) == len(tl)
    assert new_user(API, "judge", "J2").get(f"{API}/court-dashboard/cases/{ref['id']}/timeline").status_code == 403


def test_file_report_with_court_moves_order_to_processed_and_notifies_judge():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["agreement"])
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400  # pending
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400  # no PDF yet
    done = _upload(pro, f"{API}/professional/orders/{ref['id']}/report/chunk", name="Final Report.pdf")
    assert done["done"] and done["report_draft"]["filename"] == "Final Report.pdf"
    r = pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={"note": "Filed per order", "no_parent_participation": True})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "submitted" and r.json()["filed_report"]["filed_at"]
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert o["stage"] == "finished" and o["filed_report"]["filename"] == "Final Report.pdf"
    # judge: notification + download; others denied
    n = judge.get(f"{API}/court-dashboard/notifications").json()
    assert n["unread"] >= 1 and any(x["ref_id"] == ref["id"] and x["kind"] == "report_filed" for x in n["items"])
    nid = next(x["id"] for x in n["items"] if x["ref_id"] == ref["id"])
    assert judge.post(f"{API}/court-dashboard/notifications/{nid}/read").status_code == 200
    assert judge.get(f"{API}/court-dashboard/notifications").json()["unread"] == 0
    r = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/filed-report")
    assert r.status_code == 200 and r.content == PDF
    assert new_user(API, "judge", "J2").get(f"{API}/court-dashboard/referrals/{ref['id']}/filed-report").status_code == 403
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == ref["id"])
    assert row["filed_report"]["filename"] == "Final Report.pdf" and row["status"] == "submitted"
    tl = pro.get(f"{API}/professional/orders/{ref['id']}/timeline").json()["items"]
    assert any(i["label"].startswith("Final report filed with the court") for i in tl)
    assert pro.post(f"{API}/professional/orders/{ref['id']}/file-with-court", json={}).status_code == 400  # already filed
    # no email was sent to the judge for the filing (the professional's receipt copy is the only filing email)
    comms = judge.get(f"{API}/court-dashboard/referrals/{ref['id']}/communications").json()
    items = comms if isinstance(comms, list) else comms.get("items", [])
    assert not any("filed" in (c.get("subject") or "").lower() and c.get("to_role") != "Professional" for c in items)


def test_protective_order_flag_blocks_joint_contact():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], protective_order=True)
    assert ref["protective_order"] is True
    o = next(x for x in _orders(pro) if x["id"] == ref["id"])
    assert o["protective_order"] is True
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    case = pro.get(f"{API}/joint/reports/{ref['case_id']}").json()
    assert case["protective_order"] is True
    r = pro.put(f"{API}/joint/reports/{ref['case_id']}/session-outcome", json={"chosen_steps": [], "summary": "joint", "follow_up_date": "2026-12-01"})
    assert r.status_code in (400, 409)  # parents haven't completed → 400 ordinarily; the guard is exercised below on a completed case via direct flag
    requests.get(API)  # keep requests import used for environments without pymongo
    import pymongo
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    client = pymongo.MongoClient(os.environ["MONGO_URL"])
    client[os.environ["DB_NAME"]].joint_reports.update_one({"id": ref["case_id"]}, {"$set": {"responses": {"a": {"x": 1}, "b": {"x": 1}}}})
    client.close()
    r = pro.put(f"{API}/joint/reports/{ref['case_id']}/session-outcome", json={"chosen_steps": [], "summary": "joint", "follow_up_date": "2026-12-01"})
    assert r.status_code == 409 and "Protective order" in r.json()["detail"]
    assert pro.get(f"{API}/joint/reports/{ref['case_id']}/session-prep.pdf").status_code == 409
    tl = pro.get(f"{API}/professional/orders/{ref['id']}/timeline").json()["items"]
    assert any("Protective order flagged" in i["label"] for i in tl)
    # separate per-parent threads still work
    assert pro.post(f"{API}/joint/reports/{ref['case_id']}/threads/a/messages", json={"text": "Hello Parent A"}).status_code == 200
