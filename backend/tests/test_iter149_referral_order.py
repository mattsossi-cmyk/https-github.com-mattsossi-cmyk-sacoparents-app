# Iter149: digital Order of Referral (Bexar County family courts only) — gate, validation, signing/hash/lock, case opening, filing, void, audit
import io
import os
import sys
import uuid
from datetime import date, timedelta

import requests

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
RO = f"{API}/court-dashboard/referral-orders"
PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _bexar_judge(district="408th"):
    j = new_user(API, "judge", "J")
    assert j.put(f"{API}/court-dashboard/judicial-district", json={"judicial_district": district}).status_code == 200
    me = j.get(f"{API}/auth/me").json()
    assert me["profile"]["judicial_district"] == district
    return j


def _fill(pro_id, **extra):
    today = date.today().isoformat()
    base = {"cause_number": f"2026-CI-RO{uuid.uuid4().hex[:4]}", "child_names": "Kai Lopez", "minor_child_label": "child", "judicial_district": "408th", "appointed_professional": "Pat Pro, LPC",
            "professional_id": pro_id, "referral_date": today, "completion_deadline": (date.today() + timedelta(days=60)).isoformat(), "assess_coparenting": True, "assess_foundation": True, "assess_agreement": False,
            "fv_alleged": False, "fv_no_evidence": True, "cost_option": "equal", "petitioner_percent": None, "respondent_percent": None, "judge_name": "", "petitioner_name": "", "petitioner_tbn": "", "respondent_name": "", "respondent_tbn": "",
            "invite_days": "5", "register_days": "7", "report_days": "14", "incomplete_days": "10",
            "parent_a_name": "Ana Lopez", "parent_a_email": f"ana.{uuid.uuid4().hex[:6]}@example.com", "parent_b_name": "Ben Lopez", "parent_b_email": f"ben.{uuid.uuid4().hex[:6]}@example.com"}
    base.update(extra)
    return base


def test_only_bexar_courts_can_open_orders_and_public_blank_order_is_public():
    other = new_user(API, "judge", "J")                       # a court account with no Bexar district
    assert other.get(RO).status_code == 403
    assert other.post(RO, json={}).status_code == 403
    assert other.put(f"{API}/court-dashboard/judicial-district", json={"judicial_district": "Harris 310th"}).status_code == 400
    pro = new_user(API, "professional", "P")
    assert pro.get(RO).status_code == 403                     # professionals never
    assert pro.get(f"{RO}/proposed").status_code == 200       # but anyone signed in may open the blank proposed order
    anon = requests.get(f"{API}/public/proposed-order")
    assert anon.status_code == 200 and "PROPOSED ORDER" in anon.text and 'property="og:title"' in anon.text and "Cause No." in anon.text
    assert requests.get(f"{RO}/proposed").status_code in (401, 403)
    judge = _bexar_judge()
    meta = judge.get(f"{RO}/meta").json()
    assert meta["my_district"] == "408th" and meta["can_sign"] is True and len(meta["districts"]) == 14 and any(p["id"] for p in meta["professionals"])


