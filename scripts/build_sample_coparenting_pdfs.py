"""Sample PDFs from one made-up family (initials only): a filled Father's and Mother's Foundation Statement and the
final Co-Parenting Agreement they reach. Uses the app's own PDF code and agreement rules, so the samples match what
parents download. Every page carries a light "SAMPLE" watermark.

Run: python scripts/build_sample_coparenting_pdfs.py
"""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from pypdf import PdfReader, PdfWriter  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402

import agreement_logic as logic  # noqa: E402
import foundation_pdf  # noqa: E402

OUT = ROOT / "frontend" / "public" / "downloads"
SIGNED_AT = {"father": "2026-10-20T18:30:00+00:00", "mother": "2026-10-21T19:05:00+00:00"}

COMMON = {
    "statement_date": "2026-10-20", "child1_init": "E.M.", "child1_age": "9", "child2_init": "N.M.", "child2_age": "13",
    "commit_no_badmouth": True, "commit_no_messenger": True, "commit_transitions": True, "commit_call_access": True,
    "rate_joy": "4", "rate_academic": "3", "rate_trans": "3", "rate_sleep": "4",
    "school_counselor_allowed": True, "counselor_neutral": True, "school_records_equal": True, "protocol_support": True,
    "covenant_commit": True, "father_cost_share": "50", "mother_cost_share": "50", "max_activities": "2",
    "attend_greet_freely": True, "attend_no_friction": True,
    "social_age": "15", "curfew_school": "8:30 PM", "curfew_weekend": "2 hours a day",
    "controls_app": "Family Link on both phones, same settings in both homes", "device_free_times": "Meals and the hour before bed",
    "purchase_rules": "Both parents approve; $20 a month limit per child",
    "phone_travels": True, "charge_central": True, "passwords_shared": True,
    "call_window": "7:00-7:30 PM on school nights", "call_protection": True, "no_reading_messages": True,
    "location_child_safety": True, "no_tracking_coparent": True,
    "no_post_coparent": True, "no_child_social_pressure": True, "no_location_posts": True,
    "photo_posting_rule": "Only private family albums, no public posts", "notify_online_24h": True,
    "gaming_chat_rules": "Friends-list only; no voice chat with people they don't know",
    "dev_c1_devices": "Tablet (stays at Mother's home)", "dev_c1_owner": "Mother owns it and pays", "dev_c1_apps": "Reading and drawing apps only",
    "dev_c2_devices": "Phone", "dev_c2_owner": "Both parents, split 50/50", "dev_c2_apps": "Messages with family and friends; no social media yet",
    "sched_exchanges": "Fridays after school at the school; in summer, 5:00 PM at the public library",
    "dis_keep_from_children": True, "dis_in_writing": True, "dis_child_voice": True,
    "med_emergency": True, "med_emergency_hours": "2", "med_routine": True, "med_records": True,
    "med_doctors": True, "med_medicines": True, "school_messages": True, "school_conferences": True, "school_iep504": True,
    "edu_daily": True, "edu_deadlines": True, "couns_section5": True, "couns_urgent": True, "couns_continue": True,
    "extra_continue": True, "extra_written": True, "extra_child_interest": True,
    "med_notice": "In the app, within 2 days", "med_opinion": "The children's pediatrician", "med_days": "7", "med_final": "mediator",
    "edu_notice": "In the app, within 3 days", "edu_opinion": "The school counselor", "edu_days": "10", "edu_final": "mediator",
    "couns_notice": "In the app, the same day", "couns_opinion": "The children's pediatrician", "couns_days": "7", "couns_final": "coordinator",
    "extra_notice": "In the app, within a week", "extra_opinion": "The coach or club leader", "extra_days": "14", "extra_final": "status_quo",
    "ptg_c1_goal": "Reading at grade level and keeping up swimming once a week.",
    "ptg_c2_goal": "Steady grades in math and a calm, regular bedtime in both homes.",
    "bully_school_action": "Ask the teacher and counselor for a meeting with both parents within a week.",
    "bully_confidence_action": "Keep the activities where the child feels capable; praise effort, not results.",
    "bully_coparent_action": "Tell each other the same day, in the app, and agree what we say to the child.",
    "bully_digital_action": "Save screenshots, block and report, and tell the school if classmates are involved.",
    "review_months": "12",
}

FATHER = {
    **COMMON, "parent_name": "Sample Father",
    "purpose": "I want E. and N. to grow up knowing both their parents love them and work together for them.",
    "vision": "Kind, curious, confident young people who can handle setbacks and ask for help.",
    "prio_consistency": True, "prio_routines": True, "prio_academics": True, "prio_respect_coparent": True,
    "priority_elaboration": "Same bedtime and homework hour every school night; I go to every parent-teacher conference.",
    "needs_c1_dev": "Extra reading practice.", "needs_c1_action": "20 minutes of reading together each evening.",
    "needs_c2_dev": "Help with math and screen balance.", "needs_c2_action": "Weekend math help; phone charges in the kitchen.",
    "goals_12mo": "Calm exchanges every time, and both children settled at school.",
    "home_security": "Saturday pancakes, a bedtime story for E., and a quiet homework corner.",
    "counseling_strategy": "I'll keep in touch with the teachers and support counseling if either child needs it.",
    "phone_age": "13",
    "sched_regular": "Alternating weeks, changing over on Friday after school.",
    "holidays_plan": "Alternate Thanksgiving and Christmas Eve/Day each year; each child's birthday dinner with both parents if possible.",
    "decision_making": "Major school, health and religion decisions made together in writing; we each get 7 days to answer.",
    "expenses_plan": "Medical, school and childcare costs split 50/50, paid back within 30 days with a receipt in the app.",
    "relocation_notice_days": "60",
    "relocation_plan": "We meet with a mediator before any move that changes the schedule or school.",
    "med_notes": "Keep the same dentist.", "sig_typed": "Sample Father", "confirm_sign": True, "signed_at": SIGNED_AT["father"],
}

