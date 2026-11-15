# Iter148: admin texting-health card (Twilio outcomes per text, no bodies)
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


def test_admin_sms_status_lists_outcomes_without_bodies():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-S{uuid.uuid4().hex[:4]}", "requested_reports": ["co_parenting"],
                                                             "parent_a_phone": "2105550123", "parent_a_text_mode": "link"})
    assert r.status_code == 200, r.text
    ref = r.json()
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    # a text attempt is logged whether or not Twilio is configured (skipped / sent / failed)
    t = pro.post(f"{API}/professional/court-referrals/{ref['id']}/text-parents")
    assert t.status_code in (200, 400), t.text
    admin = new_user(API, "professional", "SMS Admin")
    from pymongo import MongoClient
    from datetime import datetime, timezone
    mongo = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    mongo.users.update_one({"email": admin.email}, {"$set": {"role": "admin"}})
    # seed what Twilio would have left behind for this case (preview has no Twilio keys, so real sends are skipped before logging)
    now = datetime.now(timezone.utc).isoformat()
    mongo.communications.insert_many([
        {"id": f"t-{uuid.uuid4().hex[:8]}", "case_id": ref["case_id"], "kind": "invitation_sms", "channel": "sms", "to_role": "Parent A", "at": now, "provider": "twilio", "subject": "[sms]", "status": "sent", "provider_id": f"SM{uuid.uuid4().hex}", "delivery_status": "undelivered", "delivery_error_code": "30007"},
        {"id": f"t-{uuid.uuid4().hex[:8]}", "case_id": ref["case_id"], "kind": "invitation_sms", "channel": "sms", "to_role": "Parent B", "at": now, "provider": "twilio", "subject": "[sms]", "status": "failed", "error": "HTTP 400"},
    ])
    d = admin.get(f"{API}/admin/sms-status").json()
    assert set(d["counts"]) == {"delivered", "accepted", "filtered", "undelivered", "failed", "skipped"} and d["window_days"] == 30
    assert "configured" in d and d["stop_wording"] is True and "30007" in d["error_help"]
    rows = [x for x in d["rows"] if x["case_code"] in (ref.get("case_code"), ref.get("cause_number"))]
    assert len(rows) == 2, str(d["rows"][:3])
    by_role = {x["to_role"]: x for x in rows}
    assert by_role["Parent A"]["outcome"] == "filtered" and by_role["Parent A"]["error_code"] == "30007" and "10DLC" in by_role["Parent A"]["help"]
    assert by_role["Parent B"]["outcome"] == "failed" and by_role["Parent B"]["error"] == "HTTP 400"
    assert d["counts"]["filtered"] >= 1 and d["counts"]["failed"] >= 1
    assert "body" not in rows[0] and "to" not in rows[0]  # never the text or the number
    # professionals and judges cannot read the card
    assert pro.get(f"{API}/admin/sms-status").status_code == 403
    assert judge.get(f"{API}/admin/sms-status").status_code == 403
    rr = admin.post(f"{API}/admin/sms-status/refresh").json()
    assert ("checked" in rr) and (rr["ok"] or "not configured" in rr["reason"])
