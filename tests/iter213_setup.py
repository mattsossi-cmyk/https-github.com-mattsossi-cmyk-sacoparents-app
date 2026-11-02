import os, sys, uuid, json, requests
from datetime import datetime, timedelta, timezone
from pymongo import MongoClient

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
mode = sys.argv[1]
if mode == "setup":
    x = uuid.uuid4().hex[:6]
    db.safety_reviews.insert_one({"review_id": f"rev_TEST_ui_{x}", "user_id": f"test_old_{x}", "tier": "amber", "status": "pending",
                                  "answers": {}, "flags": {}, "contact": {},
                                  "created_at": (datetime.now(timezone.utc) - timedelta(hours=30)).isoformat()})
    s = requests.Session()
    email = f"test_ui_{x}@test.com"
    r = s.post(f"{API}/auth/register", json={"email": email, "password": "TestPass123!", "name": "TEST UI Amber",
                                             "ack_privacy_notice": True, "consent_sensitive_info": True})
    uid = r.json()["user"]["user_id"]
    ans = {f"C{i}": "no" for i in range(1, 10)} | {"C10": "not", "C2": "yes", "X1": "yes"}
    print(s.post(f"{API}/self-journey/{uid}/safety-check", json={"answers": ans}).json().get("safety"))
    rid = db.safety_reviews.find_one({"user_id": uid})["review_id"]
    print(json.dumps({"old": f"rev_TEST_ui_{x}", "new": rid, "uid": uid, "email": email}))
else:
    print(db.safety_reviews.update_many({"review_id": {"$regex": "^rev_TEST_ui_"}, "status": "pending"},
                                        {"$set": {"status": "test_closed"}}).modified_count)
