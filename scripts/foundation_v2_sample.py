"""Filled-in example for the Edition 2 Foundation Statement (made-up family, initials only).

Keys are the blanks' data-tip values in build_foundation_statement_v2.py. Wording comes from the owner's merged text.
"""

SAMPLE_VALUES = {
    "Parent name": "Parent 1 (Mother) - sample",
    "Children initials and ages": "E. (9), N. (13)",
    "Date": "October 2026",
    "Child A strengths": "kind, creative, curious",
    "Child B strengths": "athletic, funny, a natural leader",
    "Child A growing in": "confidence, managing big feelings",
    "Child B growing in": "focus and organization, follow-through, math",
    "Emotional wellness wishes": (
        "I want E. to start therapy now and N. to see his school counselor regularly. I also want both parents "
        "to get the same information from every counselor and therapist."
    ),
    "Child A initials and age": "E. (9)",
    "Child B initials and age": "N. (13)",
    "How they are doing (1–5) - Child A": "3: doing okay",
    "How they are doing (1–5) - Child B": "2: having a hard time",
    "What I have noticed - Child A": 'Worry before exchanges, trouble sleeping, asks which house is "home"',
    "What I have noticed - Child B": "Irritable, withdrawn, grades dropped since spring, up late on his phone",
    "What helps them feel secure - Child A": (
        "Same routine in both homes, advance notice of changes, her stuffed rabbit travelling with her"
    ),
    "What helps them feel secure - Child B": "One-on-one time, being outdoors, being trusted with small decisions",
    "School counselor plan - Child A": "As-needed check-ins",
    "School counselor plan - Child B": "Regular check-ins every two weeks",
    "Who can ask for a counselor visit - Child A": "E., her teacher or either parent",
    "Who can ask for a counselor visit - Child B": "N. or either parent",
    "Therapy plan - Child A": "Start now",
    "Therapy plan - Child B": "Start if the school counselor recommends it",
    "Type of therapy and how often - Child A": "Individual play therapy, weekly",
    "Type of therapy and how often - Child B": "Individual therapy; how often to be decided",
    "Current counselor or therapist - Child A": "School counselor at E.'s elementary school",
    "Current counselor or therapist - Child B": "School counselor at N.'s middle school",
    "When to start therapy": (
        "If N.'s grades keep dropping or he stays withdrawn for more than a month, or if either child asks to talk "
        "to someone."
    ),
    "Hours to share an update": "48",
    "My percent": "50",
    "Other parent percent": "50",
    "Child A initials": "E.",
    "Child B initials": "N.",
    "Child A 1 year month and year": "Oct 2027",
    "Child A 1 year - Age then": "10",
    "Child A 1 year - Where I want to see them": "Sleeping through the night in both homes and reading at grade level",
    "Child A 1 year - Focus": "Emotional health, school",
    "Child A 2 years month and year": "Oct 2028",
    "Child A 2 years - Age then": "11",
    "Child A 2 years - Where I want to see them": "Two close friends, still in art, comfortable speaking up in class",
    "Child A 2 years - Focus": "Friendships, talents",
    "Child A 5 years month and year": "Oct 2031",
    "Child A 5 years - Age then": "14",
    "Child A 5 years - Where I want to see them": "Starting high school confident and close to both of us",
    "Child A 5 years - Focus": "Independence, family",
    "Child B 1 year month and year": "Oct 2027",
    "Child B 1 year - Age then": "14",
    "Child B 1 year - Where I want to see them": "Passing algebra and talking to an adult he trusts about how he feels",
    "Child B 1 year - Focus": "School, emotional health",
    "Child B 2 years month and year": "Oct 2028",
    "Child B 2 years - Age then": "15",
    "Child B 2 years - Where I want to see them": "On the high school baseball team with at least a 2.8 GPA",
    "Child B 2 years - Focus": "Talents, school",
    "Child B 5 years month and year": "Oct 2031",
    "Child B 5 years - Age then": "18",
    "Child B 5 years - Where I want to see them": "Graduated, with a plan for college or a trade he chose himself",
    "Child B 5 years - Focus": "Independence, school",
    "Most activities at a time": "three",
    "Phones and screens wishes": (
        "I want the same phone and screen rules in both homes, with the same parental controls. E. should wait for "
        "a smartphone until 12, and N. should keep his with firmer limits on school nights."
    ),
    "Phone now - Child A": "None; may use a parent's phone to call the other parent",
    "Phone now - Child B": "Smartphone, no controls set",
    "Own smartphone - Child A": "At age 12–13",
    "Own smartphone - Child B": "Keeps his phone",
    "Social media - Child A": "Not before 16",
    "Social media - Child B": "At 15, with both parents following each account",
    "School-day screen time (not homework) - Child A": "Under 1 hour",
    "School-day screen time (not homework) - Child B": "1–2 hours",
    "Devices put away - Child A": "Overnight (charged outside the bedroom), meals, homework",
    "Devices put away - Child B": "Overnight (charged outside the bedroom), homework",
    "Contact with the other parent - Child A": "A scheduled video call at 7:00 pm",
    "Contact with the other parent - Child B": "Calls and texts whenever he wants",
    "Other concern": "N. is on his phone past 1:00 am on school nights, and his grades have dropped.",
}

