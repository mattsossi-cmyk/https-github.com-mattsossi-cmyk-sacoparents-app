"""Fictional, fully filled-in Legal Lens Report — public sample (no real data)."""
from joint_engine import SAMPLE_SCENARIOS
from lens_v2 import FORMAT, auto_part2, live_content, new_report, safety_items, version_text, LensV2Store, TEXT, CATEGORIES, CATEGORY_HELP, ROLE_NAMES, INFO_FIELDS, INFO_LABELS, PART3_METHODS, PART3_SECTIONS
from sample_fixtures import SAMPLE_COURT, SAMPLE_PRO

_SC = SAMPLE_SCENARIOS["communication"]
_DOC = {"id": "sample-case", "case_code": "SA-26-COM-SAMPLE", "professional_id": "sample-pro", "subject": "communication", "subjects": ["communication"], "subject_label": "Communication",
        "child_name": "E.T. (age 8)", "created_at": "2026-05-04T14:00:00+00:00", "report_generated_at": "2026-05-23T09:00:00+00:00", "court": SAMPLE_COURT, "court_referral_id": "sample-ref",
        "participants": {"a": {"name": "Robin T."}, "b": {"name": "Jamie T."}},
        "responses": {"a": {"answers": _SC["answers_a"], "completed_at": "2026-05-20T15:10:00+00:00"}, "b": {"answers": _SC["answers_b"], "completed_at": "2026-05-22T19:40:00+00:00"}}}
_PART3 = {"assessments_reviewed": "Both parents' Communication assessments (May 20 and May 22, 2026) and the Joint Alignment Report (May 23, 2026).",
          "interviews": "One 50-minute interview with each parent, separately, on May 27 and May 28, 2026.",
          "records_reviewed": "The temporary orders of April 2, 2026; the parents' message history for April–May 2026 as each parent provided it.",
          "not_reviewed": "School records (not provided by the deadline).",
          "observations": "Both parents describe the same goal — calm, timely communication about E.T. — and both already use the school's messaging for homework updates. The friction described by each parent sits in response times and message length, not in what information should be shared.",
          "conclusions": "Within the scope of this appointment, the parents' difference is one of method rather than goal. Each parent's stated concern about the other's messaging is mirrored by the other parent's own stated concern, which suggests a structured channel would address both. No parent raised a safety concern in the assessments.",
          "unresolved": "Which single channel will carry routine messages, and what response window applies to routine versus urgent matters.",
          "options": "A written communication protocol naming one app for routine matters, a 24-hour routine response window and a defined emergency path; a weekly written summary from the parent who has E.T. that week; a review of the protocol at the next hearing. These are options for the parties and the court, not directions.",
          "safety": "No safety or protective concern was raised in the assessments or the interviews."}


def _rep() -> dict:
    rep = new_report(_DOC, {"name": SAMPLE_PRO["name"], "profile": {"pro_role": "Parenting facilitator", "license_number": "TX-PF-0414"}})
    rep.update({"id": "sample-legal-report", "status": "final", "finalized_at": "2026-05-29T16:10:00+00:00", "created_at": "2026-05-24T14:00:00+00:00", "updated_at": "2026-05-29T16:10:00+00:00",
                "attestation": {"name": SAMPLE_PRO["name"], "at": "2026-05-29T16:10:00+00:00"}, "part3": _PART3})
    rep["info"].update({"case_name": "In the interest of E.T., a child", "county": "Bexar", "children": "E.T., age 8", "credentials": "LPC, Parenting Facilitator", "license_number": "TX-PF-0414", "role": "parenting_facilitator",
                        "appointment": f"Appointed by the {SAMPLE_COURT['court_name']} on April 2, 2026 as parenting facilitator.",
                        "scope": "Assist the parents in communicating about E.T. and report to the court on the parents' communication, within Texas Family Code chapter 153, subchapter K.",
                        "period_from": "2026-05-20", "period_to": "2026-05-28"})
    for k, row in rep["part2"].items():
        row["draft"] = False
    rep["part1_summary"] = {"a": {"needs_most": "Robin reports that calm, timely communication is E.T.'s main need."}, "b": {"needs_most": "Jamie reports that predictable routines and respectful communication come first."}}
    rep["snapshot"] = live_content(_DOC, rep)
    return rep


def sample_view() -> dict:
    rep = _rep()
    content = rep["snapshot"]
    return {"format": FORMAT, "viewer": "sample", "sample": True, "status": "final", "version": 1, "report": {**{k: v for k, v in rep.items() if k != "snapshot"}, **content, "safety": safety_items(_DOC, {})},
            "topics": content["topics"], "categoryLabels": CATEGORIES, "categoryHelp": CATEGORY_HELP, "professionalRoles": list(ROLE_NAMES), "roleNames": ROLE_NAMES, "infoFields": [[k, INFO_LABELS[k]] for k in INFO_FIELDS],
            "part3Methods": PART3_METHODS, "part3Sections": PART3_SECTIONS, "wordingFlags": {}, "finalizeProblems": [], "versionText": version_text(rep), "versions": [], "text": TEXT, "readiness": [],
            "case": {"id": _DOC["id"], "case_code": _DOC["case_code"], "child_name": _DOC["child_name"], "subject_label": _DOC["subject_label"], "court_referred": True}}


__all__ = ["sample_view", "auto_part2", "LensV2Store"]