def test_validation_signing_lock_hash_case_opening_filing_void_and_scope():
    judge, pro = _bexar_judge("408th"), new_user(API, "professional", "P")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    o = judge.post(RO, json={}).json()
    assert o["status"] == "draft" and o["fields"]["judicial_district"] == "408th" and o["fields"]["referral_date"]
    # incomplete → errors list, signing blocked
    r = judge.put(f"{RO}/{o['id']}", json=_fill(pro_id, child_names="", cost_option="alternative", petitioner_percent="60", respondent_percent="30", assess_agreement=True, assess_foundation=False, completion_deadline="2020-01-01",
                                                invite_days="", protective_order=True, po_cause_number="", retainer=True, retainer_amount="", cost_waiver=True, waiver_party="")).json()
    errs = " ".join(r["errors"])
    assert "Child's name" in errs and "add up to 100" in errs and "Section 5A" in errs and "on or after the referral date" in errs
    assert "invitation links" in errs and "protective order's cause number" in errs and "retainer amount" in errs and "Section 8C" in errs
    assert judge.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Judge Test", "attest": True}).status_code == 400
    # complete → no errors; district cannot be changed to another court
    r = judge.put(f"{RO}/{o['id']}", json=_fill(pro_id, judicial_district="37th")).json()
    assert r["errors"] == [], r["errors"]
    g = judge.get(f"{RO}/{o['id']}").json()
    assert g["fields"]["judicial_district"] == "408th" and "warnings" in g
    # draft preview carries the DRAFT banner; the professional cannot see a draft
    assert "DRAFT — NOT SIGNED" in judge.get(f"{RO}/{o['id']}/document").text
    assert pro.get(f"{RO}/{o['id']}/document").status_code == 404
    # a court staff account (title Court Coordinator) in the same district may edit but not sign
    staff = new_user(API, "judge", "S")
    requests.Session()  # noqa
    from pymongo import MongoClient
    mongo = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    mongo.users.update_one({"email": staff.email}, {"$set": {"profile.pro_role": "Court Coordinator"}})
    assert staff.put(f"{API}/court-dashboard/judicial-district", json={"judicial_district": "408th"}).status_code == 200
    assert staff.get(f"{RO}/{o['id']}").status_code == 200 and staff.get(f"{RO}/meta").json()["can_sign"] is False
    assert staff.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Staff Person", "attest": True}).status_code == 403
    # another Bexar court cannot even see it (404, not 403)
    other = _bexar_judge("37th")
    assert other.get(f"{RO}/{o['id']}").status_code == 404 and other.get(f"{RO}/{o['id']}/document").status_code == 404
    assert all(x["id"] != o["id"] for x in other.get(RO).json()["orders"])
    # attest required; then the judge signs → locked, hashed, case opened, professional notified
    assert judge.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Judge Test", "attest": False}).status_code == 400
    s = judge.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Hon. Test Judge", "attest": True})
    assert s.status_code == 200, s.text
    s = s.json()
    assert s["status"] == "signed" and len(s["sha256"]) == 64 and s["signature"]["name"] == "Hon. Test Judge" and s["case_id"] and not s.get("notify_failed")
    doc = judge.get(f"{RO}/{o['id']}/document")
    assert "/s/ Hon. Test Judge" in doc.text and "DRAFT" not in doc.text and doc.headers.get("X-Document-SHA256") == s["sha256"]
    raw = judge.get(f"{RO}/{o['id']}/document", params={"download": 1})
    import hashlib
    assert hashlib.sha256(raw.content).hexdigest() == s["sha256"], "downloaded bytes must match the recorded fingerprint"
    assert judge.put(f"{RO}/{o['id']}", json=_fill(pro_id)).status_code == 409           # locked
    assert judge.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Again", "attest": True}).status_code == 409
    # the case: a court referral for this judge with the order attached, two parent invitations, professional sees it in Orders + the signed document
    ref = {x["id"]: x for x in judge.get(f"{API}/court-dashboard/referrals").json()}[s["case_id"]]
    assert ref["legal_report_ordered"] is False and ref["legal_report_due"] is None  # blank order: the Professional Legal Report box was not checked
    assert ref["referral_order"]["order_id"] == o["id"] and ref["referral_order"]["sha256"] == s["sha256"] and ref["professional_id"] == pro_id
    assert [x["key"] for x in ref["requested_reports"]] == ["co_parenting", "foundation"] and ref["parent_a_email"].startswith("ana.") and ref["completion_deadline"]
    items = {x["id"]: x for x in pro.get(f"{API}/professional/orders").json()["items"]}
    assert items[s["case_id"]]["referral_order"]["order_id"] == o["id"]
    assert pro.get(f"{RO}/{o['id']}/document").status_code == 200                         # assigned professional may read the signed order
    assert new_user(API, "professional", "P2").get(f"{RO}/{o['id']}/document").status_code == 404
    # true PDF of the signed order: fingerprint of the hashed document in the footer; same relationship scope as the document
    pr = judge.get(f"{RO}/{o['id']}/document.pdf")
    assert pr.status_code == 200 and pr.headers["content-type"].startswith("application/pdf") and pr.content[:4] == b"%PDF" and pr.headers["x-document-sha256"] == s["sha256"]
    assert "signed.pdf" in pr.headers["content-disposition"]
    assert pro.get(f"{RO}/{o['id']}/document.pdf").status_code == 200
    assert other.get(f"{RO}/{o['id']}/document.pdf").status_code == 404 and new_user(API, "professional", "P3").get(f"{RO}/{o['id']}/document.pdf").status_code == 404
    assert pro.get(f"{RO}/proposed.pdf").content[:4] == b"%PDF"
    comms = judge.get(f"{API}/court-dashboard/referrals/{s['case_id']}/communications").json()
    citems = comms if isinstance(comms, list) else comms.get("items", [])
    assert any(c.get("kind") == "court_referral" and "Signed Order of Referral" in (c.get("subject") or "") for c in citems)
    hist = pro.get(f"{API}/joint/reports/{ref['case_id']}/activity").json()
    assert any("Order of Referral signed electronically" in (e.get("action") or "") for e in hist.get("access_events", []) + hist.get("lifecycle", []))
    # staff records the clerk's filing with a file-stamped PDF; judge-only void
    fr = staff.post(f"{RO}/{o['id']}/filed", data={"filed_date": date.today().isoformat()}, files={"file": ("stamped.pdf", io.BytesIO(PDF), "application/pdf")})
    assert fr.status_code == 200, fr.text
    g = judge.get(f"{RO}/{o['id']}").json()
    assert g["status"] == "filed" and g["filed_copy"]["sha256"] and "signed_html" not in g
    assert judge.get(f"{RO}/{o['id']}/filed-copy").status_code == 200 and pro.get(f"{RO}/{o['id']}/filed-copy").status_code == 200
    assert staff.post(f"{RO}/{o['id']}/void", json={"reason": "wrong child"}).status_code == 403
    assert judge.post(f"{RO}/{o['id']}/void", json={"reason": "Replaced by corrected order"}).status_code == 200
    vp = judge.get(f"{RO}/{o['id']}/document.pdf")
    assert vp.status_code == 200 and "VOID.pdf" in vp.headers["content-disposition"]
    audit = judge.get(f"{RO}/{o['id']}/audit").json()["events"]
    assert [e["action"] for e in audit] == ["created", "signed", "filed", "voided"] and all(e.get("user_email") and e.get("at") for e in audit)
    assert other.get(f"{RO}/{o['id']}/audit").status_code == 404


