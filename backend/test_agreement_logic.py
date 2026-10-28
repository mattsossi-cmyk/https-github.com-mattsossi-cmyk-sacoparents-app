"""Run with:  python -m unittest test_agreement_logic   (or pytest)"""

import unittest

import agreement_logic as L


def signed(**extra):
    base = {"parent_name": "Test Parent", "sig_typed": "Test Parent", "signed_at": "2026-10-27T18:00:00Z",
            "confirm_sign": True, "child1_init": "A.B.", "child1_age": "8"}
    base.update(extra)
    return base


def resolve_all(state):
    """Settle every open item: the waiting parent accepts, discussions take Mother's answer, drafts are left out."""
    for item_id, it in state["items"].items():
        st = L.status_of(it)
        if st == "discussion":
            state = L.apply_action(state, "father", {"action": "use_option", "id": item_id, "fromRole": "mother"})
        elif st == "empty":
            state = L.apply_action(state, "mother", {"action": "propose", "id": item_id, "leaveOut": True})
            state = L.apply_action(state, "father", {"action": "accept", "id": item_id})
        elif st == "proposed":
            waiting = "father" if it["accepted"]["mother"] else "mother"
            state = L.apply_action(state, waiting, {"action": "accept", "id": item_id})
    return state


class StatementPrivacy(unittest.TestCase):
    def test_clean_drops_unknown_and_coerces(self):
        out = L.clean_statement({"purpose": "x" * 5000, "commit_no_badmouth": "yes", "hack": 1, "med_final": "mediator"})
        self.assertNotIn("hack", out)
        self.assertEqual(len(out["purpose"]), L.MAX_TEXT)
        self.assertIs(out["commit_no_badmouth"], False)  # only a real true counts as ticked
        self.assertEqual(out["med_final"], "mediator")

    def test_private_answers_never_shared(self):
        private = ["parent_name", "purpose", "vision", "priority_elaboration", "specific_commitments",
                   "goals_12mo", "home_security", "observed_stressors", "counseling_strategy",
                   "bullying_concerns", "rate_joy", "needs_c1_dev", "needs_c1_action", "ptg_c1_now",
                   "prio_consistency", "sig_typed", "signed_at", "statement_date"]
        stmt = {k: "secret" for k in private}
        self.assertEqual(L.shared_subset(stmt), {})
        for k in private:
            self.assertNotIn(k, L.SHARED_FIELDS)

    def test_shared_fields_are_real_statement_fields(self):
        self.assertTrue(set(L.SHARED_FIELDS) <= L.STATEMENT_FIELDS)

    def test_is_signed(self):
        self.assertTrue(L.is_signed(signed()))
        self.assertFalse(L.is_signed({"sig_typed": "X"}))


class FirstDraft(unittest.TestCase):
    def test_one_parent_shared(self):
        s = L.new_agreement({"mother": L.shared_subset(signed(commit_no_badmouth=True, phone_age="13")), "father": None}, {})
        self.assertEqual(s["sharedBy"], {"mother": True, "father": False})
        it = s["items"]["commit_no_badmouth"]
        self.assertEqual(L.status_of(it), "proposed")
        self.assertEqual(it["accepted"], {"mother": True, "father": False})
        self.assertEqual(s["items"]["phone_age"]["value"], "13")
        self.assertEqual(L.status_of(s["items"]["call_window"]), "out")      # nobody proposed it
        self.assertEqual(L.status_of(s["items"]["shared_purpose"]), "empty")  # written together
        self.assertEqual(s["childSlots"], [1])

    def test_both_shared(self):
        m = L.shared_subset(signed(phone_age="13", curfew_school=" 8:30 PM ", father_cost_share="50", mother_cost_share="50"))
        f = L.shared_subset(signed(phone_age="12", curfew_school="8:30 pm", father_cost_share="40", mother_cost_share="60"))
        s = L.new_agreement({"mother": m, "father": f}, {"mother": "Elena R", "father": "Marcus R"})
        self.assertEqual(L.status_of(s["items"]["child1"]), "agreed")
        self.assertEqual(s["items"]["child1"]["value"], "A.B. (8)")
        self.assertEqual(L.status_of(s["items"]["phone_age"]), "discussion")
        self.assertEqual(L.status_of(s["items"]["curfew_school"]), "agreed")  # same apart from spacing/case
        self.assertEqual(s["items"]["cost_split"]["options"], {"mother": "50/50", "father": "40/60"})


