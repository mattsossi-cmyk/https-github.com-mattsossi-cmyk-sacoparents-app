"""Branching safety check (founder's approved question set): questions, branching and tier rules in one place.

The frontend gets QUESTIONS from GET /api/self-journey/safety-check/questions and only decides which screen comes next;
the tier is always worked out here. Answer values: no / old (more than 12 months ago) / year (last 12 months) /
month (last month) / yes / sometimes / unsure / not_separated / skip ("Prefer not to answer"), per question kind.
"""
from typing import Any, Dict, List

SKIP = "skip"
KINDS = {
    "tf": [("no", "No"), ("old", "Yes, more than 12 months ago"), ("year", "Yes, in the last 12 months"),
           ("month", "Yes, in the last month")],
    "yn": [("yes", "Yes"), ("no", "No")],
    "ysn": [("yes", "Yes"), ("sometimes", "Sometimes"), ("no", "No")],
    "ynu": [("yes", "Yes"), ("no", "No"), ("unsure", "Not sure")],
    "yn_sep": [("yes", "Yes"), ("no", "No"), ("not_separated", "Not separated")],
    "sep": [("not", "Not separated"), ("planning", "Planning to separate"), ("year", "In the last 12 months"),
            ("older", "More than 12 months ago")],
}
ANY_YES = ["old", "year", "month"]
RECENT = ["year", "month"]

# section: core (everyone), a follow-up section (opened by its core question) or context.
QUESTIONS: List[Dict[str, Any]] = [
    {"id": "C1", "section": "core", "kind": "yn", "red_on": ["yes"], "red_weighted": True, "emergency_on": ["yes"],
     "text": "Are you or your children in danger right now?"},
    {"id": "C2", "section": "core", "kind": "ysn", "amber_on": ["yes", "sometimes"],
     "text": "Are you afraid of the other parent?"},
    {"id": "C3", "section": "core", "kind": "tf", "amber_on": RECENT, "history_on": ["old"], "opens": "physical",
     "text": "Has the other parent ever pushed, hit, kicked, or physically hurt you?"},
    {"id": "C4", "section": "core", "kind": "tf", "red_on": ANY_YES, "red_weighted": True,
     "text": "Has the other parent ever put their hands, arm, or an object on your neck, or blocked your breathing?"},
    {"id": "C5", "section": "core", "kind": "tf", "red_on": ANY_YES, "red_weighted": True,
     "text": "Has the other parent threatened to kill you, your children, or themselves?"},
    {"id": "C6", "section": "core", "kind": "ynu", "amber_on": ["yes"], "opens": "weapons",
     "text": "Does the other parent own or have easy access to a gun or other weapon?"},
    {"id": "C7", "section": "core", "kind": "tf", "amber_on": RECENT, "history_on": ["old"], "opens": "control",
     "text": "Has the other parent tried to control your money, phone, movements, or who you see, or watched or tracked you?"},
    {"id": "C8", "section": "core", "kind": "tf", "red_on": ANY_YES, "red_weighted": True,
     "text": "Has the other parent pressured or forced you into sexual activity you did not want?"},
    {"id": "C9", "section": "core", "kind": "tf", "amber_on": RECENT, "history_on": ["old"], "opens": "children",
     "text": "Have your children seen or heard violence or threats, or has the other parent hurt or threatened them?"},
    {"id": "C10", "section": "core", "kind": "sep", "text": "When did you and the other parent separate?"},
    {"id": "P1", "section": "physical", "kind": "ynu", "red_on": ["yes"], "red_weighted": True,
     "text": "Has it happened more often, or got worse, recently?"},
    {"id": "P2", "section": "physical", "kind": "yn", "red_on": ["yes"], "red_weighted": True,
     "text": "Have you been injured or needed medical care because of it?"},
    {"id": "P3", "section": "physical", "kind": "yn_sep", "amber_on": ["yes"],
     "text": "Has it happened since you separated?"},
    {"id": "W1", "section": "weapons", "kind": "tf", "red_on": ANY_YES, "red_weighted": True,
     "text": "Has the other parent used a weapon against you, or threatened you with one?"},
    {"id": "K1", "section": "control", "kind": "tf", "amber_on": RECENT, "history_on": ["old"],
     "text": "Has the other parent read your messages, tracked your location, or used apps or devices to watch you?"},
    {"id": "K2", "section": "control", "kind": "yn_sep", "red_on": ["yes"], "red_weighted": True,
     "text": "Since you separated, has the other parent followed you or shown up where you are without being invited?"},
    {"id": "CH1", "section": "children", "kind": "tf", "red_on": ANY_YES, "red_weighted": True,
     "text": "Has the other parent hurt or threatened the children directly?"},
    {"id": "CH2", "section": "children", "kind": "tf", "amber_on": RECENT, "history_on": ["old"],
     "text": "Has the other parent used the children to pass messages, spy on you, or threaten you?"},
    {"id": "CH3", "section": "children", "kind": "ysn", "amber_on": ["yes", "sometimes"],
     "text": "Are you worried about the children's safety during the other parent's time?"},
    {"id": "X1", "section": "context", "kind": "ynu", "red_on": ["no"], "red_weighted": True,
     "text": "Do you feel safe going home today?"},
    {"id": "X2", "section": "context", "kind": "ynu",
     "text": "Are there current protective orders, police reports, or CPS involvement?"},
    {"id": "X3", "section": "context", "kind": "ysn",
     "text": "Does the other parent's drinking or drug use make things more dangerous?"},
]
BY_ID = {q["id"]: q for q in QUESTIONS}
OPENERS = {q["opens"]: q["id"] for q in QUESTIONS if q.get("opens")}
CHANNELS = ["Phone call", "Text message", "Email"]


