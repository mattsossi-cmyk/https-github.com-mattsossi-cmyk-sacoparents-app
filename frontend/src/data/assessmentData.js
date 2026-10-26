/**
 * assessmentData.js — SA CoParents assessment questions
 * Put in: frontend/src/data/assessmentData.js
 *
 * EDIT QUESTIONS HERE. No code changes needed.
 *
 * Each assessment has:
 *   areas      – what the results are grouped by. Each area has a "strong" message,
 *                a "grow" tip, and an optional link to a helpful next step.
 *   questions  – short statements answered on a scale. Every question belongs to one area.
 *                rev: true  → agreeing is a concern (e.g. "I feel overwhelmed"), so it's scored in reverse.
 *                scale      → 'freq' (Rarely / Sometimes / Often) or 'yes' (Not yet / Partly / Yes)
 *                skip       → extra "Not sure" or "Doesn't apply" choice that isn't scored
 *
 * There are deliberately NO typing boxes: parents tap answers only, so no names,
 * places or health details can be entered.
 * Safety First is separate (pages/safetyFirst/SafetyFirstCheckin.jsx), because it is a safety screening.
 */

export const SCALES = {
  freq: ['Rarely', 'Sometimes', 'Often'],
  yes: ['Not yet', 'Partly', 'Yes'],
};

// Links used in results.
const LINKS = {
  builder: { label: 'Open the Communication Builder', href: '/communication-builder' },
  parallel: { label: 'Read about Parallel Parenting', href: '/self-journey/parallel-parenting' },
  coparenting: { label: 'Read about Co-Parenting', href: '/self-journey/coparenting' },
  safety: { label: 'Take the Family check-in', href: '/safety-first' },
  foundation: { label: 'Create a Foundation Statement', href: '/dashboard?open=foundation' },
  help: { label: 'Find help and resources', href: '/help' },
  psych: { label: 'Read about emotional well-being', href: '/self-journey/psychological' },
};

