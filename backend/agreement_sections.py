"""Sections of the Co-Parenting Agreement: the one list the server, the page and the final PDF all use.

Each section has an id, a title and items. An item is {id, type, label|text, unit?, childLabel?, joint?}; {sub: "..."}
is a small heading inside a section. Pure Python, no packages needed.
"""
from __future__ import annotations

from typing import Any, Dict, List

FINAL_TEXT = {
    "mediator": "Go to a mediator",
    "coordinator": "Ask a parenting coordinator",
    "court_order": "Follow the parent who has the final say in our court order",
    "status_quo": "Keep things as they are until we agree",
}

CHECK_TEXT = {
    "commit_no_badmouth": "Neither parent criticizes or speaks badly of the other parent in front of the children or where they can hear, and each corrects others who do.",
    "commit_no_messenger": "Neither parent uses the children as messengers or informants about the other parent's home, relationships, or personal life.",
    "commit_call_access": "Both parents support reasonable phone, video, or message contact between the children and the other parent, without listening in or interfering.",
    "commit_transitions": "Drop-offs and pick-ups are on time, calm, and free of tension or confrontation.",
    "dis_keep_from_children": "Disagreements are never discussed in front of the children or through them.",
    "dis_in_writing": "Important decisions, and the reasons for them, are put in writing in the app.",
    "dis_child_voice": "Older children's views are heard, but the adults make the decision.",
    "school_counselor_allowed": "Either parent or the school may arrange school counselor check-ins without unnecessary delay.",
    "counselor_neutral": "School counselors stay neutral supporters of the children and are not drawn into court disputes.",
    "school_records_equal": "Both parents have equal access to grades, IEPs, portal logins, attendance, and discipline notes.",
    "edu_daily": "Day-to-day school matters (homework, projects, field trips) are handled by the parent with the children at the time.",
    "edu_deadlines": "If a school deadline is coming, we decide before it, even if that means a shorter discussion.",
    "med_emergency": "In an emergency, either parent may get care right away and tells the other parent as soon as possible.",
    "med_routine": "Routine care (checkups, dentist, scheduled vaccines) doesn't need advance agreement; the other parent is told the results.",
    "med_records": "Both parents can talk directly with the children's doctors and see their records.",
    "med_doctors": "We choose the children's doctors and dentists together, and neither parent changes them without telling the other first.",
    "med_medicines": "Medicines, refills and instructions travel with the children between homes, and each home gives them as prescribed.",
    "school_messages": "Both parents are on the school's contact and message lists and get school emails, newsletters and alerts directly.",
    "school_conferences": "Both parents are welcome at parent-teacher conferences, together or separately; a parent who can't go is told what was discussed.",
    "school_iep504": "If a child has an IEP or 504 plan, both parents are invited to its meetings and get a copy of the plan and any changes.",
    "protocol_support": "Outside support guidelines: A licensed, objective professional is chosen by both parents. If they can't agree within 14 days, the school counselor or pediatrician suggests 3 options and the parents take turns crossing one off. Both parents have an equal chance to attend the first meeting and feedback sessions. Sessions stay private for the child, and parents won't question the child about them. Providers are there for the child, not as witnesses in custody matters.",
    "couns_section5": "Counselors are chosen using the outside support guidelines in this agreement.",
    "couns_urgent": "If a child may be at risk of harming themselves or others, either parent gets help right away and tells the other parent immediately.",
    "couns_continue": "Counseling already underway continues while we work out a disagreement.",
    "covenant_commit": "Activities & social events: A child's school, activities, and time with friends belong to the child. Neither parent keeps a child from practices, games, meetings, club activities, or important social events because they fall during that parent's time. Both parents provide transport, gear, and encouragement, whoever's day it is.",
    "attend_greet_freely": "The children may hug and greet both parents freely at events, without guilt.",
    "attend_no_friction": "Neither parent sits or stands at events in a way meant to cause friction.",
    "extra_continue": "Activities already agreed continue while we work out a disagreement.",
    "extra_written": "A new activity that costs money or uses the other parent's time starts only after both parents agree in writing.",
    "extra_child_interest": "The child's own interest and commitment count heavily.",
    "phone_travels": "A child's phone travels with them. Neither parent keeps it from the other home.",
    "charge_central": "No phones, tablets, or internet-connected screens in bedrooms overnight; devices charge in a shared spot.",
    "passwords_shared": "Both parents can access the children's device passcodes, accounts, and parental controls.",
    "call_protection": "Taking away a child's phone as a consequence won't cut off their contact with the other parent.",
    "no_reading_messages": "Parents don't read a child's messages to find out about the other parent's home.",
    "location_child_safety": "If a child's phone shares its location, it's for the child's safety only, and both parents have the same access or neither does.",
    "no_tracking_coparent": "AirTags, location sharing, and tracking features are never used to follow the other parent.",
    "no_post_coparent": "Neither parent posts about the other parent, the separation, or court matters.",
    "no_child_social_pressure": "Neither parent asks a child to post, unfollow, block, or message anyone because of adult conflict.",
    "no_location_posts": "Children's photos are never posted with school names, locations, or live check-ins.",
    "notify_online_24h": "Both parents tell each other within 24 hours about cyberbullying, unwanted contact from adults, or anything sexual sent to or from a child.",
}

