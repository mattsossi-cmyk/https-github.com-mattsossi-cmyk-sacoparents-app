// Short Self Journey versions (about 2 min each). Ids and choices come from the full forms where they exist;
// the full Medical, Educational and Mental Health forms stay in the Court Ordered Path.
export const SHORT_NEEDS = {
  "Educational needs": [
    { id: "edu_grade", label: "Current grade level", options: ["Kindergarten / Early Years", "Elementary (1st - 5th)", "Middle School (6th - 8th)", "High School (9th - 12th)"] },
    { id: "edu_iep", label: "IEP, ARD, 504 plan or learning accommodations", options: ["No special accommodations needed", "Active IEP or 504 plan in place", "Formal evaluation requested/needed"] },
    { id: "edu_communication", label: "How school updates reach both homes", options: ["Both parents have active portal accounts", "One parent forwards school updates", "Need equal portal access established"] },
    { id: "edu_goal", label: "One homework or school goal across both homes", text: true },
  ],
  "Medical needs": [
    { id: "med_ongoing", label: "Ongoing care or daily medication", options: ["Yes, ongoing care or medication", "Occasional care only", "Not right now"] },
    { id: "med_insurance", label: "Medical insurance & costs", options: ["Both parents agree & share costs", "Needs clarification/discussion", "Currently disputed"] },
    { id: "med_goal", label: "Main health goal for both parents", text: true },
  ],
  "Emotional & psychological needs": [
    { id: "psych_transitions", label: "How your child handles moving between homes", options: ["Transitions are smooth and low-stress", "Child reports anxiety or mood shifts", "High tension during transitions"] },
    { id: "psych_therapy", label: "Counseling or child therapy", options: ["Currently attending therapy", "Therapy recommended / evaluating providers", "Not currently needed"] },
    { id: "psych_goal", label: "One goal for your child's emotional safety", text: true },
  ],
  "Developmental & special needs": [
    { id: "dev_supports", label: "Supports that need to stay the same in both homes", options: ["Speech, OT or PT therapy", "Daily routines & visual schedules", "Milestone tracking", "Equipment or aids", "Not sure yet"], multi: true },
    { id: "dev_updates", label: "How therapy and school updates are shared", options: ["Both parents attend or get updates", "One parent passes on updates", "We need a plan for this"] },
    { id: "dev_goal", label: "One support both homes can keep consistent", text: true },
  ],
};