def flag_of(q: Dict[str, Any], v: Any) -> str:
    """red / amber / history / skipped_red / '' for one answer."""
    if v in q.get("red_on", []):
        return "red"
    if v in q.get("amber_on", []):
        return "amber"
    if v in q.get("history_on", []):
        return "history"
    if v == SKIP and q.get("red_weighted"):
        return "skipped_red"
    return ""


def visible(answers: Dict[str, Any]) -> List[str]:
    """Question ids this parent is shown, in order, given their answers so far."""
    out: List[str] = []
    for q in QUESTIONS:
        sec = q["section"]
        if sec == "context":
            shown = any(flag_of(BY_ID[i], answers.get(i)) in ("red", "amber", "skipped_red") for i in out)
        elif sec != "core":
            opener_id = OPENERS[sec]
            opener = answers.get(opener_id)
            allowed = {k for k, _ in KINDS[BY_ID[opener_id]["kind"]]} | {SKIP}
            shown = opener in allowed and opener != "no"
        else:
            shown = True
        if shown:
            out.append(q["id"])
    return out


def clean(answers: Dict[str, Any]) -> Dict[str, str]:
    """Only answers to questions this parent was shown, with allowed values."""
    kept: Dict[str, str] = {}
    for qid in visible(answers):
        v = answers.get(qid)
        if v == SKIP or v in {k for k, _ in KINDS[BY_ID[qid]["kind"]]}:
            kept[qid] = v
    return kept


def score(answers: Dict[str, str]) -> Dict[str, Any]:
    flags: Dict[str, List[str]] = {"red": [], "amber": [], "history": [], "skipped_red": []}
    for qid, v in answers.items():
        f = flag_of(BY_ID[qid], v)
        if f:
            flags[f].append(qid)
    # Three or more recent Amber answers besides C6, together with C6 Yes or a separation in the last 12 months, is Red.
    # C6 itself doesn't count toward the three (reading confirmed by the PDF author).
    others = [qid for qid in flags["amber"] if qid != "C6"]
    combo = len(others) >= 3 and (answers.get("C6") == "yes" or answers.get("C10") == "year")
    tier = "red" if flags["red"] or combo else "amber" if flags["amber"] or flags["skipped_red"] else "green"
    return {"tier": tier, **flags, "combo_red": combo}


def display(answers: Dict[str, str]) -> List[Dict[str, str]]:
    """Question text and answer label, in order, for the reviewer."""
    labels = lambda q: dict(KINDS[q["kind"]] + [(SKIP, "Prefer not to answer")])  # noqa: E731
    return [{"id": qid, "question": BY_ID[qid]["text"], "answer": labels(BY_ID[qid]).get(answers[qid], answers[qid]),
             "flag": flag_of(BY_ID[qid], answers[qid])} for qid in visible(answers) if qid in answers]


def public_questions() -> Dict[str, Any]:
    return {"questions": QUESTIONS, "kinds": KINDS, "skip": SKIP, "openers": OPENERS, "channels": CHANNELS}
