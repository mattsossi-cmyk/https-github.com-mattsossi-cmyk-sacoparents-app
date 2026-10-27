"""Filled-in Edition 2 Commitment Agreement example (Parent 1 = father, Parent 2 = mother, one child "A.").

Built from the father's and mother's example Foundation Statements: what both said is filled in; the three things they
said differently (overnight pace, calls between visits, school location) stay "To be decided" and sit in section 4.
Keys are blank tips from build_commitment_agreement_v2.py; "N|tip" applies only in section N.
"""

VALUES = {
    "Prepared for": "A.'s parents and their mediator (example)",
    "Date prepared": "October 2026",
    "Parent 1": "Father (example; name left blank)",
    "Parent 2": "Mother (example; name left blank)",
    "Child's initials - row 1": "A.",
    "Age - row 1": "Baby (under 1)",
    "School / grade - row 1": "Not in school yet",
    "Important needs - row 1": "A secure bond with both parents; the same feeding and sleep routine in both homes",
    "Our additional shared goals": ("A. builds a close, secure bond with both parents and both extended families, with calm "
                                    "exchanges and parents who share every health update the same day."),
    "Our strongest areas of agreement are": ("Predictable feeding, nap and bedtime routines in both homes; both parents fully "
                                             "informed about A.'s medical care; faith, kindness and respect; and keeping "
                                             "A. out of adult conflict."),
    "We want our child to experience": ("Unhurried time with each parent, love from both extended families, calm "
                                        "exchanges, and the freedom to love both parents without guilt."),
    # 4. Areas requiring further discussion
    "Topic - row 1": "Overnight time",
    "Parent 1's concern - row 1": "Start overnights soon so our bond keeps growing.",
    "Parent 2's concern - row 1": "Step up gradually: longer daytime visits first, then overnights.",
    "Child-focused question - row 1": "What pace builds A.'s bond with his father and keeps his sleep steady?",
    "Topic - row 2": "Calls between visits",
    "Parent 1's concern - row 2": "Call on the days I am not with him.",
    "Parent 2's concern - row 2": "Scheduled video calls twice a week, around his naps.",
    "Child-focused question - row 2": "How often can A. see and hear his father in a way that fits his naps?",
    "Topic - row 3": "School (later)",
    "Parent 1's concern - row 3": "A strong school, even if it means more travel for me.",
    "Parent 2's concern - row 3": "A school close to the home where he spends most school nights.",
    "Child-focused question - row 3": "Which school will fit A.'s needs when he is ready, and what travel is realistic?",
    # 5. Communication
    "Routine matters: within": "24 hours",
    "Time-sensitive child matters: within": "2 hours",
    "Additional communication boundaries": ("Messages go through the co-parenting app. Health updates are shared the same "
                                            "day. No adult issues at exchanges or in front of A."),
    # 6. Transitions
    "Location": "A public place both parents agree on",
    "Time": "As set in the parenting schedule (overnight pace to be decided; see section 4)",
    "Transportation responsibility": "Father picks A. up and brings him back",
    "Authorised pickup persons": "Either parent; a grandparent with one day's written notice",
    "Special safety or transition arrangements": ("A.'s bag travels with him: bottles, his feeding and nap schedule, his "
                                                  "comfort blanket, and any medicine with written instructions. A fitted "
                                                  "car seat in both cars."),
    # 7. Education
    "Primary school contact": "Not in school yet; the childcare contact is shared with both parents",
    "Educational priorities": ("Early learning through reading, play and routine in both homes. Choose a preschool "
                               "together when A. is about 3."),
    "Decisions requiring joint discussion": "Childcare, preschool and school (school location to be decided; see section 4).",
    # 8. Medical
    "Type of provider - row 1": "Pediatrician",
    "Provider's name - row 1": "A.'s pediatrician (name kept on file)",
    "Contact information - row 1": "Both parents use the patient portal",
    "Type of provider - row 2": "Childcare provider",
    "Provider's name - row 2": "To be added when chosen",
    "Contact information - row 2": "Shared with both parents",
    "Medication-sharing plan": "Any medicine travels with A., with the dose and times written down.",
    "Emergency notification plan": "The parent with A. calls the other parent right away, then texts updates.",
    "Decisions requiring consultation": "New treatments, specialist referrals and any procedure.",
    # 9-12
    "How expenses will be discussed": "In writing before signing up; usually 50 / 50",
    "How schedule conflicts will be handled": "Swaps offered in writing; the parent whose time it is decides",
    "The three areas where consistency matters most are": ("1. Feeding and nap schedule.  2. Bedtime routine.  "
                                                           "3. Car-seat and safe-sleep rules."),
    "Agreed professional or mediator": "To be decided together",
    "Applicable safety boundaries": "No safety restrictions are in place. Exchanges stay brief and calm, in a public place.",
    # 15-17
    "Hours of written notice for schedule changes": "48",
    "Comfort items by child": "A.: his blanket and favorite soft toy",
    "Hours to tell the other parent": "24",
    "School counselor plan - row 1": "Not needed now; revisit when A. starts school",
    "How often - row 1": "-",
    "17|Plan - row 1": "Not needed now",
    "Type of therapy - row 1": "Only if his doctor recommends it",
    "Frequency - row 1": "-",
    "Days to act on a recommendation": "30",
    "Children who use telehealth": "Not needed now",
    "Parent 1 percent": "50",
    "Parent 2 percent": "50",
    # 18. Paths to growth
    "Review month": "October",
    "Child A initials": "A.",
    "Child A strengths": "Happy, curious, calm with a familiar routine",
    "Child A growing in": "Settling into two homes; sleeping through the night",
    # 19. Activities
    "Most activities at a time": "2",
    # 20. Phones
    "Hours to report device concerns": "24",
    # Reconciled summary
    "What We Agree On": ("A secure bond with both parents. The same feeding, nap and bedtime routine in both homes. Both "
                         "parents share every health update the same day. Calm, brief exchanges in a public place. "
                         "Messages through a co-parenting app. Time with both extended families. Raising A. with faith, "
                         "kindness and respect. Saving for his future together. Review in 90 days."),
    "What Our Child Needs": ("Stability, consistent bonding time with each parent, predictable care routines, and a calm "
                             "home life free of adult conflict."),
    "What Each Parent Will Do": ("Father: finish a parenting program for fathers; open a savings account for A. Mother: "
                                 "finish a co-parenting class; share the weekly care schedule; add both parents to the "
                                 "pediatrician's portal. Both: set up the co-parenting app; plan extended-family visits."),
    "What Still Requires Mediation": ("1. The pace of overnight time.  2. How often A. has video calls with his father "
                                      "between visits.  3. Which school A. will attend later, and how far is realistic."),
}

