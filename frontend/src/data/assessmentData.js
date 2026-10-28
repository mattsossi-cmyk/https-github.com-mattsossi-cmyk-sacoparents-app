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
 * Medical, Educational and Mental Health are on the court-ordered path only (portal/childNeeds), not here.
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
        grow: 'Stress is high right now. Small steps help: rest, routines, and time for yourself. Talking with a counselor can make a real difference. If you are struggling, call or text 988 any time.',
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
      { text: 'I take time to look after my own emotional health.', area: 'support' },
      { text: 'I can set aside my feelings about the other parent to focus on my child.', area: 'focus' },
      { text: 'I talk with my child about the changes in a way that fits their age.', area: 'focus' },
      { text: 'I keep adult conflict away from my child.', area: 'focus' },
      { text: 'I feel hopeful about the next year for my child.', area: 'hope' },
      { text: 'I can picture a workable routine across two homes.', area: 'hope' },
    ],
  },

  'parallel-parenting': {
    title: 'Parallel Parenting',
    minutes: 9,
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
      { text: 'My child is kept out of adult conflict, with no messages carried through them.', area: 'boundaries' },
    ],
  },

  coparenting: {
    title: 'Co-Parenting',
    minutes: 10,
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
      { text: 'Both homes have the doctor, medicine and school details they need.', area: 'consistency', scale: 'yes' },
      { text: 'We back each other up in front of the children.', area: 'respect' },
      { text: 'We speak respectfully about each other to the children.', area: 'respect' },
      { text: 'Disagreements stay between the adults.', area: 'respect' },
      { text: 'We can agree on big decisions, or find a compromise.', area: 'decisions' },
      { text: 'We can be flexible when schedules change.', area: 'decisions' },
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
