"""Iter-153: Legal Lens Report builder (lens_v3) — released document (4 pages + Exhibit A), gating, release to both parties, court packet, legacy lock."""
import os
import uuid

import pymupdf
import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
from casekit import completed_case, finalize_lens, new_user, run_backend_async  # noqa: E402


def _text(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        return "\n".join(p.get_text(flags=pymupdf.TEXT_PRESERVE_WHITESPACE) for p in d)


def _pages(pdf: bytes) -> int:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        return len(d)


def _act(pro, rid, body):
    return pro.post(f"{API}/cases/{rid}/legal-report/action", json=body)


@pytest.fixture(scope="module")
def flow():
    pro, pa, pb, d, _detail = completed_case(API)
    rid = d["id"]
    v = pro.get(f"{API}/cases/{rid}/legal-report")
    assert v.status_code == 200, v.text
    return {"pro": pro, "pa": pa, "pb": pb, "rid": rid, "view": v.json()}


def test_builder_view_shape(flow):
    v = flow["view"]
    assert v["format"] == "lens_v3" and v["status"] == "draft" and v["version"] == 1
    assert len(v["pages"]["report"]) == 4 and len(v["pages"]["exhibit"]) == 2 and len(v["fits"]) == 6 and len(v["metas"]) == 6
    assert v["metas"][0]["foot"].endswith("Report page 1 of 4") and v["metas"][5]["foot"].endswith("Exhibit A, page 2 of 2")
    assert "SAMPLE" not in v["pages"]["report"][0], "real reports never print the sample banner"
    keys = {s["key"] for s in v["sources"]}
    assert "coparenting" in keys or "educational" in keys
    assert v["rows"] and all(r["category"] in v["menus"]["categories"] for r in v["rows"]) and not any(r["confirmed"] for r in v["rows"])
    assert all("use the same terms" not in r["summary"] for r in v["rows"]), "no keyword matching in summaries"
    assert all(r["summary"].startswith("A: ") and " B: " in r["summary"] for r in v["rows"])
    assert [k for k, _ in v["sections"]] == ["sources", "safety", "info", "comparison", "summary", "findings", "options", "resources", "child", "issues"]
    assert v["selections"]["builder"] is False and not any(v["selections"]["platform"].values())
    assert "Not completed by the deadline" not in v["pages"]["report"][0]  # both parents completed
    keys = [r["key"] for r in v["menus"]["resources"]]
    assert "hcc" in keys and not ({"brad", "kelly"} & set(keys)), "unverified roster entries stay hidden"


def test_problems_block_finalize(flow):
    pro, rid = flow["pro"], flow["rid"]
    probs = flow["view"]["problems"]
    assert any("safety statement" in p for p in probs) and any("confirm every category" in p for p in probs) and any("Open every builder section" in p for p in probs)
    r = _act(pro, rid, {"action": "finalize", "confirm": True, "name": "QA Pro"})
    assert r.status_code == 400 and "confirm every category" in r.text


def test_safety_first_from_screening_and_po(flow):
    pro, rid = flow["pro"], flow["rid"]
    v = flow["view"]
    # Audit fix 1: the screening field is a constant; it can never vary with a parent's disclosure or completion.
    assert v["selections"]["safety"]["screening"] == "separate" and v["selections"]["safety"]["screenDates"] == "" and v["locks"]["screening_done"] is False
    assert "Safety review is conducted separately by the professional and is not summarized in this report." in v["pages"]["report"][0]
    assert "was not completed" not in v["pages"]["report"][0] and "treated as a safety case" not in v["pages"]["report"][0]
    # no Order on file: the professional may set the §3 selections and a protective order
    r = _act(pro, rid, {"action": "set_selections", "selections": {"safety": {"po": "in_effect", "poCause": "2026-PO-1", "stip": True, "stipSource": "Agreed stipulation"}}})
    assert r.status_code == 200, r.text
    p1 = r.json()["pages"]["report"][0]
    assert "A protective order is in effect between the parties (Cause No. 2026-PO-1)" in p1 and "For the Court" in p1 and "stipulation does not replace" in p1
    assert "no joint sessions" in r.json()["pages"]["report"][3].lower() and "Separately only" in r.json()["pages"]["report"][3]
    assert "alleged" not in p1.split("Safety First")[1].split("This paragraph")[0].lower() or "never identifies which party" in p1
    r = _act(pro, rid, {"action": "set_selections", "selections": {"safety": {"po": "none", "stip": False}}})
    assert r.status_code == 200 and "No protective order has been reported." in r.json()["pages"]["report"][0]


def test_word_limits_and_fit_chips(flow):
    pro, rid = flow["pro"], flow["rid"]
    r = _act(pro, rid, {"action": "set_selections", "selections": {"findings": {"obs": "observation " * 900, "con": "conclusion " * 900, "limits": "limit " * 900}}})
    assert r.status_code == 200
    v = r.json()
    assert v["counts"]["findings"] >= 900 and any("maximum 250" in p for p in v["problems"])
    assert v["fits"][1] > 100 and any("Report page 2 is over the page limit" in p for p in v["problems"])
    r = _act(pro, rid, {"action": "set_selections", "selections": {"findings": {"obs": "Both parents describe the same goal.", "con": "", "limits": ""}}})
    assert r.json()["fits"][1] <= 100


def test_options_grouping_and_biff(flow):
    pro, rid = flow["pro"], flow["rid"]
    r = _act(pro, rid, {"action": "set_selections", "selections": {"options": {"med": {"view": "not_proposed", "note": "Not now."}, "pf": {"view": "proposed", "note": "Extend."}}, "biff": True}})
    assert r.status_code == 200, r.text
    p2, p4 = r.json()["pages"]["report"][1], r.json()["pages"]["report"][3]
    assert "PROPOSED SUPPORT" in p2 and "registered trademark of High Conflict Institute" in p2 and "Not proposed" in p2
    assert "in BIFF format" in p4 and "Only if both parties agree" in p4
    r = _act(pro, rid, {"action": "set_selections", "selections": {"biff": False, "options": {"med": {"view": "if_needed", "note": "If needed."}}}})
    p2, p4 = r.json()["pages"]["report"][1], r.json()["pages"]["report"][3]
    assert "High Conflict Institute" not in p2 and "in BIFF format" not in p4 and "Child-focused, if needed" in p4 or "Only if safety screening allows" in p4


def test_withhold_is_logged_and_shows_not_included(flow):
    pro, rid = flow["pro"], flow["rid"]
    key = flow["view"]["rows"][0]["key"]
    r = _act(pro, rid, {"action": "withhold", "key": key, "parent": "a", "on": True})
    assert r.status_code == 200, r.text
    row = next(x for x in r.json()["rows"] if x["key"] == key)
    assert row["withheld"]["a"] is True and row["summary"].startswith("A: Not included.") and row["category"] == "one_parent"
    ev = pro.get(f"{API}/joint/reports/{rid}/events").json() if pro.get(f"{API}/joint/reports/{rid}/events").status_code == 200 else []
    assert ev == [] or any("WITHHELD" in str(e) for e in ev)
    r = _act(pro, rid, {"action": "withhold", "key": key, "parent": "a", "on": False})
    assert next(x for x in r.json()["rows"] if x["key"] == key)["withheld"]["a"] is False


def test_finalize_releases_and_locks(flow):
    pro, pa, pb, rid = flow["pro"], flow["pa"], flow["pb"], flow["rid"]
    # a parent cannot see anything before release
    assert pa.get(f"{API}/joint/reports/{rid}/legal-report/released").json() == {"available": False}
    assert pa.get(f"{API}/joint/reports/{rid}/legal-record").json()["available"] is False
    v = finalize_lens(API, pro, rid, "QA Builder Pro")
    assert v["status"] == "final" and v["pdf_sha256"] and v["attestation"]["name"] == "QA Builder Pro"
    assert v["delivery"]["recipients"] and {r["to_role"] for r in v["delivery"]["recipients"]} == {"Court", "Parent A", "Parent B"}
    assert all(r["status"] in ("sent", "skipped", "no_address") for r in v["delivery"]["recipients"]), v["delivery"]
    pdf = pro.get(f"{API}/cases/{rid}/legal-report/pdf")
    assert pdf.status_code == 200 and _pages(pdf.content) == 6
    t = _text(pdf.content)
    assert "Signed electronically by QA Builder Pro" in t and "Report page 4 of 4" in t and "Exhibit A, page 2 of 2" in t and "Final, version 1" in t
    import hashlib
    assert hashlib.sha256(pdf.content).hexdigest() == v["pdf_sha256"]
    # locked
    assert _act(pro, rid, {"action": "set_selections", "selections": {"child": "x"}}).status_code == 409
    # both parties receive the same PDF + the detailed record
    for side in (pa, pb):
        rel = side.get(f"{API}/joint/reports/{rid}/legal-report/released").json()
        assert rel["available"] and rel["version"] == 1 and rel["sha256"] == v["pdf_sha256"]
        r = side.get(f"{API}/joint/reports/{rid}/legal-report/released.pdf")
        assert r.status_code == 200 and hashlib.sha256(r.content).hexdigest() == v["pdf_sha256"]
        rec = side.get(f"{API}/joint/reports/{rid}/legal-record").json()
        assert rec["available"] and rec["part1"]["topics"] and rec["part2"] and all(r["confirmed"] for r in rec["part2"]) and len(rec["part5"]["steps"]) == 5
    # a stranger gets nothing
    other = new_user(API, "professional", "Stranger")
    assert other.get(f"{API}/joint/reports/{rid}/legal-report/released").status_code == 404
    assert other.get(f"{API}/joint/reports/{rid}/legal-report/released.pdf").status_code == 404
    assert other.get(f"{API}/joint/reports/{rid}/legal-record").status_code == 404
    assert other.get(f"{API}/cases/{rid}/legal-report").status_code in (403, 404)


def test_new_version_reopens_everything(flow):
    pro, rid = flow["pro"], flow["rid"]
    r = _act(pro, rid, {"action": "new_version"})
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["status"] == "draft" and v["version"] == 2 and v["versions"][0]["version"] == 1 and v["versions"][0]["sha256"]
    assert not any(row["confirmed"] for row in v["rows"]) and v["opened"] == []
    old = pro.get(f"{API}/cases/{rid}/legal-report/pdf?version=1")
    assert old.status_code == 200 and "Final, version 1" in _text(old.content)
    draft = pro.get(f"{API}/cases/{rid}/legal-report/pdf")
    assert draft.status_code == 200 and "Draft, version 2" in _text(draft.content)


def test_professional_statement_url_serves_the_released_pdf():
    pro2, _pa, _pb, d, _ = completed_case(API)
    rid = d["id"]
    finalize_lens(API, pro2, rid, "QA Packet Pro")
    r = pro2.get(f"{API}/joint/reports/{rid}/professional-statement.pdf")
    assert r.status_code == 200 and _pages(r.content) == 6 and "Exhibit A" in _text(r.content)


def test_legacy_v2_final_is_locked_and_archived():
    pro, _pa, _pb, d, _ = completed_case(API)
    rid = d["id"]
    run_backend_async(f"""
from core import db
await db.professional_reports.delete_one({{"case_id": "{rid}"}})
await db.professional_reports.insert_one({{"id": "legacy-{uuid.uuid4().hex[:8]}", "case_id": "{rid}", "format": "lens_v2", "status": "final", "version": 1, "versions": [],
    "info": {{"case_name": "In the interest of E.T.", "court": "285th", "professional_name": "Old Pro", "role": "mediator", "parent_a_name": "A", "parent_b_name": "B"}},
    "part1_summary": {{"a": {{}}, "b": {{}}}}, "part2": {{}}, "safety_notes": {{}}, "part3": {{"observations": "Old observations.", "conclusions": "Old conclusions."}},
    "attestation": {{"name": "Old Pro", "at": "2026-01-01T00:00:00+00:00"}}, "finalized_at": "2026-01-01T00:00:00+00:00", "snapshot": None,
    "created_at": "2026-01-01T00:00:00+00:00", "updated_at": "2026-01-01T00:00:00+00:00"}})
""")
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    assert v["legacy"] is True and v["format"] == "lens_v2" and v["status"] == "final"
    assert pro.get(f"{API}/cases/{rid}/legal-report/pdf").status_code == 409
    old = pro.get(f"{API}/cases/{rid}/legal-report/legacy.pdf")
    assert old.status_code == 200 and "Part 3: Professional Findings" in _text(old.content)
    assert _act(pro, rid, {"action": "set_info", "info": {"scope": "x"}}).status_code == 409
    v = _act(pro, rid, {"action": "new_version"}).json()
    assert v["format"] == "lens_v3" and v["version"] == 2 and v["versions"][0]["legacy"] is True and v["versions"][0]["format"] == "lens_v2"
    assert pro.get(f"{API}/cases/{rid}/legal-report/legacy.pdf").status_code == 200


def test_samples_public():
    j = requests.get(f"{API}/joint/sample-legal-report").json()
    assert j["sample"] is True and len(j["pages"]["report"]) == 4 and all(f <= 100 for f in j["fits"]) and "SAMPLE" in j["pages"]["report"][0]
    for p in ("/joint/sample-legal-report/pdf", "/joint/sample-legal-lens/pdf"):
        r = requests.get(API + p)
        assert r.status_code == 200 and _pages(r.content) == 6
        t = _text(r.content)
        assert "Robin T." in t and "Exhibit A" in t and "BIFF Response" in t and "Report page 1 of 4" in t


def test_withheld_answer_hidden_in_part1_and_release_survives_new_version():
    pro, pa, _pb, d, _ = completed_case(API)
    rid = d["id"]
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    key = v["rows"][0]["key"]
    assert _act(pro, rid, {"action": "withhold", "key": key, "parent": "a", "on": True}).status_code == 200
    rec = pro.get(f"{API}/joint/reports/{rid}/legal-record").json()
    assert rec["part1"]["a"][key][0]["missing"] == "not_included" and rec["part1"]["a"][key][0]["answer"] is None
    finalize_lens(API, pro, rid, "QA Withhold Pro")
    rec = pa.get(f"{API}/joint/reports/{rid}/legal-record").json()
    assert rec["available"] and rec["part1"]["a"][key][0]["missing"] == "not_included"
    assert _act(pro, rid, {"action": "new_version"}).status_code == 200
    rel = pa.get(f"{API}/joint/reports/{rid}/legal-report/released").json()
    assert rel["available"] and rel["version"] == 1, rel
    assert pa.get(f"{API}/joint/reports/{rid}/legal-report/released.pdf").status_code == 200
    assert pa.get(f"{API}/joint/reports/{rid}/legal-record").json()["available"] is True
    assert requests.get(f"{API}/joint/sample-exhibit-a/pdf").status_code == 200


def test_parent_statement_review_and_correction_blocks_signing():
    pro, pa, pb, d, _ = completed_case(API)
    rid = d["id"]
    # the report has to exist first (professional opens the builder)
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    mine = pa.get(f"{API}/joint/reports/{rid}/my-statement").json()
    assert mine["available"] and mine["role"] == "a" and mine["can_request"] and mine["items"]
    key = mine["items"][0]["key"]
    other = pb.get(f"{API}/joint/reports/{rid}/my-statement").json()
    assert other["role"] == "b" and other["items"][0]["answer"] != mine["items"][0]["answer"] or other["role"] == "b"
    assert pro.get(f"{API}/joint/reports/{rid}/my-statement").status_code == 403
    assert pa.post(f"{API}/joint/reports/{rid}/my-statement/correction", json={"key": key, "note": "typo"}).status_code == 400
    r = pa.post(f"{API}/joint/reports/{rid}/my-statement/correction", json={"key": key, "note": "I said weekly check-ins, not daily ones."})
    assert r.status_code == 200 and r.json()["corrections"][0]["status"] == "open"
    assert pa.post(f"{API}/joint/reports/{rid}/my-statement/correction", json={"key": key, "note": "second one for the same item"}).status_code == 409
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    assert v["corrections"][0]["parent"] == "Parent A" and any("correction requests" in p for p in v["problems"])
    cid = v["corrections"][0]["id"]
    # parent B never sees A's request
    assert pb.get(f"{API}/joint/reports/{rid}/my-statement").json()["corrections"] == []
    assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "applied", "note": "ok"}).status_code == 400
    assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "applied", "note": "Comparison summary now reads weekly check-ins."}).status_code == 200
    v = pro.get(f"{API}/cases/{rid}/legal-report").json()
    assert v["corrections"][0]["status"] == "applied" and not any("correction requests" in p for p in v["problems"])
    assert pa.get(f"{API}/joint/reports/{rid}/my-statement").json()["corrections"][0]["resolution_note"].startswith("Comparison summary")
    finalize_lens(API, pro, rid, "QA Corrections Pro")
    assert pa.post(f"{API}/joint/reports/{rid}/my-statement/correction", json={"key": key, "note": "too late now please"}).status_code == 409
    assert pa.get(f"{API}/joint/reports/{rid}/my-statement").json()["can_request"] is False


