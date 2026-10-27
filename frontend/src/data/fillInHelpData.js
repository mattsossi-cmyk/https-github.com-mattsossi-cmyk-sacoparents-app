// Ready-made answers for the fill-in helper on the Samples page. No AI; nothing is sent or saved.
const AGREEMENT_STEP_TOPICS = [
  {
    id: 'communication',
    label: 'Communication',
    questions: [
      {
        q: 'How do we agree on how we communicate?',
        a: 'Pick one main way to message (an app, email or text), a normal reply time for everyday things, and what counts as urgent. Write down anything you both want to avoid, like late-night messages or long arguments.',
      },
      {
        q: 'What makes a message less likely to start a fight?',
        a: 'Keep it Brief, Informative, Friendly and Firm: one topic, the facts, one clear question and a date for an answer. The Communication Builder can help you write one.',
      },
      {
        q: 'What if talking directly is not safe?',
        a: 'You do not have to talk directly. Choose written-only messages, a co-parenting app, or a professional in the middle. A safety plan or court order always comes first.',
      },
    ],
  },
  {
    id: 'transitions',
    label: 'Exchanges',
    questions: [
      {
        q: 'What should we agree on for exchanges?',
        a: 'Where and when they happen, who drives, who else may pick up the children, and what happens if someone is running late.',
      },
      {
        q: 'How do we make exchanges calmer for the children?',
        a: 'Have belongings ready, keep the handover short and friendly, and leave adult topics for another time. A comfort item that travels with a child can help.',
      },
      {
        q: 'What if exchanges are tense or unsafe?',
        a: 'Choose a neutral place like school or a public spot, use a trusted third person, or ask about supervised exchanges.',
      },
    ],
  },
  {
    id: 'decisions',
    label: 'Decisions',
    questions: [
      {
        q: 'Which decisions do we make together?',
        a: 'Usually the big ones: school, medical treatment, therapy, religion, and activities that touch both homes. Everyday choices usually belong to the parent whose time it is.',
      },
      {
        q: 'What if we cannot agree on a big decision?',
        a: 'Write down each view and what your child needs, get information from the school or doctor, try a temporary plan, and use mediation if you are still stuck.',
      },
      {
        q: 'Does a court order change this?',
        a: 'Yes. If a court order says who decides something, the court order controls.',
      },
    ],
  },
  {
    id: 'information',
    label: 'Sharing information',
    questions: [
      {
        q: 'What information should we share?',
        a: 'School notices and report cards, medical appointments and medication changes, counselor updates, activity schedules, and any travel that affects the children.',
      },
      {
        q: 'How quickly should we share it?',
        a: 'Agree on a time that works for both of you, for example the same day for health news and within two days for school news.',
      },
      {
        q: 'Can we each contact the school and doctors?',
        a: 'Usually yes. Sign any releases needed so both parents get the same information, unless a court order says otherwise.',
      },
    ],
  },
  {
    id: 'routines',
    label: 'Routines',
    questions: [
      {
        q: 'Do our homes have to be the same?',
        a: 'No. Aim to match the things that matter most to the children, such as bedtime, homework, medication and screens.',
      },
      {
        q: 'How do we choose what matters most?',
        a: 'Pick the two or three areas where differences upset the children most, and agree on those first.',
      },
      {
        q: 'What if our rules are different?',
        a: 'Tell the children calmly that different homes can have some different rules, and avoid criticizing the other home.',
      },
    ],
  },
  {
    id: 'differences',
    label: 'Working through differences',
    questions: [
      {
        q: 'How do we handle a disagreement?',
        a: 'Name the issue, share what you know, say what your child needs, offer a few options, then pick one or a temporary plan and write it down.',
      },
      {
        q: 'What does "Mark as agreed" do?',
        a: 'Either parent can mark an area as agreed, and it shows as agreed for both of you. Each parent can only undo their own mark. Add a short note that says exactly what you agreed.',
      },
      {
        q: 'What if we still cannot agree?',
        a: 'Leave it open. It is fine not to agree on everything at once; open areas can go to a mediator.',
      },
    ],
  },
  {
    id: 'school',
    label: 'School',
    questions: [
      {
        q: 'What should we agree on about school?',
        a: 'Sharing notices and report cards, going to conferences and IEP, 504 or ARD meetings, homework support and tutoring.',
      },
      {
        q: 'What if one of us wants tutoring or testing?',
        a: 'Write it as a proposal: what, how often, who drives and how the cost is split. Agree in writing before it starts.',
      },
    ],
  },
  {
    id: 'medical',
    label: 'Health care',
    questions: [
      {
        q: 'What should we agree on about health care?',
        a: 'Appointments, medication changes, insurance, emergencies and follow-up instructions, and how quickly you tell each other.',
      },
      {
        q: 'How do we handle medication between homes?',
        a: 'Use the same doses in both homes, send medication with the child, and tell each other about any change the same day.',
      },
    ],
  },
  {
    id: 'safety',
    label: 'Safety',
    questions: [
      {
        q: 'What if there is a safety concern?',
        a: 'A safety plan or court order always comes first. You never have to share confidential safety information with the other parent. If you are in danger call 911, or the National Domestic Violence Hotline at 1-800-799-7233.',
      },
      {
        q: 'Do we have to agree on supervision?',
        a: 'Agree on who may care for the children, and any rules about driving, water or being home alone. If you cannot agree, ask a professional.',
      },
    ],
  },
];

