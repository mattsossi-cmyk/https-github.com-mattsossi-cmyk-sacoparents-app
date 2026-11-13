"""Court referral opens the case + both private parent links at submission; safety screen always first; pro gets links,
emails them (or the court does); decline voids links; parents can register with their token."""
import os
import sys
import uuid

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ENV = dotenv_values("/app/backend/.env")
MONGO = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]


def _judge():
    j = new_user(API, "judge", "Referral Judge")
    MONGO.users.update_one({"email": j.email}, {"$set": {"approved": True}})
    return j


def _body(pro_id, **over):
    u = uuid.uuid4().hex[:6]
    return {"professional_id": pro_id, "cause_number": f"2026CI-{u}", "court_name": "Test District Court", "child_initials": "E.T.", "requested_reports": ["co_parenting"],
            "parent_a_name": "Ana Test", "parent_a_email": f"t_pa_{u}@example.com", "parent_b_name": "Ben Test", "parent_b_email": f"t_pb_{u}@example.com", **over}


def test_submission_opens_case_with_two_private_links_and_safety_first():
    judge, pro = _judge(), new_user(API, "professional", "Referral Pro")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    r = judge.post(f"{API}/court-dashboard/referrals", json=_body(pro_id))
    assert r.status_code == 200, r.text
    ref = r.json()
    assert ref["case_id"] and ref["invites_emailed"] is False
    assert [x["key"] for x in ref["requested_reports"]] == ["family_violence", "co_parenting"]
    case = MONGO.joint_reports.find_one({"id": ref["case_id"]})
    assert case["status"] == "pending_invite" and case["professional_id"] == pro_id and case["court"]["cause_number"] == ref["cause_number"] and case["opened_by_court"] is True
    assert case["subject"] == "co_parenting" and case["is_safety"] is False  # main case = first non-safety report; safety case is one click from the case page
    invs = list(MONGO.invitations.find({"report_id": ref["case_id"]}))
    assert sorted(i["role"] for i in invs) == ["a", "b"] and all(i["status"] == "pending" for i in invs)
    # the judge never sees tokens
    assert "token" not in r.text and all(i["token"] not in r.text for i in invs)
    # pro sees both links/codes, then accepts -> straight to the open case
    links = pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()
    assert len(links["invitations"]) == 2 and all(x["link"].startswith("http") and x["code"] == ref["case_code"] for x in links["invitations"])
    other = new_user(API, "professional", "Other Pro")
    assert other.get(f"{API}/professional/court-referrals/{ref['id']}/invites").status_code == 404
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").status_code == 400  # must accept first
    assert ref["case_code"].split("-")[2] == "COP"  # Case ID follows the main (non-safety) report
    acc = pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").json()
    assert acc["next"] == f"/joint/{ref['case_id']}"
    sent = pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").json()
    assert sent == {"ok": True, "sent": 2}
    assert pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invites_emailed_by"] == "professional"
    # a parent can register with their own token (fixture emails => no real mail)
    inv_a = next(i for i in invs if i["role"] == "a")
    parent = new_user(API, "parent", "Ana Test", email=inv_a["invitee_email"], invite=inv_a["token"])
    assert parent.get(f"{API}/auth/me").json()["role"] == "parent"


def test_court_can_email_parents_at_submission_and_validation():
    judge, pro = _judge(), new_user(API, "professional", "Referral Pro 2")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    assert judge.post(f"{API}/court-dashboard/referrals", json=_body(pro_id, parent_b_email="")).status_code == 400
    assert judge.post(f"{API}/court-dashboard/referrals", json=_body(pro_id, parent_b_name="")).status_code == 400
    same = _body(pro_id)
    same["parent_b_email"] = same["parent_a_email"]
    assert judge.post(f"{API}/court-dashboard/referrals", json=same).status_code == 400
    r = judge.post(f"{API}/court-dashboard/referrals", json=_body(pro_id, requested_reports=[], email_parents=True))
    assert r.status_code == 200, r.text
    ref = r.json()
    assert ref["invites_emailed"] is True and ref["invites_emailed_at"]
    assert [x["key"] for x in ref["requested_reports"]] == ["family_violence"]
    case = MONGO.joint_reports.find_one({"id": ref["case_id"]})
    assert case["is_safety"] is True  # only the safety assessment was requested
    links = pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()
    assert links["invites_emailed_by"] == "court"
    rows = judge.get(f"{API}/court-dashboard/referrals").json()
    assert any(x["id"] == ref["id"] for x in rows)


def test_decline_voids_links_and_closes_unstarted_case():
    judge, pro = _judge(), new_user(API, "professional", "Referral Pro 3")
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    ref = judge.post(f"{API}/court-dashboard/referrals", json=_body(pro_id)).json()
    inv = MONGO.invitations.find_one({"report_id": ref["case_id"], "role": "b"})
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/decline", json={"reason": "Conflict of interest"}).status_code == 200
    case = MONGO.joint_reports.find_one({"id": ref["case_id"]})
    assert case["status"] == "cancelled" and case["archived"] is True
    assert all(i["status"] == "cancelled" for i in MONGO.invitations.find({"report_id": ref["case_id"]}))
    r = requests.post(f"{API}/auth/register", json={"name": "Ben", "email": inv["invitee_email"], "password": "testpass123", "role": "parent", "invite": inv["token"], "agreements_accepted": False}, timeout=10)
    assert r.status_code == 403  # voided link cannot be used
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").status_code == 404