def test_order_started_from_existing_case_prefills_and_attaches():
    judge, pro = _bexar_judge("285th"), new_user(API, "professional", "P")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": pro_id, "cause_number": f"2026-CI-RX{uuid.uuid4().hex[:4]}", "requested_reports": ["agreement"], "protective_order": True})
    assert r.status_code == 200, r.text
    ref = r.json()
    o = judge.post(RO, json={"case_id": ref["id"]}).json()
    f = o["fields"]
    assert o["case_id"] == ref["id"] and f["cause_number"] == ref["cause_number"] and f["professional_id"] == pro_id and f["assess_agreement"] is True and f["assess_foundation"] is True and f["parent_a_email"]
    assert f["assess_legal_report"] is True                                          # a case that already requested a report pre-checks the Professional Legal Report
    assert judge.post(RO, json={"case_id": ref["id"]}).status_code == 409           # one order per case
    assert judge.post(RO, json={"case_id": "nope"}).status_code == 404
    f.update({"child_names": "Mia & Noah Ortiz", "minor_child_label": "children", "completion_deadline": (date.today() + timedelta(days=45)).isoformat(), "cost_option": "alternative", "petitioner_percent": "40", "respondent_percent": "60",
              "invite_days": "5", "register_days": "7", "report_days": "14", "incomplete_days": "10", "protective_order": True, "po_cause_number": "2025-CI-PO-1", "po_expires": "2027-03-01",
              "retainer": True, "retainer_amount": "1,500.00", "retainer_days": "14", "pay_deadline": True, "invoice_days": "30", "addl_expenses": True})
    assert judge.put(f"{RO}/{o['id']}", json=f).json()["errors"] == []
    s = judge.post(f"{RO}/{o['id']}/sign", json={"typed_name": "Hon. Case Judge", "attest": True}).json()
    assert s["status"] == "signed" and s["case_id"] == ref["id"]
    ref2 = {x["id"]: x for x in judge.get(f"{API}/court-dashboard/referrals").json()}[ref["id"]]
    assert ref2["referral_order"]["order_id"] == o["id"] and ref2["completion_deadline"] == f["completion_deadline"] and ref2["protective_order"] is True
    assert ref2["legal_report_ordered"] is True and ref2["legal_report_due"] == (date.today() + timedelta(days=45 + 14)).isoformat()
    doc = judge.get(f"{RO}/{o['id']}/document").text
    assert "MINOR CHILDREN" in doc and "40" in doc and "2025-CI-PO-1" in doc and "03/01/2027" in doc and "1,500.00" in doc and "bexar-align-referral-v3" in doc
    assert "IT IS FURTHER ORDERED" in doc and "Professional Legal Report" in doc
    # exactly one referral for the judge with that cause number (no duplicate case was opened)
    assert sum(1 for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["cause_number"] == ref["cause_number"]) == 1
