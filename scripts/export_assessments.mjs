// Exports every home-page assessment's wording (intro, questions, answers, branching, scoring, results) to Markdown.
// Usage: node scripts/export_assessments.mjs <out_dir>
import fs from 'fs';
import path from 'path';

const SRC = '/app/frontend/src';
const out = process.argv[2];
fs.mkdirSync(out, { recursive: true });
const tmp = fs.mkdtempSync('/tmp/assess-');
const load = async (rel) => {
  const dest = path.join(tmp, path.basename(rel).replace(/\.js$/, '.mjs'));
  fs.copyFileSync(path.join(SRC, rel), dest);
  return import(dest);
};
const { ASSESSMENTS, SCALES } = await load('data/assessmentData.js');
const safety = await load('pages/safetyFirst/safetyScreenData.js');
const safetySrc = fs.readFileSync(path.join(SRC, 'pages/safetyFirst/safetyScreenData.js'), 'utf8');
const COERCIVE = new Set([...safetySrc.match(/const COERCIVE = new Set\(\[([^\]]*)\]/)[1].matchAll(/'([^']+)'/g)].map((m) => m[1]));
const ORDER = ['self-assessment', 'coparenting', 'parallel-parenting', 'medical', 'educational', 'psychological'];
const today = new Date().toISOString().slice(0, 10);

const SHARED_INTRO = `**Privacy box (every assessment):** "🔒 Private. Just tap the answer that fits best. There are no right or wrong answers. Your answers are not saved on SA CoParents and are never shown to the other parent."

**Help bar (top of every screen):** "In danger? Call 911 · DV 1-800-799-7233 · Text START to 88788 · 988"`;

const SHARED_RESULTS = `## Results screen (same wording for every assessment)
- Heading: "Your {title} results"
- Under it: "These show where things are going well and where small steps could help. They are not a grade or a diagnosis."
- The assessment's notice (if it has one) is shown again here.
- Three groups, each listing areas with their text from the "Results text by area" section:
  - **What's going well** — areas averaging 1.5 or more; shows the area's "going well" text. If none: "Keep going. Every step counts."
  - **On your way** — areas averaging at least 1 but under 1.5; shows the area's "tip" text and its link.
  - **Areas to work on** — areas averaging under 1, lowest first; shows the area's "tip" text and its link.
- If every question was skipped: "You skipped every question, so there are no results to show."
- **Suggested next step:** the link of the first "Areas to work on" area (then "On your way") that has a link; each link is shown only once on the page.
- "✓ Back to my Self Journey"
- **Share with SACOparentsAlign? (optional):** "You can send these results to SACOparentsAlign to help with alignment. They are never sent to the other parent." If no Align address is set up, results download as "assessment-results.json" to upload on Align ("On a shared device? Delete the file from Downloads after uploading.").
- **Print for mediation:** "A clean summary to bring with you. Choose “Save as PDF” in the print screen to keep a copy on your phone." Option: "Also print every question and my answer" — "Your answers are personal. Only include them if you want the mediator to see them." Button: "Print my summary".
- "Retake" clears the answers and starts again.`;

const scaleLine = (q) => {
  const labels = SCALES[q.scale || 'freq'];
  const pts = labels.map((l, v) => `${l} = ${q.rev ? 2 - v : v}`).join(', ');
  return `${labels.join(' / ')}${q.skip ? ` / ${q.skip} (not scored)` : ''} — points: ${pts}${q.rev ? ' (reverse-scored: agreeing is a concern)' : ''}`;
};

function generic(id, n) {
  const a = ASSESSMENTS[id];
  const L = [];
  L.push(`# ${a.title}`, '', `Exported ${today} from the SA CoParents app (frontend/src/data/assessmentData.js). Route: /assessment/${id}`, '');
  L.push('## Intro screen', `- Top line: "📝 Assessment · about ${a.minutes} min · ${a.questions.length} questions"`, `- Title: "${a.title}"`, `- Intro text: "${a.intro}"`);
  if (a.notice) L.push(`- Notice (shown on the intro and again on results): "${a.notice}"`);
  L.push('- Button: "Start →"; link back to this topic\'s Self Journey page', '', SHARED_INTRO, '');
  L.push('## Questions', `Every parent sees all ${a.questions.length} questions, one per screen, in this order. Answers are tap-only (no typing).`, '');
  a.questions.forEach((q, i) => {
    L.push(`${i + 1}. **${q.text}**`, `   - Area: ${a.areas[q.area].name}`, `   - Answers: ${scaleLine(q)}`);
  });
  L.push('', '## Branching', '- None between questions: no answer hides or adds another question.',
    '- Tapping an answer moves on after a short pause; "‹ Back" and "Next ›" are always available ("See my results ›" on the last one).',
    '- An extra "Not sure" / "Doesn\'t apply" choice (where listed) is not scored.', '');
  L.push('## Scoring', '- Each answered question scores 0, 1 or 2 (see points above). Reverse-scored questions flip the points.',
    '- Each area\'s score is the average of its answered questions. Skipped questions don\'t count; an area with no answered questions is left out.',
    '- Average 1.5 or more → "What\'s going well"; 1 to under 1.5 → "On your way"; under 1 → "Areas to work on" (lowest first).',
    '- Nothing is saved or sent: scoring happens on the parent\'s screen.', '');
  L.push('## Results text by area');
  Object.entries(a.areas).forEach(([aid, ar]) => {
    const qs = a.questions.map((q, i) => (q.area === aid ? i + 1 : null)).filter(Boolean);
    L.push(`### ${ar.name}`, `- Questions: ${qs.join(', ') || 'none'}`, `- Going well text: "${ar.strong}"`, `- Tip text (on your way / to work on): "${ar.grow}"`);
    if (ar.link) L.push(`- Link: "${ar.link.label}" → ${ar.link.href}`);
    L.push('');
  });
  L.push(SHARED_RESULTS, '');
  return [`${String(n).padStart(2, '0')}-${id}.md`, L.join('\n')];
}

function safetyFirst(n) {
  const L = [];
  const qs = (list, key) => list.forEach((q, i) => {
    const tags = [q.high && 'HIGH CONCERN (a "Yes" opens the safety pop-up)', COERCIVE.has(q.id) && 'coercive-control item'].filter(Boolean);
    L.push(`${i + 1}. **${q.text}** (${q.id})${tags.length ? `\n   - ${tags.join('; ')}` : ''}`);
  });
  L.push('# Safety First check-in (Family Violence & Communication Safety Screen)', '',
    `Exported ${today} from the SA CoParents app (frontend/src/pages/safetyFirst/). Route: /safety-first`, '');
  L.push('## Intro screen',
    '- Limits of privacy note: "Limits of privacy: In Texas, anyone who believes a child is being abused or neglected must report it, and professionals must report within 48 hours. If SA CoParents staff or a professional learns of suspected abuse or neglect, they may have to report it. Texas Abuse Hotline: 1-800-252-5400 or txabusehotline.org. In an emergency, call 911." (with a Listen button)',
    '- Title: "Safety First check-in"',
    `- Text: "A private Family Violence & Communication Safety Screen: ${safety.SECTION_1.length + safety.SECTION_2.length} questions, about 10 minutes. It helps you see what kind of contact with the other parent may be safe right now."`,
    '- Privacy box: "Your answers stay on your own screen. They are never saved, shown to anyone else, or sent anywhere, and they disappear when you leave or refresh this page or use Quick Exit. If someone checks your phone or computer, consider using a device they can\'t see."',
    '- Button: "Start the check-in →"', '- Help bar: "In danger? Call 911 · DV 1-800-799-7233 · Text START to 88788 · 988"', '');
  L.push('## Answers (every question)', '"Yes" / "No" / "I\'d rather not answer". "I\'d rather not answer" never counts toward the result.', '');
  L.push('## Section 1 of 2: Has the other parent ever…', 'Subtitle: "Answer for any time in your relationship."', '');
  qs(safety.SECTION_1);
  L.push('', '## Section 2 of 2: Communicating with the other parent', 'Subtitle: "Think about how things are right now."', '');
  qs(safety.SECTION_2);
  L.push('', '## Branching',
    '- A "Yes" to any HIGH CONCERN question opens this pop-up once per question:',
    '  > **Your safety comes first.** You answered **yes** to a question that flags an immediate safety concern (threats, physical harm, stalking, court-order violations, or abduction threats). Please pause for a moment. Direct communication with the other parent may not be appropriate right now. Reach out before going any further: Call 911 (If you are in immediate danger) · National DV Hotline · 800-799-7233 (24/7 free, confidential, multilingual) · Text START to 88788 (Text-based support if you can\'t talk). Buttons: "Change my answer", "Continue the assessment". Quick exit is available in the pop-up and Esc leaves the page.',
    '- Every question in a section must be answered before "Next section →" / "See my result →". If any are missing: "Please answer every question. “I\'d rather not answer” is always fine."',
    '- No question is hidden or added based on another answer.', '');
  L.push('## Scoring (checked in this order; the first that applies wins)',
    '1. **Level 1** — any "Yes" to a HIGH CONCERN question.',
    `2. **Level 2** — any "Yes" to a coercive-control item (${[...COERCIVE].join(', ')}), or 4 or more "Yes" answers in Section 1.`,
    '3. **Level 3** — 3 or more Section 2 concerns. A concern is "No" to s2_q1–s2_q7, or "Yes" to s2_q8 (neutral third party).',
    '4. **Level 4** — everything else.', '');
  L.push('## Results by level');
  Object.entries(safety.PATHWAYS).forEach(([lvl, p]) => {
    L.push(`### Level ${lvl}: ${p.title}`, `- Headline: "${p.headline}"`, `- Summary: "${p.summary}"`, '- What may help:');
    p.recommendations.forEach((r) => L.push(`  - ${r}`));
    L.push('');
  });
  L.push('## Results screen (same for every level)', '- "Your result" card with the level\'s title, headline and summary.',
    '- "What may help" list, then: "This is guidance for you only, not a diagnosis or a legal finding. You choose your own path."',
    '- "Help is available any time": "National Domestic Violence Hotline: call 800-799-7233, text START to 88788, or chat online through the Hotline website. Trained advocates can help with safety planning, shelters and local resources." "In immediate danger, call 911. If you are struggling, call or text 988." Link: "Find local help in San Antonio".',
    '- "These answers and this result were never saved or sent anywhere. They disappear when you leave or refresh this page or use Quick Exit."',
    '- Back to my Self Journey · "Clear my answers and start over" · "Have a case code from a professional? You can also do the check-in on SACOparentsAlign."', '');
  return [`${String(n).padStart(2, '0')}-safety-first-check-in.md`, L.join('\n')];
}

const files = [...ORDER.map((id, i) => generic(id, i + 1)), safetyFirst(ORDER.length + 1)];
files.forEach(([name, body]) => fs.writeFileSync(path.join(out, name), body));
const index = ['# SA CoParents assessments — content export', '', `Exported ${today}. The seven assessments on the home page's Assessments row. One file per assessment; all-assessments.md has everything in one file.`, '',
  ...files.map(([name, body]) => `- ${name} — ${body.split('\n')[0].replace(/^# /, '')}`), '',
  'Not included: older tools that save to an account (earlier Self-Assessment, co-parenting assessment in the dashboard, older safety assessment, Neurodivergent Co-parenting Risk Assessment). Ask if you need those too.'].join('\n');
fs.writeFileSync(path.join(out, 'README.md'), index);
fs.writeFileSync(path.join(out, 'all-assessments.md'), [index, ...files.map(([, b]) => b)].join('\n\n---\n\n'));
console.log(files.map(([n, b]) => `${n} ${b.split('\n').length} lines`).join('\n'));
