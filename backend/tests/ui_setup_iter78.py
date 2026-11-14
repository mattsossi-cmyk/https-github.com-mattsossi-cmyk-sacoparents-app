"""Iter 78 helper: create a fresh judge + court order for orders.pro.preview@example.com (UI test data)."""
import json
import os
import sys
import uuid

import requests
from dotenv import dotenv_values

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"

pro = requests.Session()
r = pro.post(f"{API}/auth/login", json={"email": "orders.pro.preview@example.com", "password": "testpass123"})
assert r.status_code == 200, r.text
me = pro.get(f"{API}/auth/me").json()
judge = new_user(API, "judge", "TEST_UI Judge")
pa = f"t_ui_pa_{uuid.uuid4().hex[:6]}@example.com"
pb = f"t_ui_pb_{uuid.uuid4().hex[:6]}@example.com"
r = judge.post(f"{API}/court-dashboard/referrals", json={
    "professional_id": me["id"], "cause_number": f"TEST-2026-CI-{uuid.uuid4().hex[:4]}",
    "parent_a_name": "TEST Ann UI", "parent_a_email": pa, "parent_b_name": "TEST Ben UI", "parent_b_email": pb,
    "requested_reports": ["family_violence", "co_parenting"], "note": "UI test order"})
assert r.status_code == 200, r.text
ref = r.json()
print(json.dumps({"ref_id": ref["id"], "case_id": ref.get("case_id"), "cause": ref["cause_number"], "pa": pa, "pb": pb, "judge": judge.email, "pro_name": me.get("name")}))