_ACTIVITIES = [
    ("E.", "Soccer", "Continue", "Mother", "50 / 50"),
    ("E.", "Girl Scouts", "Begin this school year", "Father", "50 / 50"),
    ("E.", "Saturday art class", "Continue", "Parent whose time it is", "50 / 50"),
    ("N.", "Club baseball", "Continue (spring and fall)", "Parent whose time it is", "50 / 50"),
    ("N.", "Math tutoring, twice a week", "Begin in November", "Parent whose time it is", "60% Mother, 40% Father"),
]
for _r, _row in enumerate(_ACTIVITIES, 1):
    for _h, _v in zip(("Child", "Activity", "Status", "Transportation", "Costs"), _row):
        SAMPLE_VALUES[f"{_h} row {_r}"] = _v

_CLASS_HEADERS = ("Class or group", "Status", "When / how often", "Proof I can share")
_EVENT_HEADERS = ("Child", "Event", "How often", "Which parent goes")
_EVENTS = [
    ("E.", "Soccer games", "Weekly in the fall", "Both"),
    ("E.", "Art class show", "Once a year", "Both"),
    ("N.", "Baseball games", "Weekly, spring and fall", "Parent whose time it is; the other may come"),
    ("N.", "School award night", "Once a year", "Both"),
]


def _rows(values, prefix, headers, rows):
    for r, row in enumerate(rows, 1):
        for h, v in zip(headers, row):
            values[f"{prefix}{h} row {r}"] = v


_rows(SAMPLE_VALUES, "Classes: ", _CLASS_HEADERS, [
    ("Co-parenting class (online, 4 weeks)", "Finished, Sept 2026", "Once", "Certificate"),
    ("Parent support group", "Plan to start", "Twice a month", "Sign-in sheet"),
])
_rows(SAMPLE_VALUES, "Events: ", _EVENT_HEADERS, _EVENTS)

# Parent 2 (Father, "A."): agrees on most points; differs on Emma's therapy frequency, the math tutoring cost split,
# Emma's social media age, Noah's school-day screen time and Emma's daily call time; did not tick "parenting styles".
PARENT2_UNCHECK = ["Differences in parenting styles."]
PARENT2_VALUES = dict(SAMPLE_VALUES)
PARENT2_VALUES.update({
    "Parent name": "Parent 2 (Father, A.) - sample",
    "Emotional wellness wishes": (
        "I want E. to see a therapist, starting every other week, and N. to keep seeing his school counselor. "
        "N. should start therapy only if the counselor recommends it."
    ),
    "Child A strengths": "kind, artistic, curious",
    "Child B strengths": "athletic, funny, a leader on his team",
    "Child A growing in": "confidence, big feelings",
    "Child B growing in": "organization, finishing what he starts, math",
    "What I have noticed - Child A": "Clingy at drop-offs, trouble falling asleep",
    "What I have noticed - Child B": "Quiet, staying in his room, grades slipping",
    "What helps them feel secure - Child A": "The same bedtime routine in both homes, her rabbit, knowing the plan ahead",
    "What helps them feel secure - Child B": "Time outdoors, sports, being trusted",
    "Type of therapy and how often - Child A": "Individual therapy, every other week",
    "Child A 1 year - Where I want to see them": "Feels settled in both homes and sleeps through the night",
    "Child A 1 year - Focus": "Emotional health, family",
    "Child A 2 years - Where I want to see them": "Has good friends and keeps doing art or soccer",
    "Child A 5 years - Where I want to see them": "Confident starting high school, close to both parents",
    "Child B 1 year - Where I want to see them": "Passes algebra and sees the counselor when he needs to",
    "Child B 2 years - Where I want to see them": "Plays high school baseball and keeps a B average",
    "Child B 5 years - Where I want to see them": "Graduates and has a plan he is excited about",
    "Costs row 5": "50 / 50",
    "Phones and screens wishes": (
        "The same rules in both homes. E. can have a phone at 12. N. keeps his phone, with more screen time "
        "allowed than now."
    ),
    "Own smartphone - Child A": "At age 12",
    "Social media - Child A": "At 14",
    "Social media - Child B": "At 15, both parents know every account",
    "School-day screen time (not homework) - Child B": "2–3 hours",
    "Contact with the other parent - Child A": "A phone call at bedtime",
    "Other concern": "",
})
for _k in [k for k in PARENT2_VALUES if k.startswith("Classes: ")]:
    del PARENT2_VALUES[_k]
_rows(PARENT2_VALUES, "Classes: ", _CLASS_HEADERS, [
    ("Parenting program for fathers", "Taking now", "Weekly, 10 weeks", "Certificate when finished"),
    ("Co-parenting class (online, 4 weeks)", "Plan to start", "Once", "Certificate"),
])
PARENT1_UNCHECK = []