class Actions(unittest.TestCase):
    def setUp(self):
        m = L.shared_subset(signed(commit_no_badmouth=True, phone_age="13", med_final="mediator"))
        f = L.shared_subset(signed(phone_age="12", med_final="coordinator"))
        self.s = L.new_agreement({"mother": m, "father": f}, {})

    def test_cannot_accept_own_proposal(self):
        with self.assertRaises(L.AgreementError):
            L.apply_action(self.s, "mother", {"action": "accept", "id": "commit_no_badmouth"})

    def test_other_parent_accepts(self):
        s = L.apply_action(self.s, "father", {"action": "accept", "id": "commit_no_badmouth"})
        self.assertEqual(L.status_of(s["items"]["commit_no_badmouth"]), "agreed")
        self.assertEqual(s["items"]["commit_no_badmouth"]["log"][-1]["by"], "father")

    def test_choosing_the_other_parents_answer_is_agreed(self):
        s = L.apply_action(self.s, "father", {"action": "use_option", "id": "phone_age", "fromRole": "mother"})
        self.assertEqual(s["items"]["phone_age"]["accepted"], {"father": True, "mother": True})
        self.assertEqual(s["items"]["phone_age"]["value"], "13")
        self.assertEqual(L.status_of(s["items"]["phone_age"]), "agreed")

    def test_choosing_your_own_answer_needs_the_other_parent(self):
        s = L.apply_action(self.s, "father", {"action": "use_option", "id": "phone_age", "fromRole": "father"})
        self.assertEqual(s["items"]["phone_age"]["accepted"], {"father": True, "mother": False})
        s = L.apply_action(s, "mother", {"action": "accept", "id": "phone_age"})
        self.assertEqual((s["items"]["phone_age"]["value"], L.status_of(s["items"]["phone_age"])), ("12", "agreed"))

    def test_every_change_is_a_new_version_but_notes_are_not(self):
        v = self.s["version"]
        s = L.apply_action(self.s, "father", {"action": "accept", "id": "commit_no_badmouth"})
        self.assertEqual(s["version"], v + 1)
        s = L.apply_action(s, "mother", {"action": "note", "id": "phone_age", "text": "hi"})
        s = L.apply_action(s, "mother", {"action": "comment", "section": "schedule", "text": "Can we talk Sunday?"})
        self.assertEqual(s["version"], v + 1)
        self.assertEqual(s["sectionNotes"]["schedule"][0]["text"], "Can we talk Sunday?")
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "mother", {"action": "comment", "section": "nope", "text": "x"})

    def test_leave_out(self):
        s = L.apply_action(self.s, "father", {"action": "propose", "id": "commit_no_badmouth", "leaveOut": True})
        self.assertEqual(L.status_of(s["items"]["commit_no_badmouth"]), "proposed")
        s = L.apply_action(s, "mother", {"action": "accept", "id": "commit_no_badmouth"})
        self.assertEqual(L.status_of(s["items"]["commit_no_badmouth"]), "out")

    def test_value_checks(self):
        bad = [
            {"action": "propose", "id": "cost_split", "value": "70/20"},
            {"action": "propose", "id": "med_final", "value": "flip a coin"},
            {"action": "propose", "id": "max_activities", "value": "lots"},
            {"action": "propose", "id": "phone_age", "value": "   "},
            {"action": "propose", "id": "commit_no_badmouth", "value": False},
            {"action": "propose", "id": "not_an_item", "value": "x"},
            {"action": "delete_everything"},
        ]
        for p in bad:
            with self.assertRaises(L.AgreementError, msg=p):
                L.apply_action(self.s, "mother", p)
        s = L.apply_action(self.s, "mother", {"action": "propose", "id": "cost_split", "value": " 60 / 40 "})
        self.assertEqual(s["items"]["cost_split"]["value"], "60/40")

    def test_unknown_role(self):
        with self.assertRaises(L.AgreementError):
            L.apply_action(self.s, "grandma", {"action": "note", "id": "phone_age", "text": "hi"})

    def test_notes(self):
        s = L.apply_action(self.s, "father", {"action": "note", "id": "phone_age", "text": "  Can we talk?  "})
        self.assertEqual(s["items"]["phone_age"]["notes"][0]["text"], "Can we talk?")


