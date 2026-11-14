# Iter138 regression: Orders list (GET /api/professional/orders) must expose notice_ack_at after a parent signs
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


def test_orders_list_shows_notice_ack_from_email():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    me = pro.get(f"{API}/auth/me").json()
    ref = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-R{uuid.uuid4().hex[:4]}", "requested_reports": ["co_parenting"]}).json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    inv = pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]
    tok = [i for i in inv if i["role"] == "a"][0]["link"].split("invite=")[-1]
    import requests
    r = requests.post(f"{API}/invitations/{tok}/notice-ack", json={"signature_name": "Ann Test", "accepted": ["confidentiality", "professional", "ai"]})
    assert r.status_code == 200, r.text
    # Join parent A (email-signed ack carries over to the case on accept)
    inv_a = [i for i in inv if i["role"] == "a"][0]
    pa = new_user(API, "parent", "Parent A", email=inv_a["invitee_email"], invite=tok)
    assert pa.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
    orders = pro.get(f"{API}/professional/orders").json()
    orders = orders if isinstance(orders, list) else orders.get("items", [])
    o = next((x for x in orders if x["id"] == ref["id"]), None)
    assert o, f"order missing: {str(orders)[:300]}"
    assert o["case"]["participants"]["a"]["progress"]["notice_ack_at"]
    assert o["case"]["participants"]["b"]["progress"]["notice_ack_at"] is None
