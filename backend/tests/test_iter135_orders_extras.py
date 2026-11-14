"""Iter 135: order finish (closing note → judge), reply templates, case-level unread, per-parent progress (counts only),
read receipts for the professional, court-ordered video in parent invitations, captions route for the new video."""
import os
import sys
import uuid

import pymongo
import requests
from dotenv import dotenv_values, load_dotenv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from casekit import court_case, fill, new_user, ref_parents

load_dotenv("/app/backend/.env")
API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"
ROOT = API[:-4]
MONGO = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _order(judge, pro):
    me = pro.get(f"{API}/auth/me").json()
    r = judge.post(f"{API}/court-dashboard/referrals", json={**ref_parents(), "professional_id": me["id"], "cause_number": f"2026-CI-F{uuid.uuid4().hex[:4]}", "requested_reports": ["family_violence", "co_parenting"]})
    assert r.status_code == 200, r.text
    return r.json()


def _join(pro, ref):
    case = court_case(API, pro, ref).json()
    out = {}
    for inv in case["invitations"]:
        tok = inv["link"].split("invite=")[-1]
        s = new_user(API, "parent", f"Parent {inv['role'].upper()}", email=inv["invitee_email"], invite=tok)
        assert s.post(f"{API}/joint/invitations/accept", json={"code": tok}).status_code == 200
        out[inv["role"]] = s
    return out["a"], out["b"], case


def test_finish_order_with_closing_note():
    judge, pro = new_user(API, "judge", "Finish Judge"), new_user(API, "professional", "Finish Pro")
    ref = _order(judge, pro)
    assert pro.post(f"{API}/professional/orders/{ref['id']}/finish", json={"note": "Parents settled."}).status_code == 400  # still pending
    pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept")
    assert pro.post(f"{API}/professional/orders/{ref['id']}/finish", json={"note": "ok"}).status_code == 400  # note too short
    r = pro.post(f"{API}/professional/orders/{ref['id']}/finish", json={"note": "Parents reached a mediated agreement; no further assessment needed."})
    assert r.status_code == 200, r.text
    o = r.json()
    assert o["stage"] == "finished" and o["closed"] and o["closing_note"].startswith("Parents reached")
    assert pro.post(f"{API}/professional/orders/{ref['id']}/finish", json={"note": "again please"}).status_code == 400
    assert MONGO.joint_reports.find_one({"id": ref["case_id"]})["archived"] is True
    note = MONGO.communications.find_one({"case_id": ref["id"], "kind": "court_order_closed"})
    assert note and note["to_role"] == "Court"
    row = next(x for x in judge.get(f"{API}/court-dashboard/referrals").json() if x["id"] == ref["id"])
    assert row["status"] == "closed" and row["stage"]["label"] == "Closed by professional" and row["closing_note"]
    other = new_user(API, "professional", "Other")
    assert other.post(f"{API}/professional/orders/{ref['id']}/finish", json={"note": "not mine at all"}).status_code == 404
    assert pro.get(f"{API}/professional/orders").json()["counts"]["finished"] >= 1


def test_reply_templates_defaults_save_and_reset():
    pro, parent_like = new_user(API, "professional", "Template Pro"), new_user(API, "judge", "Not Pro")
    d = pro.get(f"{API}/me/reply-templates").json()["templates"]
    assert [t["key"] for t in d] == ["welcome", "reminder", "next_steps"] and all(not t["custom"] for t in d) and "{parent}" in d[0]["text"]
    saved = pro.put(f"{API}/me/reply-templates", json={"welcome": "Hi {parent}, welcome aboard.", "reminder": "", "next_steps": ""}).json()["templates"]
    assert saved[0]["custom"] and saved[0]["text"] == "Hi {parent}, welcome aboard." and not saved[1]["custom"]
    again = pro.get(f"{API}/me/reply-templates").json()["templates"]
    assert again[0]["text"] == "Hi {parent}, welcome aboard."
    assert parent_like.get(f"{API}/me/reply-templates").status_code == 403