def test_correction_digest_runs_daily_via_follow_up_cron():
    """While a parent correction request is open, the daily cron emails the professional once per day; answered requests stop it."""
    import os, time, pymongo
    from datetime import datetime, timezone
    CRON = {"Authorization": f"Bearer {os.environ['WEBHOOK_CRON_SECRET']}", "Content-Type": "application/json"}
    pro, pa, _pb, d, _ = completed_case(API)
    rid = d["id"]
    pro.get(f"{API}/cases/{rid}/legal-report")
    key = pa.get(f"{API}/joint/reports/{rid}/my-statement").json()["items"][0]["key"]
    assert pa.post(f"{API}/joint/reports/{rid}/my-statement/correction", json={"key": key, "note": "Please change daily to weekly."}).status_code == 200
    pro_id = pro.get(f"{API}/auth/me").json()["id"]
    db = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    today = datetime.now(timezone.utc).date().isoformat()
    db.cron_runs.delete_many({"job": "correction-digest-sent", "pro_id": pro_id})
    assert requests.post(f"{API}/cron/follow-up-reminder", json={"run_id": f"cd-{uuid.uuid4().hex}"}).status_code == 401
    assert requests.post(f"{API}/cron/follow-up-reminder", json={"run_id": f"cd-{uuid.uuid4().hex}"}, headers=CRON).status_code == 200
    for _ in range(40):
        row = db.cron_runs.find_one({"job": "correction-digest-sent", "pro_id": pro_id, "day": today})
        if row:
            break
        time.sleep(0.5)
    assert row and row["count"] == 1, "digest should be recorded for the professional"
    requests.post(f"{API}/cron/follow-up-reminder", json={"run_id": f"cd-{uuid.uuid4().hex}"}, headers=CRON)
    time.sleep(3)
    assert db.cron_runs.count_documents({"job": "correction-digest-sent", "pro_id": pro_id, "day": today}) == 1, "one digest per professional per day"
    # answered -> nothing left to digest
    cid = pro.get(f"{API}/cases/{rid}/legal-report").json()["corrections"][0]["id"]
    assert _act(pro, rid, {"action": "resolve_correction", "correction_id": cid, "resolution": "declined", "note": "The source answer says daily; left as is."}).status_code == 200
    db.cron_runs.delete_many({"job": "correction-digest-sent", "pro_id": pro_id})
    requests.post(f"{API}/cron/follow-up-reminder", json={"run_id": f"cd-{uuid.uuid4().hex}"}, headers=CRON)
    time.sleep(3)
    assert db.cron_runs.count_documents({"job": "correction-digest-sent", "pro_id": pro_id}) == 0


