# Iter 192 (testing agent): extra coverage for change note (mediator count, amendments) + handout parity / hold / signed state.
import sys

sys.path.insert(0, "/app/backend/tests")
import test_signing_amendments_iter186 as t  # noqa: E402

A = t.A


def _items(ch):
    return [(g["section"], i) for g in ch["sections"] for i in g["items"]]


def _setup_ready():
    t.reseed()
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    T = t.TestSigningAmendments()
    T.test_01_share_and_settle_all_but_two_topics(mom, dad)
    T.test_02_mark_two_for_mediator_ready(mom, dad)
    return mom, dad, T


# Change note: mediator mark removed + topic agreed after mother signed -> count before/now
def test_change_note_mediator_count():
    mom, dad, _ = _setup_ready()
    try:
        v = mom.get(A).json()["agreement"]["version"]
        assert t.act(mom, action="sign", name="Morgan Mother", version=v).status_code == 200
        r = t.act(dad, action="mediator", section="relocation", on=False)
        assert r.status_code == 200, r.text
        view = dad.get(A).json()
        rel = [d["id"] for s in view["sections"] if s["id"] == "relocation" for d in s["items"] if "id" in d]
        for iid in rel:
            it = view["agreement"]["items"][iid]
            if it.get("options"):
                rr = t.act(dad, action="use_option", id=iid, fromRole="mother")
            else:
                rr = t.act(dad, action="propose", id=iid, leaveOut=True)
                assert rr.status_code == 200, rr.text
                rr = t.act(mom, action="accept", id=iid)
            assert rr.status_code == 200, (iid, rr.text)
        mv = mom.get(A).json()
        assert mv["signing"]["ready"] is True, mv["signing"]
        ch = mv["changes"]
        assert ch and ch["version"] == v, ch
        secs = [g["section"] for g in ch["sections"]]
        print("sections:", secs)
        cnt = [i for s, i in _items(ch) if s == "Topics still being worked out"]
        assert cnt, ch
        assert cnt[0]["before"].startswith("2 topics") and cnt[0]["after"].startswith("1 topic"), cnt
        assert "Relocation" in " ".join(secs)
        low = str(ch).lower()
        for w in ("mother", "father", "morgan", "casey", "proposed"):
            assert w not in low, w
        assert dad.get(A).json()["changes"] is None
        # sign again -> note disappears
        assert t.act(mom, action="sign", name="Morgan Mother", version=mv["agreement"]["version"]).status_code == 200
        assert mom.get(A).json()["changes"] is None
    finally:
        t.reseed()


# Change note for amendments: outcome re-saved after mother signed amendment
def test_change_note_amendment_outcome():
    mom, dad, T = _setup_ready()
    try:
        T.test_04_sign_with_two_mediator_topics_pdf_count_only(mom, dad)
        r = t.act(mom, action="outcome", section="schedule", text="TEST outcome A")
        assert r.status_code == 200, r.text
        g = r.json()["signing"]
        assert t.act(mom, action="sign_amendment", name="Morgan Mother", version=g["version"]).status_code == 200
        assert mom.get(A).json()["changes"] is None
        r = t.act(dad, action="outcome", section="schedule", text="TEST outcome B")
        print("re-save outcome:", r.status_code, r.text[:200])
        assert r.status_code == 200, r.text
        mv = mom.get(A).json()
        assert not (mv["signing"].get("signatures") or {}).get("mother"), mv["signing"]
        ch = mv["changes"]
        assert ch, mv["signing"]
        items = [i for _, i in _items(ch)]
        assert any("TEST outcome A" in i["before"] and "TEST outcome B" in i["after"] for i in items), ch
        assert dad.get(A).json()["changes"] is None
        # handout in signed state: still lists Relocation (still mediator) ; Parenting Schedule has outcome
        res = mom.get(f"{A}/mediator-handout.pdf")
        print("handout signed state:", res.status_code)
        if res.status_code == 200:
            txt = " ".join(t.pdf_text(res.content).split())
            print(txt[:800])
            assert "signed agreement version ID" in txt
            assert "TEST outcome" not in txt
    finally:
        t.reseed()


# Handout: both parents same, 1 page, hold 403 neutral message, 409 none
def test_handout_parity_pages_hold():
    from pypdf import PdfReader
    import io
    mom, dad, _ = _setup_ready()
    try:
        a, b = mom.get(f"{A}/mediator-handout.pdf"), dad.get(f"{A}/mediator-handout.pdf")
        assert a.status_code == b.status_code == 200
        assert 'filename="topics-for-our-mediator.pdf"' in a.headers["content-disposition"]
        assert len(PdfReader(io.BytesIO(a.content)).pages) == 1
        ta, tb = (" ".join(t.pdf_text(x.content).split()) for x in (a, b))
        assert ta == tb
        print(ta)
        for need in ("911", "1-800-799-7233", "START to 88788", "988", "Notes", "Relocation", "Parenting Schedule"):
            assert need in ta, need
        for hidden in ("Week on week off", "2-2-3", "60", "90", "Morgan", "Casey", "TEST_PRIVATE", "Holidays", "Mother", "Father"):
            assert hidden not in ta, hidden
        t.db.agreement_holds.update_one({"case_id": t.CASE}, {"$set": {"case_id": t.CASE, "active": True}}, upsert=True)
        r = dad.get(f"{A}/mediator-handout.pdf")
        print("hold:", r.status_code, r.text)
        assert r.status_code == 403
        assert "mother" not in r.text.lower() and "father" not in r.text.lower()
    finally:
        t.db.agreement_holds.delete_many({"case_id": t.CASE})
        t.reseed()
