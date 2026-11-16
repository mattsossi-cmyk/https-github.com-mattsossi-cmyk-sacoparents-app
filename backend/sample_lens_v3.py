"""Fictional sample for the public sample page and the sample PDF (port of sampleCase.js / sampleSelections.js)."""
SAMPLE_CASE = {
    "sample": True,
    "name": "In the interest of E.T., a child",
    "court": "000th Judicial District Court, Bexar County, Texas (fictional) · 2026-CI-00000",
    "parents": {"A": {"name": "Robin T.", "first": "Robin"}, "B": {"name": "Jamie T.", "first": "Jamie"}},
    "childLine": "E.T., age 8", "childStage": "school age",
    "professional": "Jordan Reyes, LPC, Parenting Facilitator · License TX-PF-0414 · appointed April 2, 2026",
    "scope": "Assist the parents in communicating about E.T. and report to the Court (Tex. Fam. Code ch. 153, subch. K)",
    "period": "May 20–28, 2026",
    "version": "Final, version 1", "date": "May 29, 2026", "dateIso": "2026-05-29",
    "signer": "Jordan Reyes", "signerLine": "Jordan Reyes, LPC, Parenting Facilitator · License TX-PF-0414",
    "sources": [
        {"key": "coparenting", "name": "Co-Parenting Assessment", "a": "May 20, 2026", "b": "May 22, 2026", "reviewed": "May 23, 2026", "group": "CO-PARENTING ASSESSMENT (needs, concerns and communication)"},
        {"key": "medical", "name": "Medical Needs Perspective", "a": "May 20, 2026", "b": "May 22, 2026", "reviewed": "May 23, 2026", "health": True, "group": "MEDICAL NEEDS (parents' perspectives, not medical evidence)"},
        {"key": "mental", "name": "Mental Health Perspective", "a": "May 21, 2026", "b": None, "reviewed": "May 23, 2026 (Parent A only)", "health": True, "group": "MENTAL HEALTH (parents' perspectives, not a clinical finding)"},
        {"key": "educational", "name": "Educational Perspective", "a": "May 21, 2026", "b": "May 22, 2026", "reviewed": "May 23, 2026", "group": "EDUCATIONAL"},
        {"key": "foundation", "name": "Foundation Statement", "a": "Approved May 24, 2026", "b": "Approved May 25, 2026", "reviewed": "May 26, 2026"},
        {"key": "agreement", "name": "Co-Parenting Agreement", "joint": "Proposed May 26 · A approved May 27 · B reviewing", "reviewed": "Status as of May 29, 2026"},
    ],
    "records": [
        {"item": "Interview: Parent A", "detail": "50 minutes, individual", "reviewed": "May 27, 2026"},
        {"item": "Interview: Parent B", "detail": "50 minutes, individual", "reviewed": "May 28, 2026"},
        {"item": "Temporary orders", "detail": "Signed April 2, 2026", "reviewed": "May 26, 2026"},
        {"item": "Message history", "detail": "April–May 2026, as each parent provided it", "reviewed": "May 26, 2026"},
    ],
    "notAvailable": "School records (not provided by the deadline); Parent B's Mental Health Perspective",
    "comparison": {
        "coparenting": [["E.T.'s primary need", "pa", "A: calm communication and timely updates. B: predictable routines and respectful communication."],
                        ["What is working", "al", "Both: school and homework updates reach both homes."],
                        ["Concerns", "df", "A: reply delays and terse texts. B: long threads and delayed replies."],
                        ["Desired improvements", "al", "Both: structured weekly updates; A adds a shared app, B a shared calendar."]],
        "medical": [["Health needs · providers", "al", "Both: seasonal allergies managed with medication; keep the current pediatric practice."],
                    ["Sharing health information", "pa", "Both want notice of every appointment. A: notes the same day. B: weekly unless urgent."],
                    ["Who schedules appointments", "df", "A: the parent who has E.T. that week. B: one parent handles all scheduling."]],
        "mental": [["Well-being, stress, coping", "one", "A: worries at the start of each week; trouble sleeping on transition nights; a visual weekly calendar helps. B: not completed."]],
        "educational": [["Progress · homework", "al", "Both: on grade level, enjoys reading; homework before screen time in both homes."],
                        ["Extra support", "pa", "Both see math as the need. A: paid tutor. B: school's free program first."],
                        ["School conferences", "df", "A: attend together. B: separate conferences."]],
    },
    "agreementRows": [["Routine communication channel", "Approved", "Approved", "Both approved"], ["Weekly summary from the parent with E.T.", "Approved", "Approved", "Both approved"],
                      ["Response window for routine messages", "Approved", "Revision requested", "Open"], ["Medical appointment scheduling", "Approved", "Reviewing", "Open"],
                      ["School conference attendance", "Approved", "Reviewing", "Open"]],
    "agree": [{"text": "E.T. needs calm communication and a predictable week in both homes", "src": "coparenting"},
              {"text": "Keep sharing school and homework updates (already working)", "src": "coparenting"},
              {"text": "A weekly written summary between homes", "src": "coparenting"},
              {"text": "Stay with E.T.'s current pediatric practice", "src": "medical"},
              {"text": "Math is E.T.'s area of need; homework before screen time", "src": "educational"},
              {"text": "Already approved in the Co-Parenting Agreement: the routine channel and the weekly summary", "src": "agreement"}],
    "conflicts": [{"issue": "Reply time for routine messages.", "text": "Robin wants faster replies; Jamie wants shorter, structured messages.", "status": "Open", "src": "coparenting"},
                  {"issue": "Medical scheduling.", "text": "Robin: the parent with E.T. that week. Jamie: one parent handles all scheduling.", "status": "Open", "src": "medical"},
                  {"issue": "School conferences.", "text": "Robin: attend together. Jamie: separately.", "status": "Open", "src": "educational"},
                  {"issue": "Math help.", "text": "Robin: paid tutor. Jamie: school's free program first.", "status": "Not yet raised as an open issue", "src": "educational"}],
    "openIssues": [{"issue": "Single channel for routine messages", "step": "1 · Written proposal", "next": "Each parent proposes one app in writing by June 5"},
                   {"issue": "Routine versus urgent response window (Co-Parenting Agreement provision)", "step": "1 · Written proposal", "next": "Professional circulates a draft protocol by June 10"},
                   {"issue": "Who schedules medical appointments (Co-Parenting Agreement provision)", "step": "2 · Structured exchange", "next": "Each parent sends one written response by June 12"},
                   {"issue": "Joint or separate school conferences (Co-Parenting Agreement provision)", "step": "2 · Structured exchange", "next": "Each parent sends one written response by June 12"}],
}

