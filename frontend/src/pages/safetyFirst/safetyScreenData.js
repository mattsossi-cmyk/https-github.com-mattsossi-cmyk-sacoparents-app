// Family Violence & Communication Safety Screen, scored on the parent's own screen.
// Questions, levels and wording match the screen SA CoParents used before (backend safety_assessment_routes.py).
// Nothing here is saved or sent anywhere.

export const SECTION_1 = [
  { id: 's1_q1', text: 'Threatened to hurt or kill you, the children, themselves, or someone you love?', high: true },
  { id: 's1_q2', text: 'Physically hurt you, blocked you from leaving, restrained you, choked or strangled you, or damaged property?', high: true },
  { id: 's1_q3', text: 'Used parenting communication to intimidate, harass, monitor, or control you?', high: false },
  { id: 's1_q4', text: 'Shown up unexpectedly at your home, work, school, or exchanges — or stalked or followed you?', high: true },
  { id: 's1_q5', text: 'Threatened to take the children, withhold them, or use court to punish you?', high: true },
  { id: 's1_q6', text: 'Controlled money, transportation, phone access, accounts, passwords, or location tracking?', high: false },
  { id: 's1_q7', text: 'Used insults, humiliation, interrogation, or repeated messaging to wear you down?', high: false },
  { id: 's1_q8', text: 'Made you afraid to disagree, set boundaries, or say no?', high: false },
  { id: 's1_q9', text: 'Involved the children in threats, pressure, spying, or message-carrying?', high: false },
  { id: 's1_q10', text: 'Violated a protective order, court order, or agreed safety boundary?', high: true },
  { id: 's1_q11', text: 'Has the physical violence increased in frequency or severity over the last year?', high: true },
  { id: 's1_q12', text: 'Owns or has access to a gun, or has threatened you with any weapon?', high: true },
  { id: 's1_q13', text: 'Ever tried to choke or strangle you, or cut off your breathing?', high: true },
  { id: 's1_q14', text: 'Ever forced you into sexual activity when you did not want to?', high: true },
  { id: 's1_q15', text: 'Ever threatened or attempted suicide, or said “if I can’t have you no one will”?', high: true },
  { id: 's1_q16', text: 'Uses alcohol or drugs (including stimulants) daily or in a way that changes their behaviour?', high: true },
  { id: 's1_q17', text: 'Is intensely jealous, or controls most of your daily activities?', high: true },
  { id: 's1_q18', text: 'Is currently unemployed or was recently fired, and appears despondent or hopeless?', high: true },
  { id: 's1_q19', text: 'Has the other parent choked, strangled, or restricted your breathing on more than one occasion — even briefly? (Any strangulation is a well-established predictor of severe harm.)', high: true },
  { id: 's1_q20', text: 'Does the other parent own, keep at home, or have easy access to firearms — regardless of whether they have threatened you with one?', high: true },
  { id: 's1_q21', text: 'Have you been pressured, manipulated, or coerced into sexual activity you did not want, without physical force being used?', high: true },
  { id: 's1_q22', text: 'Have you found (or reasonably suspect) tracking apps, spyware, hidden cameras, GPS trackers, or account impersonation used to monitor your movements or communications?', high: true },
  { id: 's1_q23', text: 'Has the other parent deliberately sabotaged your income, run up debt in your name, hidden marital assets, or interfered with your employment, education, or benefits access?', high: true },
  { id: 's1_q24', text: 'Has the other parent been under the influence of alcohol or drugs during any of the violent, threatening, or coercive incidents you have experienced?', high: true },
  { id: 's1_q25', text: 'Has the other parent specifically threatened to kill you, the children, or someone else — separate from any other threats they may have made?', high: true },
  { id: 's1_q26', text: 'Has the other parent specifically threatened to kill themselves — particularly in connection with you leaving, ending the relationship, or the children being separated from them?', high: true },
  { id: 's1_q27', text: 'Is there currently a protective order, restraining order, or intervention order in force involving you and the other parent?', high: false },
  { id: 's1_q28', text: 'Have you ever been advised by police, a domestic-violence service, a lawyer, or a court to seek a protective order — whether or not you followed through?', high: false },
];