def test_progress_receipts_and_case_unread():
    judge, pro = new_user(API, "judge", "Progress Judge"), new_user(API, "professional", "Progress Pro")
    ref = _order(judge, pro)
    pro.post(f"{API}/professional/court-referrals/{ref['id']}/accept")
    pa, pb, case = _join(pro, ref)
    cid = case["id"]
    # draft progress is counts only; the professional sees a percent, never answers
    assert pa.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 3, "total": 12}).json()["percent"] == 25
    assert pro.put(f"{API}/joint/reports/{cid}/progress", json={"answered": 1, "total": 2}).status_code == 404  # not a participant
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    pa_p, pb_p = o["case"]["participants"]["a"]["progress"], o["case"]["participants"]["b"]["progress"]
    assert pa_p["assessment"] == 25 and pb_p["assessment"] == 0 and pa_p["foundation"] == 0 and pa_p["foundation_shared"] is False
    assert "answers" not in str(o)
    # Foundation Statement percent from the parent's own statement (13 fields)
    pa.put(f"{API}/foundation/mine", json={"fields": {"child_name": "Jo", "shared_purpose": "Keep Jo steady", "vision": "A calm home", "priorities": ["school"], "commitments": ["be on time"]}})
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["foundation"] == round(5 * 100 / 13)
    # read receipts: pro writes to A; nothing seen yet; A opens → seen
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Hello A"})
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["parent_seen"]["a"] == {"last_seen_at": None, "unseen": 1, "sent": 1} and o["parent_seen"]["b"]["sent"] == 0
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 1  # does not mark read
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 1
    # parent dashboard list carries the badge count; the case page reports new_count once, flags the new message, then marks read
    assert next(x for x in pa.get(f"{API}/joint/reports").json() if x["id"] == cid)["unread_messages"] == 1
    th = pa.get(f"{API}/joint/reports/{cid}/threads").json()
    assert th["new_count"] == 1 and sum(1 for m in th["messages"] if m.get("new")) == 1, th
    assert next(x for x in pa.get(f"{API}/joint/reports").json() if x["id"] == cid)["unread_messages"] == 0
    assert pa.get(f"{API}/joint/reports/{cid}/threads").json()["new_count"] == 1  # still "new" on a quick re-open; badge count is 0
    assert pa.get(f"{API}/joint/reports/{cid}/threads/unread").json()["unread"] == 0
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["parent_seen"]["a"]["unseen"] == 0 and o["parent_seen"]["a"]["last_seen_at"]
    t = pro.get(f"{API}/joint/reports/{cid}/threads").json()["threads"]["a"]
    assert t["last_seen_at"] and t["unseen"] == 0
    # completion → 100 and by_case breakdown for the parent badge
    pa.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Got it"})
    pro.post(f"{API}/joint/reports/{cid}/threads/a/messages", json={"text": "Two"})
    me = pa.get(f"{API}/me/unread-messages").json()
    assert me["unread"] == 1 and me["by_case"] == {cid: 1}
    fill(API, pa, cid, "alpha")
    fill(API, pb, cid, "beta")
    o = pro.get(f"{API}/professional/orders/{ref['id']}").json()
    assert o["case"]["participants"]["a"]["progress"]["assessment"] == 100 and o["case"]["participants"]["b"]["progress"]["assessment"] == 100


def test_invitation_email_carries_court_ordered_video_and_assets_serve():
    sys.path.insert(0, "/app/backend")
    from court_workflow import _court_invite_html
    from joint_helpers import InviteSpec, _invite_email_content
    spec = InviteSpec(report_id="r", role="a", invitee_name="Ann", invitee_email="a@example.com", inviter_name="Pro", child_name="Jo", subject_label="Co-Parenting", code="SA-1", via_professional=True, court_ordered=True)
    html = _invite_email_content(spec, "tok")[1]
    assert "/court-ordered" in html and "court-ordered-parents-thumb.jpg" in html
    assert "IMPORTANT NOTICE" in html and "Confidentiality and Protection of Your Information" in html and "No Attorney-Client or Therapeutic Relationship" in html
    assert "does not create an attorney-client relationship or a therapeutic relationship" in html and "mandatory reporting requirements" in html
    assert "4. Your Acknowledgment" in html and "/acknowledge/tok" in html and "acknowledge and sign" in html and "Agreement Starts with Alignment." in html
    assert "Artificial Intelligence (AI) Generated Materials" in html and "My Voice. My Words. My Perspective." in html
    plain = _invite_email_content(InviteSpec(report_id="r", role="a", invitee_name="Ann", invitee_email="a@example.com", inviter_name="Pro", child_name="Jo", subject_label="Co-Parenting", code="SA-1"), "tok")[1]
    assert "/court-ordered" not in plain  # private (non-court) cases keep the plain invitation
    court_html = _court_invite_html({"court_name": "Court", "cause_number": "1"}, {"name": "Pro"}, {"token": "t", "invitee_name": "Ann", "code": "SA-1"}, "Align")
    assert "court-ordered-parents-thumb.jpg" in court_html and "does not create an attorney-client relationship or a therapeutic relationship" in court_html
    assert "attorney-client" not in plain
    for path, ctype in (("/court-ordered-parents.mp4", "video/mp4"), ("/court-ordered-parents-poster.jpg", "image/jpeg"), ("/court-ordered-parents-thumb.jpg", "image/jpeg"), ("/api/media/captions/court-ordered-parents.vtt", "text/vtt")):
        r = requests.get(f"{ROOT}{path}", timeout=20, headers={"Range": "bytes=0-100"} if path.endswith(".mp4") else {})
        assert r.status_code in (200, 206) and ctype in r.headers.get("content-type", ""), (path, r.status_code, r.headers.get("content-type"))
    assert requests.post(f"{API}/video-stats/event", json={"video": "court-ordered-parents", "page": "court-ordered", "event": "play"}, timeout=10).status_code == 200