SAMPLE_SELECTIONS = {
    "sources": {"coparenting": True, "medical": True, "mental": True, "educational": True, "foundation": True, "agreement": True},
    "safety": {"alleged": False, "noEvidence": True, "notDetermined": False, "po": "none", "poCause": "", "poCourt": "", "poExpires": "", "stip": False,
               "stipSource": "Agreed stipulation filed April 2, 2026", "screening": "no_factors", "screenDates": "May 27 and May 28, 2026"},
    "agree": [True] * 6, "conflicts": [True] * 4,
    "nature": "These conflicts are about method, not goals.",
    "safetyStatement": "No safety concern was raised.",
    "options": {"pf": {"view": "proposed", "note": "Extend through the next hearing, so the communication protocol can be put in place."},
                "cls": {"view": "proposed", "note": "Both parents complete a class within 60 days."},
                "proto": {"view": "proposed", "note": "One app for routine messages, a 24-hour reply window, an urgent-matters path, and a weekly summary from the parent with E.T."},
                "med": {"view": "if_needed", "note": "If the open issues are not resolved by June 30, 2026."},
                "ct": {"view": "if_needed", "note": "Start with a school counselor check-in; consider a therapist if transition-night stress continues past 60 days."},
                "isc": {"view": "not_proposed", "note": "The open issues are practical, not legal."},
                "ft": {"view": "not_proposed", "note": "No relationship concern between E.T. and either parent was reported."}},
    "biff": True, "clear": True, "builder": True,
    "methodsNote": "The parents' main friction is message style: terse texts (Robin's concern) and long threads (Jamie's concern).",
    "resources": {"hcc": True, "brad": False, "kelly": False},
    "platform": {"cert": True, "app": True},
    "issues": [True] * 4,
    "findings": {"obs": "Both parents already share school updates, use the same pediatric practice and see math as E.T.'s area of need. The friction each describes is in response times, message length and scheduling, not in what information should be shared.",
                 "con": "The parents' differences are about method rather than goal, and above all about how messages are written. Both parents' approved Foundation Statements describe the same goal: a settled, predictable week for E.T. Two of five Co-Parenting Agreement provisions are already approved by both parents.",
                 "safety": "None raised in the assessments or interviews.",
                 "limits": "Parent B's Mental Health Perspective and school records were not available. Health information here is the parents' perspective only."},
    "child": "Both parents describe a predictable weekly routine and consistent information between homes as E.T.'s main needs. A visual weekly calendar in both homes and the school's after-school math program are most relevant to him. His own views were not gathered; that was outside the scope of this appointment.",
    "briefs": {"A": "Wants calm, timely communication and same-day updates about E.T.'s schedule and health. Finds reply delays and short texts confusing. Open to a co-parenting app, weekly summaries and brief calls. In Robin's words: “My goal is for [E.T.] to feel settled in both homes and to never have to carry messages between us.”",
               "B": "Wants predictable routines and shorter, structured communication. Finds long message threads hard to plan around. Open to a shared calendar, weekly summary emails and brief, child-focused texts. In Jamie's words: “I want [E.T.] to have the same routines in both homes, so his week feels predictable no matter where he sleeps.”",
               "child": "On grade level and enjoys reading; math is the area needing help. Seasonal allergies managed with medication. Robin reports E.T. worries at the start of each week and sleeps poorly on transition nights (Jamie did not complete this source)."},
}


def sample_payload() -> dict:
    from lens_v3_html import REPORT_CSS, build_report, page_metas
    from lens_v3_pdf import render_pdf
    pages = build_report(SAMPLE_CASE, SAMPLE_SELECTIONS)
    metas = page_metas(SAMPLE_CASE)
    _pdf, fits = render_pdf(pages["report"] + pages["exhibit"], metas)
    return {"sample": True, "pages": pages, "metas": metas, "fits": fits, "css": REPORT_CSS, "caseData": SAMPLE_CASE, "selections": SAMPLE_SELECTIONS}


def sample_pdf() -> bytes:
    from lens_v3_html import build_report, page_metas
    from lens_v3_pdf import render_pdf
    pages = build_report(SAMPLE_CASE, SAMPLE_SELECTIONS)
    return render_pdf(pages["report"] + pages["exhibit"], page_metas(SAMPLE_CASE))[0]