export const FILL_IN_TOPICS = [
  {
    id: 'app',
    label: 'This statement',
    questions: [
      {
        q: 'What goes in "Our Foundation Statement"?',
        a: 'A few sentences about what you want for your child and how you will parent to get there. For example: "We want our children to feel safe and loved in both homes, so we will keep the same routines and never put them in the middle."',
      },
      {
        q: 'How do I write my children\'s names?',
        a: 'Use initials and ages, for example E.S. (8), L.S. (5). Your statement can be shared with a mediator or your co-parent, and initials keep your children private.',
      },
      {
        q: 'What goes in "Child needs & priorities"?',
        a: 'The emotional, school and medical things each child needs right now. You can use the same ideas as the PDF: how each child is doing, what you have noticed, what helps them feel secure, and whether a school counselor or therapist would help.',
      },
      {
        q: 'What are "co-parenting principles & values"?',
        a: 'The ground rules you both want to follow, for example: keep messages short and respectful, never ask a child to carry messages, and agree in writing before signing a child up for something new.',
      },
      {
        q: 'What is a "personal commitment"?',
        a: 'One change you will make no matter what the other parent does, for example: "I will wait until I am calm before I reply" or "I will not speak badly about their other parent in front of them."',
      },
    ],
  },
  {
    id: 'start',
    label: 'Before you start',
    questions: [
      {
        q: 'Why should I use initials instead of names?',
        a: 'These pages often get shared with mediators, lawyers or counselors, and they can be photographed or forwarded. Initials (for example E.S.) keep your children private while still making it clear who each row is about. Use the same initials on every page.',
      },
      {
        q: 'Which one do I fill in first?',
        a: 'Start with the Foundation Statement. Each parent fills in their own, alone, in their own words. Then use both Foundation Statements to fill in the Commitment Agreement together, or with a mediator.',
      },
      {
        q: 'Do I have to fill in every box?',
        a: 'No. Leave a box empty, or write "To be decided", if you are not sure yet or have not agreed. It is better to leave something open than to guess.',
      },
      {
        q: 'Which PDF should I download?',
        a: 'Use the fill-in versions if you want to type on your phone or computer; both the Foundation Statement and the Commitment Agreement have one. Use the print versions if you would rather write by hand. The wording is the same.',
      },
      {
        q: 'Is this a legal document?',
        a: 'No. Both are planning documents. They do not replace a court order. Talk to a family-law attorney before you sign any custody or parenting-plan document.',
      },
    ],
  },
  {
    id: 'emotional',
    label: 'Emotional wellness',
    questions: [
      {
        q: 'How do I rate how my child is doing (1 to 5)?',
        a: 'Think about the last few weeks, not one bad day. 1 means really struggling, 2 having a hard time, 3 doing okay, 4 doing well and 5 thriving. There is no right answer; it is your honest view.',
      },
      {
        q: 'What should I write under "What I have noticed"?',
        a: 'Write things you have actually seen, not labels. For example: "worry before exchanges, trouble sleeping, asks which house is home" or "irritable, withdrawn, grades dropped since spring, up late on the phone".',
      },
      {
        q: 'What goes in "What helps them feel secure"?',
        a: 'The small things that calm your child. For example: the same routine in both homes, advance notice of changes, a comfort item that travels with them, one-on-one time, being outdoors, or being trusted with small decisions.',
      },
    ],
  },
  {
    id: 'therapy',
    label: 'Therapy & counselor',
    questions: [
      {
        q: 'What is the difference between a school counselor and a therapist?',
        a: 'A school counselor works at the school and usually offers short check-ins during the school day. A therapist is a licensed professional outside school who offers regular sessions. You can choose as-needed or regular counselor check-ins, and decide whether therapy should start now or only if the counselor or doctor recommends it.',
      },
      {
        q: 'What do I write under "When I would want therapy to start"?',
        a: 'The signs that would make you want extra help, for example: sleep or mood changes that last more than two weeks, grades dropping, a child asking to talk to someone, or a doctor or teacher recommending it.',
      },
      {
        q: 'How do both parents stay informed?',
        a: 'Tick the items you agree with: both parents sign the releases so each gets the same information, both can speak with the counselor or therapist, and both may go to intake and feedback meetings. Then write how many hours the parent who went has to share a short written update.',
      },
      {
        q: 'Why can\'t I ask my child what was said in a session?',
        a: 'Sessions only help if a child feels safe to talk. If a parent asks what was said, a child may stop talking or feel caught between homes. Ask the therapist for a general update instead.',
      },
      {
        q: 'What if my child is too young for a counselor?',
        a: 'Leave those rows blank, or write your plans for later, for example "revisit when A. starts school". You can still fill in how the two of you would choose a provider and share costs.',
      },
      {
        q: 'What if we disagree about therapy?',
        a: 'Write down what you each want, then add it to section 4 of the Commitment Agreement ("Areas Requiring Further Discussion"). A mediator or the child\'s doctor can help. If a court order says who can consent to counseling, the court order controls.',
      },
    ],
  },
  {
    id: 'classes',
    label: 'Classes & events',
    questions: [
      {
        q: 'Which classes and support groups should I list?',
        a: 'Any you have finished, are taking now, or would take: a co-parenting class, a parenting program for mothers or fathers, a parent support group, or counseling for yourself. Write when, how often, and what proof you can share, for example a certificate.',
      },
      {
        q: 'Do we have to take a class together?',
        a: 'No. Most classes are taken separately. Only tick "go to a class together" if it is safe and a professional recommends it.',
      },
      {
        q: 'Which events go in the events table?',
        a: 'Your children\'s extracurricular events: games, recitals, school plays, award nights, graduations and religious ceremonies. Write how often they happen and which parent goes: both, the parent whose time it is, or either.',
      },
      {
        q: 'How do we both go to an event without tension?',
        a: 'Sit apart if you need to, keep adult topics for another time, share dates as soon as you know them, and let your child greet the other parent without feeling guilty.',
      },
    ],
  },
  {
    id: 'growth',
    label: 'Paths to growth',
    questions: [
      {
        q: 'How do I pick strengths and "growing in" areas?',
        a: 'Strengths are what your child is good at or loves, for example kind, creative, curious, athletic, funny or a natural leader. "Growing in" means skills they are still building, for example confidence, managing big feelings, focus and organization, follow-through, or a school subject.',
      },
      {
        q: 'How do I write a 1, 2 and 5 year goal?',
        a: 'Picture your child at that age and write one short sentence you could check later. For example: 1 year, "sleeping through the night in both homes and reading at grade level"; 5 years, "starting high school confident and close to both of us". Keep each goal about your child, not about the other parent.',
      },
      {
        q: 'What goes in the Focus column?',
        a: 'One or two areas the goal is about: emotional health, school, friendships, talents, independence or family. It helps both parents see which goals belong together.',
      },
    ],
  },
  {
    id: 'activities',
    label: 'Activities',
    questions: [
      {
        q: 'How many activities should I write?',
        a: 'Many families set a limit, for example no more than three at a time, so there is still time for homework, rest and family. Write the number you think is right for your children.',
      },
      {
        q: 'What do I put under Status, Transportation and Costs?',
        a: 'Status: continue, begin (and when), or stop. Transportation: which parent drives, or "parent whose time it is". Costs: how you would split it, for example 50 / 50 or 60 / 40.',
      },
      {
        q: 'What if an activity falls on both parents\' time?',
        a: 'Both documents suggest written agreement before signing a child up for something that falls on both parents\' time, so neither parent is surprised.',
      },
    ],
  },
  {
    id: 'phones',
    label: 'Phones & social media',
    questions: [
      {
        q: 'What age should my child get a smartphone or social media?',
        a: 'There is no single right age. Write what you think is right for each child, and why. The goal is the same rules in both homes, so it helps to agree on parental controls too.',
      },
      {
        q: 'What should I write for "Devices put away"?',
        a: 'When devices go away in both homes, for example overnight (charged outside the bedroom), at meals and during homework.',
      },
      {
        q: 'What kind of concerns can I list?',
        a: 'Things like late-night phone use affecting sleep or grades, inappropriate content or messages from strangers, a child being used to pass messages between homes, or location sharing used to keep track of the other home instead of for the child\'s safety.',
      },
    ],
  },
  {
    id: 'agreement',
    label: 'The agreement',
    questions: [
      {
        q: 'What is new in Edition 2 of the agreement?',
        a: 'Sections 15 to 21, the Child Wellness & Growth Provisions: emotional wellness, school counseling, therapy, individual paths to growth, sports and group activities, phones and social media, and protecting your children\'s feelings. The signature page is now section 22.',
      },
      {
        q: 'How do I fill in the blanks inside a sentence?',
        a: 'Type or write just the missing part, for example a number of hours or a percentage. If you have not agreed yet, leave it empty or write "To be decided" and add the topic to section 4.',
      },
      {
        q: 'What if there is a safety concern?',
        a: 'Section 12 explains that a safety plan or court order always comes first, and you never have to share confidential safety information with the other parent. If you are in danger call 911, or the National Domestic Violence Hotline at 1-800-799-7233.',
      },
    ],
  },
  ...AGREEMENT_STEP_TOPICS,
];

// Court-Ordered "Areas of Difference" rows: area names come from the assessments, so match on keywords.
const AREA_TOPICS = [
  [/communicat/i, 'communication'],
  [/pick-up|drop-off|transition|exchange/i, 'transitions'],
  [/educat|school|learning/i, 'school'],
  [/medical|health/i, 'medical'],
  [/routine|consistency|household/i, 'routines'],
  [/therapy|counsel/i, 'therapy'],
  [/emotional|behavio|mental/i, 'emotional'],
  [/safety|supervision/i, 'safety'],
  [/social|community/i, 'activities'],
  [/long-term|success|focus on my child/i, 'growth'],
];
export const topicForArea = (area = '') => (AREA_TOPICS.find(([re]) => re.test(area)) || [null, 'differences'])[1];

// Parallel Parenting Option Builder step key -> helper topic.
export const PP_STEP_TOPICS = {
  communication: 'communication',
  parenting_time: 'transitions',
  decisions: 'decisions',
  information: 'information',
  households: 'routines',
  changes: 'differences',
};
