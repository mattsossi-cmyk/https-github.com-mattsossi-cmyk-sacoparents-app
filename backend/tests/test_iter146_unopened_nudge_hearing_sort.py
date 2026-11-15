# Iter146: unopened private-link auto re-send (3 days) with professional notice; nearest-unfiled-hearing-first ordering of the Orders list
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user, ref_parents, run_backend_async  # noqa: E402

API = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/") + "/api"
if API == "/api":
    from dotenv import load_dotenv
    load_dotenv("/app/frontend/.env")
    API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"


def _refer(judge, pro, **extra):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-N{uuid.uuid4().hex[:4]}", **extra})
    assert r.status_code == 200, r.text
    return r.json()


def _comms(sess, case_id):
    c = sess.get(f"{API}/joint/reports/{case_id}/communications").json()
    return c if isinstance(c, list) else c.get("items", [])


def test_orders_sorted_by_nearest_unfiled_hearing():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    newest_no_hearing = None
    far = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=45)).isoformat())
    in5 = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=5)).isoformat())
    in1 = _refer(judge, pro, requested_reports=["agreement"], hearing_date=(date.today() + timedelta(days=1)).isoformat())
    newest_no_hearing = _refer(judge, pro, requested_reports=["agreement"])
    ids = [o["id"] for o in pro.get(f"{API}/professional/orders").json()["items"]]
    assert ids[:2] == [in1["id"], in5["id"]]                       # nearest unfiled hearing first
    assert ids[2:] == [newest_no_hearing["id"], far["id"]]          # then newest-first as before


def test_unopened_link_is_resent_after_three_days_and_professional_told():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["co_parenting"], parent_b_text_mode="none")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").status_code == 200   # both links delivered now
    inv = {i["role"]: i for i in pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]}
    # Parent A opens theirs; Parent B never does
    import requests
    assert requests.get(f"{API}/joint/invitations/lookup/{inv['a']['link'].split('invite=')[-1]}").status_code == 200
    before = len([c for c in _comms(pro, ref["case_id"]) if c["kind"] == "invitation"])
    later = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    # The whole time-travel scenario runs in a fresh interpreter (own event loop); it reports Parent B's invitation-email count after each step.
    import json
    out = json.loads(run_backend_async(f"""
from datetime import datetime, timedelta
from core import db
from link_nudges import run_unopened_link_nudges
later = datetime.fromisoformat({later!r})
async def b_count():
    return await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation", "to_role": "Parent B"}})
out = []
await run_unopened_link_nudges()                               # today: nothing is 3 days old yet
out.append(await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation"}}))
await run_unopened_link_nudges(later)                          # 4 days later: B re-sent, A (opened) not
out.append(await b_count())
await run_unopened_link_nudges(later)                          # same day again: 3-day spacing
out.append(await b_count())
await run_unopened_link_nudges(later + timedelta(days=4))      # second and last automatic re-send
out.append(await b_count())
await run_unopened_link_nudges(later + timedelta(days=8))      # cap reached
out.append(await b_count())
print(json.dumps(out))
"""))
    assert out == [before, 2, 2, 3, 3], out
    comms = _comms(pro, ref["case_id"])
    assert len([c for c in comms if c["kind"] == "invitation" and c.get("to_role") == "Parent A"]) == 1, "the opened link (A) is never re-sent"
    pro_note = [c for c in comms if c["kind"] == "unopened_link_nudge"]
    assert len(pro_note) == 2 and pro_note[0]["to_role"] == "Professional" and "Parent B" in pro_note[0]["subject"]
    inv2 = {i["role"]: i for i in pro.get(f"{API}/professional/court-referrals/{ref['id']}/invites").json()["invitations"]}
    assert inv2["b"]["opens"] == 0
    # the case history records the automatic re-send
    hist = pro.get(f"{API}/joint/reports/{ref['case_id']}/activity").json()
    assert any("re-sent automatically to Parent B" in (e.get("action") or "") for e in hist["lifecycle"]), str(hist["lifecycle"])[:300]


def test_auto_nudge_never_texts_on_protective_or_family_violence_orders():
    judge, pro = new_user(API, "judge", "J"), new_user(API, "professional", "P")
    ref = _refer(judge, pro, requested_reports=["family_violence", "co_parenting"], parent_a_phone="2105550123", parent_a_text_mode="link", parent_b_phone="2105550124", parent_b_text_mode="link")
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept").status_code == 200
    assert pro.post(f"{API}/professional/court-referrals/{ref['id']}/send-invites").status_code == 200
    later = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    import json
    out = json.loads(run_backend_async(f"""
from datetime import datetime
from core import db
from link_nudges import run_unopened_link_nudges, _text_held
rep = await db.joint_reports.find_one({{"id": {ref["case_id"]!r}}}, {{"_id": 0}})
held = await _text_held(rep)
await run_unopened_link_nudges(datetime.fromisoformat({later!r}))
sms = await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation_sms", "at": {{"$gte": {later[:10]!r}}}}})
emails = await db.communications.count_documents({{"case_id": {ref["case_id"]!r}, "kind": "invitation"}})
print(json.dumps({{"held": held, "sms_after_nudge": sms, "emails": emails}}))
"""))
    assert out["held"] is True and out["sms_after_nudge"] == 0 and out["emails"] == 4, out   # 2 original + 2 automatic re-sends by email only
    note = [c for c in _comms(pro, ref["case_id"]) if c["kind"] == "unopened_link_nudge"]
    assert len(note) == 2