MOTHER = {
    **COMMON, "parent_name": "Sample Mother",
    "purpose": "Two steady homes where E. and N. feel safe, heard and free to love both parents.",
    "vision": "Children who are honest, resilient and kind to others.",
    "prio_open_comm": True, "prio_routines": True, "prio_moral_values": True, "prio_respect_coparent": True,
    "priority_elaboration": "A weekly check-in with each child and the same house rules in both homes.",
    "needs_c1_dev": "Confidence with reading.", "needs_c1_action": "Library visit every week.",
    "needs_c2_dev": "Stress at exams.", "needs_c2_action": "A calm study plan and a talk with the school counselor.",
    "goals_12mo": "Keep both children in their activities and our communication short and polite.",
    "home_security": "Family dinner at the table and a Sunday walk.",
    "counseling_strategy": "I'll follow the school counselor's suggestions and share updates in the app.",
    "phone_age": "14",
    "sched_regular": "Monday and Tuesday with Mother, Wednesday and Thursday with Father, alternating weekends.",
    "holidays_plan": "Alternate Thanksgiving and Christmas Eve/Day each year; each child's birthday dinner with both parents if possible.",
    "decision_making": "Major school, health and religion decisions made together in writing; we each get 7 days to answer.",
    "expenses_plan": "Medical, school and childcare costs split 50/50, paid back within 30 days with a receipt in the app.",
    "relocation_notice_days": "90",
    "relocation_plan": "We meet with a mediator before any move that changes the schedule or school.",
    "sig_typed": "Sample Mother", "confirm_sign": True, "signed_at": SIGNED_AT["mother"],
}

SHARED_PURPOSE = ("We will raise E. and N. as a team, keep adult conflict away from them, and make sure they always "
                  "feel welcome and loved in both homes.")
# Which parent's answer is picked where they differed (the other parent picks it, so both agree).
PICK = {"sched_regular": "father", "phone_age": "mother", "relocation_notice_days": "mother"}
RELOCATION_OUTCOME = ("Agreed in mediation: 75 days' written notice before either parent moves, and a mediation session "
                      "before any move that would change the schedule or school.")


def watermark(pdf: bytes) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    c.setFillColor(colors.Color(0.77, 0.61, 0.15, alpha=0.13))
    c.setFont("Helvetica-Bold", 64)
    c.translate(letter[0] / 2, letter[1] / 2)
    c.rotate(35)
    c.drawCentredString(0, 10, "SAMPLE")
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(0, -24, "made-up family \u2022 for illustration only")
    c.save()
    mark = PdfReader(io.BytesIO(buf.getvalue())).pages[0]
    w = PdfWriter()
    for page in PdfReader(io.BytesIO(pdf)).pages:
        page.merge_page(mark)
        w.add_page(page)
    out = io.BytesIO()
    w.write(out)
    return out.getvalue()


def sample_agreement() -> dict:
    """Relocation is set aside for a mediator, the rest is signed, then the mediator's outcome is added by amendment."""
    shares = {"mother": logic.shared_subset(logic.clean_statement(MOTHER)),
              "father": logic.shared_subset(logic.clean_statement(FATHER))}
    state = logic.new_agreement(shares, {"mother": "Sample Mother", "father": "Sample Father"})
    for item_id in list(state["items"]):
        if logic.section_of(state, item_id) == "relocation":
            continue
        st = logic.status_of(state["items"][item_id])
        if st == "discussion":
            src = PICK.get(item_id, "mother")
            state = logic.apply_action(state, logic._other(src), {"action": "use_option", "id": item_id, "fromRole": src})
        elif st == "proposed":
            waiting = next(r for r in logic.ROLES if not state["items"][item_id]["accepted"][r])
            state = logic.apply_action(state, waiting, {"action": "accept", "id": item_id})
        elif st == "empty":
            state = logic.apply_action(state, "mother", {"action": "propose", "id": item_id, "value": SHARED_PURPOSE})
            state = logic.apply_action(state, "father", {"action": "accept", "id": item_id})
    state = logic.apply_action(state, "father", {"action": "mediator", "section": "relocation", "on": True})
    for action in ("sign", "outcome", "sign_amendment"):
        if action == "outcome":
            state = logic.apply_action(state, "mother", {"action": "outcome", "section": "relocation", "text": RELOCATION_OUTCOME})
            continue
        for role in logic.ROLES:
            state = logic.apply_action(state, role, {"action": action, "name": state["names"][role], "version": state["version"]})
    assert state["status"] == "in_effect" and len(state["amendments"]) == 1, state["status"]
    return state


def main() -> None:
    files = {
        "sacoparents-father-foundation-statement-sample.pdf": foundation_pdf.statement_pdf("father", logic.clean_statement(FATHER) | {"signed_at": SIGNED_AT["father"]}),
        "sacoparents-mother-foundation-statement-sample.pdf": foundation_pdf.statement_pdf("mother", logic.clean_statement(MOTHER) | {"signed_at": SIGNED_AT["mother"]}),
        "sacoparents-joint-coparenting-agreement-sample.pdf": foundation_pdf.agreement_pdf(sample_agreement()),
    }
    for name, pdf in files.items():
        (OUT / name).write_bytes(watermark(pdf))
        print(name, len(PdfReader(OUT / name).pages), "pages")


if __name__ == "__main__":
    main()