export const ASSESSMENTS = {
  'self-assessment': {
    title: 'Self Assessment',
    minutes: 10,
    intro: 'A private check-in on how you are doing, so you can take care of yourself and your child.',
    areas: {
      stress: {
        name: 'Managing stress',
        strong: 'You are finding ways to manage the stress of this change.',
        grow: 'Stress is high right now. Small steps help: rest, routines, and time for yourself. Talking with a counselor can make a real difference.',
        link: LINKS.help,
      },
      support: {
        name: 'Your support',
        strong: 'You have people and resources to lean on.',
        grow: 'You may be carrying a lot alone. A support group, friend, faith community or counselor can help.',
        link: LINKS.help,
      },
      focus: {
        name: 'Keeping the focus on your child',
        strong: 'You are keeping your child at the center and protecting them from adult conflict.',
        grow: 'It is hard to set adult feelings aside. Short, child-focused messages can help.',
        link: LINKS.builder,
      },
      hope: {
        name: 'Looking ahead',
        strong: 'You can picture a workable future for your child.',
        grow: 'The future may feel uncertain. Writing down your hopes for your child can help you plan.',
        link: LINKS.foundation,
      },
    },
    questions: [
      { text: 'I feel overwhelmed by the separation.', area: 'stress', rev: true },
      { text: 'I get enough sleep and rest.', area: 'stress' },
      { text: 'I have people I can lean on.', area: 'support' },
      { text: 'I know where to find help if I need it.', area: 'support', scale: 'yes' },
      { text: 'I can set aside my feelings about the other parent to focus on my child.', area: 'focus' },
      { text: 'I talk with my child about the changes in a way that fits their age.', area: 'focus' },
      { text: 'I keep adult conflict away from my child.', area: 'focus' },
      { text: 'I feel hopeful about the next year for my child.', area: 'hope' },
      { text: 'I can picture a workable routine across two homes.', area: 'hope' },
    ],
  },

  'parallel-parenting': {
    title: 'Parallel Parenting',
    minutes: 12,
    intro: 'See how ready you are for a calm, low-contact approach, and what would help.',
    areas: {
      calm: {
        name: 'Feeling calm and safe',
        strong: 'Contact with the other parent feels manageable.',
        grow: 'Contact feels tense or unsafe. Parallel parenting keeps contact low, and the Family check-in can help you think about safety.',
        link: LINKS.safety,
      },
      structure: {
        name: 'Clear structure',
        strong: 'Your schedule and plans are clear, which reduces conflict.',
        grow: 'A detailed written schedule (days, times, places, holidays) leaves less to argue about.',
        link: LINKS.foundation,
      },
      messages: {
        name: 'Low-conflict messages',
        strong: 'You keep communication short and about the children.',
        grow: 'Short, written, child-focused messages (BIFF) help keep things calm.',
        link: LINKS.builder,
      },
      boundaries: {
        name: 'Boundaries',
        strong: 'You respect each home’s space and avoid getting pulled into arguments.',
        grow: 'Letting each home run its own way, and not answering provocations, protects your peace.',
        link: LINKS.parallel,
      },
    },
    questions: [
      { text: 'Talking with the other parent leaves me feeling tense or unsafe.', area: 'calm', rev: true },
      { text: 'Our child exchanges go smoothly.', area: 'calm' },
      { text: 'We have a written schedule with days, times and places.', area: 'structure', scale: 'yes' },
      { text: 'Holidays and school breaks are planned ahead.', area: 'structure', scale: 'yes' },
      { text: 'I keep messages short and about the children only.', area: 'messages' },
      { text: 'I use written messages or a co-parenting app instead of calls.', area: 'messages' },
      { text: 'I let the other parent run their home their way during their time.', area: 'boundaries' },
      { text: 'I can stop myself from responding to provocations.', area: 'boundaries' },
    ],
  },

  coparenting: {
    title: 'Co-Parenting',
    minutes: 12,
    intro: 'See where working together is going well, and where it could be easier.',
    areas: {
      talk: {
        name: 'Communication',
        strong: 'You can share information and talk about the children calmly.',
        grow: 'Communication is hard right now. If talks often turn into conflict, parallel parenting may fit better for now.',
        link: LINKS.parallel,
      },
      consistency: {
        name: 'Consistency between homes',
        strong: 'Your child has similar routines and rules in both homes.',
        grow: 'Agreeing on a few shared basics (bedtime, homework, screens) helps children feel secure.',
        link: LINKS.foundation,
      },
      respect: {
        name: 'Respect',
        strong: 'You speak and act respectfully toward each other in front of your child.',
        grow: 'Keeping disagreements between the adults protects your child. Calm, written messages can help.',
        link: LINKS.builder,
      },
      decisions: {
        name: 'Making decisions together',
        strong: 'You can reach agreements and stay flexible.',
        grow: 'Big decisions are hard to agree on. A mediator can help you find middle ground.',
        link: LINKS.help,
      },
    },
    questions: [
      { text: 'We can discuss the children calmly.', area: 'talk' },
      { text: 'We share school and medical updates with each other.', area: 'talk' },
      { text: 'Bedtimes and rules are similar in both homes.', area: 'consistency' },
      { text: 'We back each other up in front of the children.', area: 'respect' },
      { text: 'We speak respectfully about each other to the children.', area: 'respect' },
      { text: 'Disagreements stay between the adults.', area: 'respect' },
      { text: 'We can agree on big decisions, or find a compromise.', area: 'decisions' },
      { text: 'We can be flexible when schedules change.', area: 'decisions' },
    ],
  },

  medical: {
    title: 'Medical',
    minutes: 8,
    intro: 'How well your child’s health care is coordinated between two homes. This is about planning, not your child’s health details.',
    areas: {
      info: {
        name: 'Shared health information',
        strong: 'Both homes have the key health information they need.',
        grow: 'Make sure both homes have the doctors’ names, insurance details and allergy information.',
      },
      appointments: {
        name: 'Appointments',
        strong: 'Appointments are kept up to date and both parents stay informed.',
        grow: 'Agree on how appointment dates and results are shared, for example by a short message after each visit.',
        link: LINKS.builder,
      },
      care: {
        name: 'Daily care and medicines',
        strong: 'Medicines and care routines move smoothly between homes.',
        grow: 'A simple checklist for medicines and care routines that travels with your child can help.',
      },
      emergency: {
        name: 'Emergencies',
        strong: 'Both homes are ready if something urgent happens.',
        grow: 'Agree on what each home does in an emergency and how the other parent is told.',
      },
    },
    questions: [
      { text: 'Both homes know who our child’s doctors and dentist are.', area: 'info', scale: 'yes' },
      { text: 'Both homes have the health insurance information.', area: 'info', scale: 'yes' },
      { text: 'Both parents hear about upcoming appointments.', area: 'appointments' },
      { text: 'Checkups and vaccinations are up to date.', area: 'appointments', scale: 'yes', skip: 'Not sure' },
      { text: 'Medicines and care instructions travel with our child.', area: 'care', skip: 'Doesn’t apply' },
      { text: 'Both homes follow the same care routine for any special health needs.', area: 'care', skip: 'Doesn’t apply' },
      { text: 'Both homes know what to do in a medical emergency.', area: 'emergency', scale: 'yes' },
    ],
  },

  educational: {
    title: 'Educational',
    minutes: 8,
    intro: 'How well school and learning are supported from both homes.',
    areas: {
      school: {
        name: 'Staying informed',
        strong: 'Both parents stay connected with school.',
        grow: 'Ask the school to add both parents to messages, report cards and conference invitations.',
      },
      routines: {
        name: 'Routines between homes',
        strong: 'Homework, supplies and school mornings work in both homes.',
        grow: 'Agreeing on a homework routine and a bag that travels between homes reduces stress for your child.',
        link: LINKS.foundation,
      },
      support: {
        name: 'Learning support',
        strong: 'You know how your child is doing and how to support them.',
        grow: 'Check in with your child’s teacher. If there is an IEP or 504 plan, both parents can usually be included.',
      },
    },
    questions: [
      { text: 'Both parents get school messages and report cards.', area: 'school', scale: 'yes' },
      { text: 'Both parents are welcome at conferences and school events.', area: 'school', scale: 'yes' },
      { text: 'Homework routines are similar in both homes.', area: 'routines' },
      { text: 'Schoolwork and supplies move smoothly between homes.', area: 'routines' },
      { text: 'Our child gets to school on time from both homes.', area: 'routines' },
      { text: 'I know how my child is doing in school right now.', area: 'support', scale: 'yes' },
      { text: 'If my child has an IEP or 504 plan, both parents are included.', area: 'support', scale: 'yes', skip: 'Doesn’t apply' },
    ],
  },

  psychological: {
    title: 'Mental Health',
    minutes: 10,
    intro: 'A general look at how your child is adjusting, and how you are caring for yourself. This is not a diagnosis.',
    notice: 'If you are worried about your child’s safety or mental health, contact their doctor or a counselor. In a crisis, call or text 988.',
    areas: {
      adjusting: {
        name: 'Your child’s day-to-day',
        strong: 'Your child seems settled in their routines.',
        grow: 'Changes in sleep or routine are common after a separation. Predictable routines help. If it lasts, talk with your child’s doctor.',
        link: LINKS.psych,
      },
      connection: {
        name: 'Connection',
        strong: 'Your child feels free to share feelings and to love both parents.',
        grow: 'Let your child know it is okay to love both parents and to talk about their feelings with you.',
        link: LINKS.psych,
      },
      protection: {
        name: 'Protection from conflict',
        strong: 'Your child is kept out of adult conflict.',
        grow: 'Children do best when they are shielded from adult disagreements. Calm, written communication helps.',
        link: LINKS.builder,
      },
      selfcare: {
        name: 'Caring for yourself',
        strong: 'You are looking after your own emotional health.',
        grow: 'Your well-being affects your child. A counselor or support group can help, and 988 is there any time.',
        link: LINKS.help,
      },
    },
    questions: [
      { text: 'My child seems settled in their routines.', area: 'adjusting' },
      { text: 'My child sleeps reasonably well.', area: 'adjusting' },
      { text: 'My child talks to me about their feelings.', area: 'connection' },
      { text: 'My child seems free to enjoy time with both parents.', area: 'connection' },
      { text: 'My child is kept out of adult conflict.', area: 'protection' },
      { text: 'My child has trusted adults to talk to besides parents.', area: 'connection' },
      { text: 'I take care of my own emotional health.', area: 'selfcare' },
      { text: 'I know where to find a counselor if one is needed.', area: 'selfcare', scale: 'yes' },
    ],
  },
};

// Scores each area 0–2 and sorts into strengths / on your way / to work on.
export function scoreAssessment(assessment, answers) {
  const totals = {};
  assessment.questions.forEach((q, i) => {
    const a = answers[i];
    if (typeof a !== 'number') return; // skipped / "Not sure"
    const v = q.rev ? 2 - a : a;
    totals[q.area] = totals[q.area] || { sum: 0, n: 0 };
    totals[q.area].sum += v;
    totals[q.area].n += 1;
  });
  const result = { strengths: [], middle: [], grow: [] };
  Object.entries(assessment.areas).forEach(([id, area]) => {
    const t = totals[id];
    if (!t) return;
    const avg = t.sum / t.n;
    const row = { id, ...area, avg: Math.round(avg * 100) / 100 };
    if (avg >= 1.5) result.strengths.push(row);
    else if (avg < 1) result.grow.push(row);
    else result.middle.push(row);
  });
  result.grow.sort((a, b) => a.avg - b.avg);
  return result;
}
