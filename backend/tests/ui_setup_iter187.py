# Helper (iter 187/188): reseed SA-AGR-TEST01 for UI testing.
# ready = 2 mediator topics, ready to sign; open = schedule + relocation still open;
# signed = both signed with 2 topics still being worked out; reset = fresh seed only.
import sys
sys.path.insert(0, "/app/backend/tests")
import test_signing_amendments_iter186 as t

mode = sys.argv[1] if len(sys.argv) > 1 else "ready"
t.reseed()
if mode in ("ready", "open", "signed"):
    mom, dad = t.login("parent3@test.com"), t.login("parent4@test.com")
    T = t.TestSigningAmendments()
    T.test_01_share_and_settle_all_but_two_topics(mom, dad)
    if mode in ("ready", "signed"):
        T.test_02_mark_two_for_mediator_ready(mom, dad)
    if mode == "signed":
        T.test_04_sign_with_two_mediator_topics_pdf_count_only(mom, dad)
    t.read_all(mom, dad)
    print("signing:", mom.get(t.A).json()["signing"])
print("done", mode)