AREA_TITLES = {"med": "Medical & dental decisions", "edu": "School & education decisions",
               "couns": "Counseling & mental health", "extra": "Extracurricular activities"}


def _c(i: str) -> Dict[str, Any]:
    return {"id": i, "type": "check", "text": CHECK_TEXT[i]}


def _t(i: str, label: str, long: bool = False) -> Dict[str, Any]:
    return {"id": i, "type": "long" if long else "text", "label": label}


def _n(i: str, label: str, unit: str = "") -> Dict[str, Any]:
    return {"id": i, "type": "number", "label": label, "unit": unit}


def _sub(t: str) -> Dict[str, Any]:
    return {"sub": t}


def _area(key: str) -> List[Dict[str, Any]]:
    return [_sub(AREA_TITLES[key]), _t(f"{key}_notice", "How and how soon to raise it"),
            _t(f"{key}_opinion", "Who gives a neutral opinion"),
            _n(f"{key}_days", "Days to try to agree before the next step", "days"),
            {"id": f"{key}_final", "type": "choice", "label": "If we still can't agree"},
            _t(f"{key}_notes", "Other notes", True)]


def sections(slots: List[int]) -> List[Dict[str, Any]]:
    children = [{"id": f"child{i}", "type": "text", "label": f"Child {i} (initials and age)"} for i in slots]
    goals = [{"id": f"ptg_c{i}_goal", "type": "long", "childLabel": i, "label": "1-year goal"} for i in slots]
    devices: List[Dict[str, Any]] = []
    for i in slots:
        devices += [{"id": f"dev_c{i}_devices", "type": "text", "childLabel": i, "label": "Devices now"},
                    {"id": f"dev_c{i}_owner", "type": "text", "childLabel": i, "label": "Who owns it and who pays"},
                    {"id": f"dev_c{i}_apps", "type": "text", "childLabel": i, "label": "Apps and social media allowed"}]
    phones = ([_t("phone_age", "Age for first smartphone"), _t("social_age", "Age for social media accounts"),
               _t("curfew_school", "School-night device curfew"), _t("curfew_weekend", "Weekend screen time")]
              + ([_sub("Each child's devices")] + devices if devices else [])
              + [_sub("Same rules in both homes"), _t("controls_app", "Parental-controls app and settings in both homes"),
                 _t("device_free_times", "Device-free times"), _t("purchase_rules", "Downloads and purchases"),
                 _c("phone_travels"), _c("charge_central"), _c("passwords_shared"),
                 _sub("Contact & privacy"), _t("call_window", "Regular call or video time with the other parent"),
                 _c("call_protection"), _c("no_reading_messages"), _c("location_child_safety"), _c("no_tracking_coparent"),
                 _sub("Posting online"), _c("no_post_coparent"), _c("no_child_social_pressure"), _c("no_location_posts"),
                 _t("photo_posting_rule", "Posting children's photos publicly"),
                 _sub("Online safety"), _t("gaming_chat_rules", "Gaming chat and messaging with people they don't know"),
                 _c("notify_online_24h")])
    return [
        {"id": "children", "title": "Parents & Children", "subtitle": "Who this agreement covers", "items": children},
        {"id": "our_purpose", "title": "Our Shared Purpose", "subtitle": "Written together, in your own words",
         "items": [{"id": "shared_purpose", "type": "long", "joint": True, "label": "Our shared purpose for the children"}]},
        {"id": "schedule", "title": "Parenting Schedule", "subtitle": "Where the children are on school days, weekends and exchange days",
         "items": [_t("sched_regular", "Regular parenting schedule", True), _t("sched_exchanges", "Where and when exchanges happen"),
                   _c("commit_transitions")]},
        {"id": "holidays", "title": "Holidays & Special Days",
         "items": [_t("holidays_plan", "Holidays, birthdays and school breaks", True)]},
        {"id": "decisions", "title": "Decision-Making",
         "subtitle": "If our court order says which parent has the final say, the court order applies.",
         "items": [_t("decision_making", "How we make major decisions together", True), _c("dis_in_writing"), _c("dis_child_voice")]},
        {"id": "education", "title": "Education",
         "items": [_c("school_counselor_allowed"), _c("counselor_neutral"), _c("school_records_equal"), _c("school_messages"),
                   _c("school_conferences"), _c("school_iep504"), _c("edu_daily"), _c("edu_deadlines")]},
        {"id": "healthcare", "title": "Healthcare",
         "items": [_c("med_emergency"), _n("med_emergency_hours", "Tell the other parent about emergency care within", "hours"),
                   _c("med_routine"), _c("med_records"), _c("med_doctors"), _c("med_medicines"), _sub("Counseling & mental health"),
                   _c("protocol_support"), _c("couns_section5"), _c("couns_urgent"), _c("couns_continue")]},
        {"id": "communication", "title": "Communication",
         "items": [_c("commit_no_badmouth"), _c("commit_no_messenger"), _c("commit_call_access"), _c("dis_keep_from_children")]},
        {"id": "expenses", "title": "Expenses",
         "items": [{"id": "cost_split", "type": "split", "label": "Activity cost split"},
                   _t("expenses_plan", "Other child costs (medical, school, childcare)", True)]},
        {"id": "relocation", "title": "Relocation",
         "items": [_n("relocation_notice_days", "Written notice before either parent moves", "days"),
                   _t("relocation_plan", "If a parent wants to move", True)]},
        {"id": "disputes", "title": "Dispute Resolution", "subtitle": "What we do when we can't agree",
         "items": _area("med") + _area("edu") + _area("couns") + _area("extra")},
        {"id": "activities", "title": "Activities & Friends",
         "items": [_c("covenant_commit"), _n("max_activities", "Most activities per child at one time", "activities"),
                   _c("attend_greet_freely"), _c("attend_no_friction"), _c("extra_continue"), _c("extra_written"),
                   _c("extra_child_interest")]},
        {"id": "bullying", "title": "Bullying Response", "subtitle": "What both parents do if a child is bullied, left out, or harassed",
         "items": [_t("bully_school_action", "Working with the school", True), _t("bully_confidence_action", "Building confidence", True),
                   _t("bully_coparent_action", "Parent-to-parent communication", True), _t("bully_digital_action", "Online safety", True)]},
        {"id": "phones", "title": "Phones, Screens & Social Media", "items": phones},
        {"id": "goals", "title": "Each Child's 1-Year Goals", "subtitle": "Paths to Grow: where we hope each child will be in a year",
         "items": goals},
        {"id": "review", "title": "Review", "items": [_n("review_months", "Review this agreement every", "months")]},
    ]


SECTION_IDS = tuple(s["id"] for s in sections([]))


def item_defs(slots: List[int]) -> List[Dict[str, Any]]:
    return [d for s in sections(slots) for d in s["items"] if "sub" not in d]