class Signing(unittest.TestCase):
    def setUp(self):
        m = L.shared_subset(signed(commit_no_badmouth=True, phone_age="13"))
        f = L.shared_subset(signed(commit_no_badmouth=True, phone_age="12"))
        self.s = L.new_agreement({"mother": m, "father": f}, {})

    def test_cannot_sign_until_settled(self):
        with self.assertRaises(L.AgreementError):
            L.apply_action(self.s, "mother", {"action": "sign", "name": "Elena", "version": self.s["version"]})

    def test_full_flow_and_versions(self):
        s = resolve_all(self.s)
        self.assertTrue(L.ready_to_sign(s))
        s = L.apply_action(s, "mother", {"action": "sign", "name": "Elena", "version": s["version"]})
        self.assertEqual(s["status"], "draft")
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "mother", {"action": "sign", "name": "Elena", "version": s["version"]})
        s = L.apply_action(s, "father", {"action": "sign", "name": "Marcus", "version": s["version"]})
        self.assertEqual(s["status"], "in_effect")
        self.assertIsNotNone(s["effectiveAt"])
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "father", {"action": "propose", "id": "phone_age", "value": "14"})
        self.assertFalse(L.can_withdraw(s))
        approved = s["version"]
        self.assertEqual(s["finalHash"], s["signatures"]["mother"]["hash"])
        self.assertEqual(s["signatures"]["father"]["version"], approved)
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "father", {"action": "start_change"})
        self.assertEqual(s["original"]["version"], approved)
        self.assertEqual(s["original"]["hash"], s["finalHash"])
        self.assertEqual(s["original"]["signatures"]["father"]["name"], "Marcus")

    def test_approval_must_match_the_version_read(self):
        s = resolve_all(self.s)
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "mother", {"action": "sign", "name": "Elena"})
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "mother", {"action": "sign", "name": "Elena", "version": s["version"] - 1})
        s = L.apply_action(s, "mother", {"action": "sign", "name": "Elena", "version": s["version"]})
        self.assertEqual(s["signatures"]["mother"]["hash"], L.version_hash(s))

    def test_hash_covers_wording_not_notes(self):
        s = resolve_all(self.s)
        h = L.version_hash(s)
        self.assertEqual(L.version_hash(L.apply_action(s, "mother", {"action": "note", "id": "phone_age", "text": "x"})), h)
        s2 = L.apply_action(s, "mother", {"action": "propose", "id": "phone_age", "value": "15"})
        s2 = L.apply_action(s2, "father", {"action": "accept", "id": "phone_age"})
        self.assertNotEqual(L.version_hash(s2), h)
        self.assertIn("15", L.version_text(s2))

    def test_change_after_one_signature_clears_it(self):
        s = resolve_all(self.s)
        s = L.apply_action(s, "mother", {"action": "sign", "name": "Elena", "version": s["version"]})
        s = L.apply_action(s, "father", {"action": "propose", "id": "phone_age", "value": "14"})
        self.assertIsNone(s["signatures"]["mother"])

    def test_withdraw_only_before_first_version(self):
        self.assertTrue(L.can_withdraw(self.s))


class Sections(unittest.TestCase):
    def test_sections_cover_every_item_once(self):
        from agreement_sections import item_defs, SECTION_IDS
        ids = [d["id"] for d in item_defs([1, 2])]
        self.assertEqual(len(ids), len(set(ids)))
        for needed in ("schedule", "holidays", "decisions", "education", "healthcare", "communication",
                       "expenses", "relocation", "disputes"):
            self.assertIn(needed, SECTION_IDS)

    def test_new_proposals_are_shared_and_compared(self):
        m = L.shared_subset(signed(sched_regular="Alternate weeks", relocation_notice_days="60", purpose="private"))
        f = L.shared_subset(signed(sched_regular="alternate  weeks", relocation_notice_days="90"))
        self.assertNotIn("purpose", m)
        s = L.new_agreement({"mother": m, "father": f}, {})
        self.assertEqual(L.status_of(s["items"]["sched_regular"]), "agreed")
        self.assertEqual(L.status_of(s["items"]["relocation_notice_days"]), "discussion")


