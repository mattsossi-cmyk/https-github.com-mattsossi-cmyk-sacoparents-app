# Iter 192: agreement change note (since the version a parent signed) + mediator handout PDF.
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
import agreement_logic as logic  # noqa: E402
import test_signing_amendments_iter186 as t  # noqa: E402

PHONE = "Age for a first smartphone"


def test_diff_lines_unit():
    old = [["section", "Phones", ""], ["item", "First phone age", "13"], ["item", "", "Calls stay open"],
           ["section", "Holidays", ""], ["item", "Plan", "Alternate"], ["note", "", "2 topics are still…"]]
    new = [["section", "Phones", ""], ["item", "First phone age", "15"],
           ["section", "Holidays", ""], ["item", "Plan", "Alternate"], ["sub", "Summer", ""], ["item", "Weeks", "2"],
           ["note", "", "1 topic is still…"]]
    d = logic.diff_lines(old, new)
    assert [g["section"] for g in d] == ["Phones", "Holidays", logic.OPEN_TITLE]
    assert d[0]["items"] == [{"label": "First phone age", "before": "13", "after": "15"},
                             {"label": "Calls stay open", "before": "Included", "after": logic.REMOVED}]
    assert d[1]["items"] == [{"label": "Summer: Weeks", "before": logic.NOT_IN_SIGNED, "after": "2"}]
    assert d[2]["items"][0]["after"] == "1 topic is still…"
    assert logic.diff_lines(old, old) == []


def test_change_note_and_handout_api():
    t.reseed()
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    try:
        T = t.TestSigningAmendments()
        T.test_01_share_and_settle_all_but_two_topics(mom, dad)
        # No mediator topics yet: no handout.
        assert mom.get(f"{t.A}/mediator-handout.pdf").status_code == 409
        T.test_02_mark_two_for_mediator_ready(mom, dad)
        assert mom.get(t.A).json()["changes"] is None  # nobody has signed yet
        v = mom.get(t.A).json()["agreement"]["version"]
        assert t.act(mom, action="sign", name="Morgan Mother", version=v).status_code == 200
        assert mom.get(t.A).json()["changes"] is None  # signed the current version
        r = t.act(dad, action="propose", id="phone_age", value="15")
        assert r.status_code == 200, r.text
        assert r.json()["changes"] is None  # dad never signed
        assert t.act(mom, action="accept", id="phone_age").status_code == 200
        ch = mom.get(t.A).json()["changes"]
        assert ch["version"] == v
        items = [i for g in ch["sections"] for i in g["items"]]
        assert any(i["before"].startswith("13") and i["after"].startswith("15") for i in items), ch
        assert "father" not in str(ch).lower() and "mother" not in str(ch).lower() and "proposed" not in str(ch).lower()
        assert dad.get(t.A).json()["changes"] is None

        res = dad.get(f"{t.A}/mediator-handout.pdf")
        assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
        txt = " ".join(t.pdf_text(res.content).split())
        assert "Topics for our mediator" in txt and "Parenting Schedule" in txt and "Relocation" in txt
        assert "Regular parenting schedule" in txt and "Notes" in txt
        assert "Find a Professional" in txt and "/professionals" in txt and "1-800-799-7233" in txt
        for hidden in ("Week on week off", "2-2-3", "TEST_PRIVATE", "Morgan", "Casey", "60 days", "90"):
            assert hidden not in txt, hidden
        assert "Holidays" not in txt  # agreed topic, not for the mediator

        t.db.agreement_holds.update_one({"case_id": t.CASE}, {"$set": {"case_id": t.CASE, "active": True}}, upsert=True)
        assert mom.get(f"{t.A}/mediator-handout.pdf").status_code == 403
    finally:
        t.reseed()