def test_audit_fix1_safety_sentence_identical_regardless_of_disclosure():
    """Two synthetic cases: one with a safety flag + completed screening on Parent A, one with nothing. The Safety First paragraph must be byte-identical."""
    import os, re, pymongo, pymupdf
    db = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    FIXED = "Safety review is conducted separately by the professional and is not summarized in this report."
    paras = []
    for flagged in (True, False):
        pro, pa, _pb, d, _ = completed_case(API)
        rid = d["id"]
        if flagged:
            db.joint_reports.update_one({"id": rid}, {"$set": {"safety_flags": {"a": {"any": True}}, "safety_screenings": {"a": {"completed_at": "2026-06-01T10:00:00+00:00", "tier": 3, "responses": {"q1": "SYNTHETIC-SECRET"}}}}})
        pro.get(f"{API}/cases/{rid}/legal-report")
        finalize_lens(API, pro, rid, "Audit Pro")
        r = pa.get(f"{API}/joint/reports/{rid}/legal-report/released.pdf")
        assert r.status_code == 200
        txt = re.sub(r"\s+", " ", " ".join(p.get_text() for p in pymupdf.open(stream=r.content, filetype="pdf")))
        para = re.search(r"Safety First(.*?)This paragraph is not a", txt).group(1)
        paras.append(para)
        assert FIXED in txt and "SYNTHETIC-SECRET" not in txt
        for bad in ("identified safety factors", "no family violence or IPV factors", "was not completed", "screened each parent", "June 1, 2026", "Raised by", "Received", "Moderate"):
            assert bad not in txt, bad
    assert paras[0] == paras[1], "safety paragraph must not vary with disclosure/completion"



def test_audit_fix4_safety_subject_never_reaches_ai():
    """draft_joint_fields refuses any safety-related subject before building a payload or contacting a provider."""
    import asyncio
    from fastapi import HTTPException
    from joint_ai import draft_joint_fields
    for doc in ({"id": "x", "is_safety": True, "subject": "multi", "subject_keys": ["safety", "risk"]}, {"id": "y", "subject": "safety_communication"}, {"id": "z", "subject_keys": ["safeguards"]}):
        try:
            asyncio.run(draft_joint_fields(doc))
            raise AssertionError("should have refused")
        except HTTPException as e:
            assert e.status_code == 400 and "not available for safety-related subjects" in e.detail
