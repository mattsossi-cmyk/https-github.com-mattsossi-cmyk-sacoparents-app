# Iter 190: signed Foundation Statement lock (server guard) + agreement history (view, signed view, PDF).
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import agreement_logic as logic  # noqa: E402
import test_signing_amendments_iter186 as t  # noqa: E402

ST = f"{t.BASE_URL}/api/foundation-statement"


def test_history_unit():
    state = {
        "original": {"effectiveAt": "2026-10-01T10:00:00+00:00", "versionId": "6-aaa", "openCount": 2,
                     "lines": [["section", "Holidays", ""], ["item", "x", "y"], ["section", "Expenses", ""], ["note", "", "2 topics…"]]},
        "amendments": [{"number": 1, "signedAt": "2026-10-05T10:00:00+00:00", "versionId": "7-bbb", "linkedTo": "6-aaa",
                        "sections": ["schedule"], "lines": [["section", "Parenting Schedule", ""], ["item", "", "alt weeks"]]}],
    }
    h = logic.history(state)
    assert [e["kind"] for e in h] == ["agreement", "amendment"]
    assert h[0]["topics"] == ["Holidays", "Expenses"] and h[0]["openAfter"] == 2
    assert h[1]["topics"] == ["Parenting Schedule"] and h[1]["openAfter"] == 1 and h[1]["linkedTo"] == "6-aaa"
    assert logic.history({}) == []


def test_answers_changed_unit():
    a = {"purpose": "x", "commit_a": False, "sig_typed": "A", "signed_at": "t"}
    assert not logic.answers_changed(a, {"purpose": "x", "sig_typed": "B", "signed_at": "u", "new_field": ""})
    assert logic.answers_changed(a, {**a, "purpose": "y"})


def test_signed_statement_locked_on_server():
    mom = t.login("parent3@test.com")
    orig = mom.get(ST).json()["data"]
    data = dict(orig, confirm_sign=True, sig_typed=orig.get("sig_typed") or "Jordan Parent",
                signed_at=orig.get("signed_at") or "2026-10-01T10:00:00+00:00")
    try:
        assert mom.put(ST, json={"data": data}).json()["signed"] is True
        r = mom.put(ST, json={"data": dict(data, purpose="TEST changed while signed")})
        assert r.status_code == 409, r.text
        assert mom.get(ST).json()["data"].get("purpose") == data.get("purpose")
        r = mom.put(ST, json={"data": dict(data, signed_at="", confirm_sign=False)})  # Edit and re-sign
        assert r.status_code == 200 and r.json()["signed"] is False
        assert mom.get(ST).json()["lastSigned"].get("purpose") == data.get("purpose")
        r = mom.put(ST, json={"data": dict(data, signed_at="", confirm_sign=False, purpose="TEST edited after unlock")})
        assert r.status_code == 200 and r.json()["signed"] is False
        g = mom.get(ST).json()
        assert g["lastSigned"].get("purpose") == data.get("purpose") and g["data"]["purpose"] == "TEST edited after unlock"
        resigned = dict(data, purpose="TEST edited after unlock", signed_at="2026-10-29T10:00:00+00:00")
        assert mom.put(ST, json={"data": resigned}).json()["signed"] is True
        assert mom.get(ST).json()["lastSigned"]["purpose"] == "TEST edited after unlock"
        mom.put(ST, json={"data": dict(resigned, signed_at="", confirm_sign=False)})
    finally:
        mom.put(ST, json={"data": dict(orig, signed_at="", confirm_sign=False)})
        assert mom.put(ST, json={"data": orig}).status_code == 200


def test_history_in_views_and_pdf():
    t.reseed()
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    T = t.TestSigningAmendments()
    T.test_01_share_and_settle_all_but_two_topics(mom, dad)
    T.test_02_mark_two_for_mediator_ready(mom, dad)
    T.test_04_sign_with_two_mediator_topics_pdf_count_only(mom, dad)
    h = mom.get(t.A).json()["history"]
    assert len(h) == 1 and h[0]["kind"] == "agreement" and h[0]["openAfter"] == 2
    T.test_05_resolve_one_topic_by_amendment(mom, dad)
    for s in (mom, dad):
        h = s.get(t.A).json()["history"]
        assert [e["kind"] for e in h] == ["agreement", "amendment"]
        assert h[1]["topics"] == ["Parenting Schedule"] and h[1]["openAfter"] == 1
        assert s.get(f"{t.A}/signed").json()["history"] == h
    txt = " ".join(t.pdf_text(dad.get(f"{t.A}/final.pdf").content).split())
    assert "Agreement history" in txt and "Amendment 1, signed by both parents: adds Parenting Schedule" in txt
    assert "Relocation" not in txt  # still-open topic names never appear
    t.reseed()