_ACTIONS = [
    ("Finish a parenting program for fathers", "Father", "Within 3 months", "Mother (certificate)"),
    ("Finish a co-parenting class", "Mother", "Within 3 months", "Father (certificate)"),
    ("Share the weekly feeding, nap and care schedule", "Mother", "Every Sunday", "Father"),
    ("Set up the co-parenting app", "Both", "Within 2 weeks", "Both"),
    ("Add both parents to the pediatrician's portal", "Mother", "Within 1 month", "Father"),
    ("Open a savings account for A.", "Father", "Within 6 months", "Mother"),
    ("Plan visits with both extended families", "Both", "Within 3 months", "Both"),
]
for _r, _row in enumerate(_ACTIONS, 1):
    for _h, _v in zip(("Commitment", "Parent", "Deadline", "Confirmed by"), _row):
        VALUES[f"13|{_h} - row {_r}"] = _v

_GOALS = [
    ("1 year", "Oct 2027", "About 2", "Feels safe and at home with both parents and both families", "Family, emotional health"),
    ("2 years", "Oct 2028", "About 3", "Starts preschool or a play group and enjoys other children", "Friendships, school"),
    ("5 years", "Oct 2031", "About 6", "Starts first grade confident, trying activities he chose himself", "School, talents"),
]
for _when, *_row in _GOALS:
    for _h, _v in zip(("Month / year", "Age then", "Shared goal", "Focus"), _row):
        VALUES[f"Child A {_h} - {_when}"] = _v

_ACTIVITIES = [
    ("A.", "Library story time", "Begin now", "Parent whose time it is", "Free", "No"),
    ("A.", "Baby swim or music class", "Begin at about 18 months", "Parent whose time it is", "50% / 50%", "No"),
]
for _r, _row in enumerate(_ACTIVITIES, 1):
    for _h, _v in zip(("Child", "Activity", "Plan", "Transport", "Costs", "Both parents' time?"), _row):
        VALUES[f"19|{_h} - row {_r}"] = _v

_PHONES = [
    ("Child's initials", "A."),
    ("Own smartphone (keeps it now, or from what age)", "Not before 12; to be talked about later"),
    ("Until then, how they call the other parent", "Video call on a parent's phone"),
    ("Social media (from what age)", "Not before 15"),
    ("Recreational screen time on school days", "None until age 2, then under 1 hour"),
    ("Devices put away (overnight and charged outside the bedroom, homework, meals)", "Overnight and at meals"),
    ("Contact with the other parent (a set daily call time, or whenever they want)",
     "Video calls; how often is to be decided (section 4)"),
    ("Parental controls", "The same controls in both homes"),
]
for _label, _v in _PHONES:
    VALUES[f"Phones Child A - {_label[:40]}"] = _v

TICKS = {
    "1": ["Improve everyday co-parenting", "Prepare for mediation", "Create greater consistency between homes"],
    "2": ["Safety", "Stability and predictable routines", "Freedom from parental conflict",
          "Healthy relationships with both parents", "Medical care", "Consistent expectations between homes",
          "Meaningful family and community connections"],
    "3": ["Our child's immediate needs", "Medical priorities", "Daily routines", "Important relationships",
          "Communication expectations"],
    "4": ["More information needed", "Refer to mediation"],
    "5": ["Co-parenting application", "Keep messages", "Discuss the child", "Clearly identify", "Share important",
          "Avoid insults", "Pause a non-urgent", "Preserve emergency"],
    "6": "*",
    "7": ["Share report cards", "Permit both parents", "Avoid placing"],
    "8": "*",
    "9": ["Sports and extracurricular", "Religious or cultural", "Birthdays and celebrations",
          "Travel affecting"],
    "10": ["Bedtime and daily routines", "Medication", "Screen time", "Dietary or allergy needs", "Transportation safety"],
    "11": ["A scheduled co-parenting discussion", "Consultation with the child's provider", "Mediation"],
    "12": ["A co-parenting application", "Neutral exchange locations"],
    "14": ["In 90 days", "After a significant change"],
}