class SharingLater(unittest.TestCase):
    def test_second_parent_shares_after_responses(self):
        m = L.shared_subset(signed(commit_no_badmouth=True, phone_age="13"))
        s = L.new_agreement({"mother": m, "father": None}, {"mother": "Elena R"})
        s = L.apply_action(s, "father", {"action": "accept", "id": "commit_no_badmouth"})
        f = L.shared_subset(signed(phone_age="13", child2_init="C.D.", call_window="7 PM"))
        s2 = L.apply_share(s, {"mother": m, "father": f}, {"father": "Marcus R"})
        self.assertEqual(L.status_of(s2["items"]["commit_no_badmouth"]), "agreed")   # kept
        self.assertEqual(L.status_of(s2["items"]["phone_age"]), "agreed")            # rebuilt: same answer
        self.assertEqual(L.status_of(s2["items"]["call_window"]), "proposed")        # new proposal
        self.assertIn(2, s2["childSlots"])
        self.assertIn("ptg_c2_goal", s2["items"])
        self.assertEqual(s2["sharedBy"], {"mother": True, "father": True})
        self.assertEqual(s2["names"], {"mother": "Elena R", "father": "Marcus R"})

    def test_share_refused_when_in_effect(self):
        m = L.shared_subset(signed())
        s = resolve_all(L.new_agreement({"mother": m, "father": m}, {}))
        s = L.apply_action(s, "mother", {"action": "sign", "name": "E", "version": s["version"]})
        s = L.apply_action(s, "father", {"action": "sign", "name": "M", "version": s["version"]})
        with self.assertRaises(L.AgreementError):
            L.apply_share(s, {"mother": m, "father": m}, {})


def resolve_except(state, skip):
    """resolve_all, but leave the items of these topics (sections) open."""
    for item_id in list(state["items"]):
        if L.section_of(state, item_id) in skip:
            continue
        it = state["items"][item_id]
        st = L.status_of(it)
        if st == "discussion":
            state = L.apply_action(state, "father", {"action": "use_option", "id": item_id, "fromRole": "mother"})
        elif st == "empty":
            state = L.apply_action(state, "mother", {"action": "propose", "id": item_id, "leaveOut": True})
            state = L.apply_action(state, "father", {"action": "accept", "id": item_id})
        elif st == "proposed":
            waiting = "father" if it["accepted"]["mother"] else "mother"
            state = L.apply_action(state, waiting, {"action": "accept", "id": item_id})
    return state


def sign_both(state, action="sign"):
    for role, name in (("mother", "Elena"), ("father", "Marcus")):
        state = L.apply_action(state, role, {"action": action, "name": name, "version": state["version"]})
    return state