export const SECTION_2 = [
  { id: 's2_q1', text: 'Can you respond without fear of retaliation?' },
  { id: 's2_q2', text: 'Can you say “no” without escalation?' },
  { id: 's2_q3', text: 'Can communication remain child-focused?' },
  { id: 's2_q4', text: 'Can written communication occur without harassment?' },
  { id: 's2_q5', text: 'Can exchanges occur without intimidation?' },
  { id: 's2_q6', text: 'Can both parents follow limits on time, topic, and tone?' },
  { id: 's2_q7', text: 'Can problems be discussed without threats?' },
  { id: 's2_q8', text: 'Would a neutral third party reduce conflict?' },
];

const COERCIVE = new Set(['s1_q3', 's1_q6', 's1_q7', 's1_q8', 's1_q9']);

export const PATHWAYS = {
  1: {
    title: 'No Direct Communication Recommended',
    headline: 'A safety-focused communication plan is recommended.',
    tone: 'danger',
    summary:
      'Your responses suggest that direct co-parenting communication may not be appropriate at this time. A safety-focused communication plan is recommended. This may include limited or no direct contact, use of attorneys or court-approved channels, neutral exchange locations, and safety planning before any parenting exchange.',
    recommendations: [
      'Communication only through attorneys, court-approved platforms, parenting facilitator, or supervised channel',
      'No phone calls or in-person discussions',
      'Neutral or supervised exchanges',
      'Emergency-only communication protocol',
      'Safety plan before any parenting exchange',
      'Review by attorney, advocate, court professional, or trained family violence provider',
    ],
  },
  2: {
    title: 'Structured Written Communication Only',
    headline: 'Communication should be structured and limited to written, child-focused topics.',
    tone: 'warning',
    summary:
      'Your responses suggest that communication should be structured and limited to written, child-focused topics. Direct calls, emotional discussions, or unstructured exchanges may increase conflict. A written communication plan can help reduce escalation and protect the child from being placed in the middle.',
    recommendations: [
      'App-based written communication only',
      'BIFF format: brief, informative, focused, firm',
      'One issue per message',
      'Child-related topics only',
      'No emotional history, blame, insults, interrogation, or threats',
      'Response window of 24–48 hours unless urgent',
      'Written record maintained',
      'Clear boundaries around tone, timing, and topic',
    ],
  },
  3: {
    title: 'Assisted Problem-Solving',
    headline: 'Assisted communication may be appropriate.',
    tone: 'info',
    summary:
      'Your responses suggest that assisted communication may be appropriate. A structured process can help each parent focus on the child’s needs, reduce blame, and create practical options for parenting decisions.',
    recommendations: [
      'Use a problem-solving worksheet',
      'Identify the child’s need',
      'Each parent states concerns',
      'Each parent offers options',
      'Compare options by safety, stability, and child impact',
      'Create a written agreement',
      'Consider mediator, parenting facilitator, therapist, or neutral support',
    ],
  },
  4: {
    title: 'Cooperative Co-Parenting Communication',
    headline: 'Cooperative co-parenting communication may be appropriate.',
    tone: 'ok',
    summary:
      'Your responses suggest that cooperative co-parenting communication may be appropriate. Continued use of child-focused communication, shared goals, and written agreements can help maintain stability for the child.',
    recommendations: [
      'Direct app communication',
      'Shared child-focused goals',
      'Parenting agreements',
      'Mediation preparation',
      'Child-centered planning',
      'Respectful problem-solving',
    ],
  },
};

// Same rules as before: any high-concern "yes" -> 1; any coercive "yes" or 4+ yes -> 2; 3+ section 2 concerns -> 3; else 4.
// "I'd rather not answer" never counts.
export function scoreScreen(s1, s2) {
  const yes = (v) => v === 'yes';
  const highHits = SECTION_1.filter((q) => q.high && yes(s1[q.id])).length;
  const coerciveHits = SECTION_1.filter((q) => COERCIVE.has(q.id) && yes(s1[q.id])).length;
  const yesCount = SECTION_1.filter((q) => yes(s1[q.id])).length;
  const s2Concerns = SECTION_2.filter((q) => (q.id === 's2_q8' ? yes(s2[q.id]) : s2[q.id] === 'no')).length;
  let level = 4;
  if (highHits) level = 1;
  else if (coerciveHits || yesCount >= 4) level = 2;
  else if (s2Concerns >= 3) level = 3;
  return { level, ...PATHWAYS[level] };
}
