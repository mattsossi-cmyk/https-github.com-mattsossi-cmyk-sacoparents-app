"""UI fixture helper (iter 135): creates a TEST judge + NEW order for the preview pro, and posts a pro message to preview parent B. `cleanup <ref_id>` removes it."""
import json
import os
import sys
import uuid

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import new_user

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
M = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
CID = "ee23aad1-1503-4022-a5ff-6f639aab2065"

if sys.argv[1] == "setup":
    pro = requests.Session()
    assert pro.post(f"{API}/auth/login", json={"email": "orders.pro.preview@sacoparentsalign.com", "password": "testpass123"}).status_code == 200
    pid = pro.get(f"{API}/auth/me").json()["id"]
    je = f"tst135_judgeui_{uuid.uuid4().hex[:6]}@sacoparentsalign.com"
    judge = new_user(API, "judge", "TEST UI Judge", email=je)
    h = uuid.uuid4().hex[:6]
    r = judge.post(f"{API}/court-dashboard/referrals", json={"parent_a_name": "Ann TESTUI", "parent_a_email": f"tst135_uia_{h}@sacoparentsalign.com", "parent_b_name": "Ben TESTUI",
                                                              "parent_b_email": f"tst135_uib_{h}@sacoparentsalign.com", "professional_id": pid, "cause_number": f"2026-CI-TUI{h[:3]}", "requested_reports": ["co_parenting"]})
    assert r.status_code == 200, r.text
    m = pro.post(f"{API}/joint/reports/{CID}/threads/b/messages", json={"text": "TEST_135 note from the pro to parent B"})
    print(json.dumps({"ref": r.json()["id"], "case": r.json().get("case_id"), "judge": je, "cause": r.json().get("cause_number"), "msg": m.status_code}))
else:
    ref = M.court_referrals.find_one({"id": sys.argv[2]})
    M.parent_messages.delete_many({"case_id": ref.get("case_id")})
    M.joint_reports.delete_many({"id": ref.get("case_id")})
    M.invitations.delete_many({"report_id": ref.get("case_id")})
    M.court_referrals.delete_one({"id": sys.argv[2]})
    M.users.delete_one({"email": sys.argv[3]})
    print("cleaned")