class MediatorAndAmendments(unittest.TestCase):
    def setUp(self):
        m = L.shared_subset(signed(commit_no_badmouth=True, phone_age="13", sched_regular="Week on, week off",
                                   relocation_notice_days="60"))
        f = L.shared_subset(signed(commit_no_badmouth=True, phone_age="13", sched_regular="2-2-3 rotation",
                                   relocation_notice_days="90"))
        s = resolve_except(L.new_agreement({"mother": m, "father": f}, {}), {"schedule", "relocation"})
        self.assertFalse(L.ready_to_sign(s))
        s = L.apply_action(s, "mother", {"action": "mediator", "section": "schedule", "on": True})
        s = L.apply_action(s, "father", {"action": "mediator", "section": "relocation", "on": True})
        self.s = s

    def test_ready_with_two_mediator_topics_count_only(self):
        s = self.s
        self.assertTrue(L.ready_to_sign(s))
        text = L.version_text(s)
        self.assertIn("2 topics are still being worked out and may be added later by amendment.", text)
        for name in ("PARENTING SCHEDULE", "RELOCATION", "Week on", "2-2-3", "60", "90"):
            self.assertNotIn(name, text)
        with self.assertRaises(L.AgreementError):   # only the parent who marked it can unmark
            L.apply_action(s, "father", {"action": "mediator", "section": "schedule", "on": False})
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "mother", {"action": "mediator", "section": "children", "on": True})

    def test_change_after_one_signature_clears_both_and_tells_both(self):
        s = L.apply_action(self.s, "mother", {"action": "sign", "name": "Elena", "version": self.s["version"]})
        self.assertEqual(L.signing_events(self.s, s, "sign"), [("other", L.CO_SIGNED)])
        s2 = L.apply_action(s, "father", {"action": "propose", "id": "phone_age", "value": "14"})
        self.assertEqual(s2["signatures"], {"mother": None, "father": None})
        self.assertEqual(L.signing_events(s, s2, "propose"), [("both", L.CHANGED)])
        s3 = L.apply_action(s2, "mother", {"action": "accept", "id": "phone_age"})
        self.assertEqual(L.signing_events(s2, s3, "accept"), [("both", L.READY)])

    def test_sign_then_amend_one_topic(self):
        s = sign_both(self.s)
        self.assertEqual(s["status"], "in_effect")
        o = s["original"]
        self.assertEqual(o["openCount"], 2)
        self.assertNotIn("schedule", o["sections"])
        original_lines = [list(x) for x in o["lines"]]
        self.assertEqual(L.open_topics(s), 2)
        with self.assertRaises(L.AgreementError):   # signed parts stay locked
            L.apply_action(s, "mother", {"action": "propose", "id": "phone_age", "value": "16"})
        before = s
        s = L.apply_action(s, "mother", {"action": "outcome", "section": "schedule", "text": "Alternate weeks, Friday exchange."})
        self.assertEqual(L.signing_events(before, s, "outcome"), [("both", L.AMEND_READY)])
        self.assertEqual(L.amendment_sections(s), ["schedule"])
        lines = L.amendment_lines(s)
        self.assertEqual([r[1] for r in lines if r[0] == "section"], ["Parenting Schedule"])
        self.assertIn(["note", "", L.open_note(1)], lines)
        s = sign_both(s, "sign_amendment")
        self.assertEqual(len(s["amendments"]), 1)
        a = s["amendments"][0]
        self.assertEqual((a["number"], a["linkedTo"], a["sections"]), (1, o["versionId"], ["schedule"]))
        self.assertEqual(s["original"]["lines"], original_lines)
        self.assertEqual(L.open_topics(s), 1)
        with self.assertRaises(L.AgreementError):
            L.apply_action(s, "father", {"action": "outcome", "section": "schedule", "text": "Changed"})

    def test_amendment_signature_cleared_on_change(self):
        s = sign_both(self.s)
        s = L.apply_action(s, "father", {"action": "use_option", "id": "relocation_notice_days", "fromRole": "mother"})
        self.assertEqual(L.amendment_sections(s), ["relocation"])
        s = L.apply_action(s, "mother", {"action": "sign_amendment", "name": "Elena", "version": s["version"]})
        s2 = L.apply_action(s, "father", {"action": "propose", "id": "relocation_notice_days", "value": "120"})
        self.assertEqual(s2["amendSignatures"], {"mother": None, "father": None})
        self.assertEqual(L.signing_events(s, s2, "propose"), [("both", L.CHANGED)])


class ReadinessStep(unittest.TestCase):
    def test_steps(self):
        share = L.shared_subset(signed(commit_no_badmouth=True))
        self.assertEqual(L.readiness_step(False, False, None), "finish_statement")
        self.assertEqual(L.readiness_step(True, False, None), "create")
        agr = L.new_agreement({"mother": None, "father": share}, {})
        self.assertEqual(L.readiness_step(True, False, agr), "add_mine")
        self.assertGreater(L.needs_response(agr, "mother"), 0)
        self.assertEqual(L.readiness_step(True, True, agr), "open_agreement")
        self.assertEqual(L.readiness_step(False, False, agr), "open_agreement")




if __name__ == "__main__":
    unittest.main()
