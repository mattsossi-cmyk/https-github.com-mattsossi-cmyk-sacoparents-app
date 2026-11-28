import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import Disclaimer from '../components/Disclaimer';
import { isJourneyComplete, markJourneyStepDone, useReadAlong } from './SelfJourney';
import ListenButton from './selfJourneyGuide/ListenButton';
import VoiceSpeed from './selfJourneyGuide/VoiceSpeed';
import { JourneyCelebration } from './selfJourney/JourneyCelebration';
import { PrintSummary, printSummary } from './assessment/PrintSummary';
import { clearPrivateMarks } from '../lib/privateMarks';
import { ASSESSMENTS, SCALES, scoreAssessment } from '../data/assessmentData';

/**
 * Assessment — SA CoParents
 * Route:  <Route path="/assessment/:id" element={<Assessment />} />
 *
 * One page runs every assessment. Questions live in src/data/assessmentData.js.
 * Ids: self-assessment, parallel-parenting, coparenting
 * Old Medical, Educational and Mental Health links go to /self-journey (those are on the court-ordered path now).
 *
 * PRIVACY: answers live only in this page's memory. Nothing is saved on
 * SA CoParents and nothing ever goes to the other parent. Results are shown on
 * screen; the parent may choose to send them to SA CoParents Align.
 * Finishing marks the Self Journey page complete (page id only, never answers).
 */

// How results reach SA CoParents Align: straight from the browser, never through an SA CoParents server.
// No SA CoParents Align address exists in this app yet, so the "send" option saves a file the parent uploads on SA CoParents Align.
const ALIGN = {
  name: 'SA CoParents Align',
  endpoint: null,
  uploadPage: null,
};

const PURPLE = '#3D1A78';
const PURPLE_LIGHT = '#F4EFFB';
const RED = '#B42318';
const RED_LIGHT = '#FEF3F2';
const AMBER = '#8A5300';
const AMBER_LIGHT = '#FFF6E5';
const GREEN = '#1E6B45';
const GREEN_LIGHT = '#ECF8F1';
const GRAY = '#6B6480';
const EXIT_URL = 'https://www.google.com/search?q=weather';
const TAP_GUARD_MS = 350;
const RETIRED_IDS = ['medical', 'educational', 'psychological'];

function quickExit() {
  clearPrivateMarks();
  try { window.speechSynthesis?.cancel(); } catch {}
  window.location.replace(EXIT_URL);
}

export function buildAssessmentReport(id, assessment, answers, results, extra) {
  return {
    type: 'sa-coparents-assessment',
    version: 1,
    assessment: id,
    title: assessment.title,
    created: new Date().toISOString().slice(0, 10),
    completedBy: extra.role || null,
    alignCode: (extra.code || '').trim() || null,
    answers: assessment.questions.map((q, i) => {
      const scale = SCALES[q.scale || 'freq'];
      const a = answers[i];
      return { question: q.text, answer: typeof a === 'number' ? scale[a] : a || 'Skipped' };
    }),
    results: {
      strengths: results.strengths.map((r) => r.name),
      onYourWay: results.middle.map((r) => r.name),
      toWorkOn: results.grow.map((r) => r.name),
    },
  };
}

export default function Assessment() {
  const { id } = useParams();
  const assessment = ASSESSMENTS[id];
  const [stage, setStage] = useState('intro'); // intro | questions | results
  const [i, setI] = useState(0);
  const [answers, setAnswers] = useState({});
  const timer = useRef(null);
  const shownAt = useRef(0);

  useEffect(() => () => clearTimeout(timer.current), []);

  useEffect(() => {
    clearTimeout(timer.current);
    setStage('intro');
    setI(0);
    setAnswers({});
  }, [id]);

  useEffect(() => {
    shownAt.current = Date.now();
    window.scrollTo(0, 0);
  }, [stage, i]);

  useEffect(() => {
    let last = 0;
    const onKey = (e) => {
      if (e.key !== 'Escape') return;
      const now = Date.now();
      if (now - last < 800) quickExit();
      last = now;
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  if (RETIRED_IDS.includes(id)) return <Navigate to="/self-journey" replace />;

  if (!assessment) {
    return (
      <Shell>
        <h1 style={st.h1} data-testid="assessment-not-found">Assessment not found</h1>
        <Link to="/self-journey" style={st.primaryLink} data-testid="assessment-not-found-back">Back to my Self Journey →</Link>
      </Shell>
    );
  }

  const total = assessment.questions.length;
  const answered = Object.keys(answers).length;

  const finish = () => {
    markJourneyStepDone(id);
    setStage('results');
  };

  const choose = (value) => {
    if (Date.now() - shownAt.current < TAP_GUARD_MS) return; // a quick double-tap never answers the next question
    setAnswers((a) => ({ ...a, [i]: value }));
    clearTimeout(timer.current); // a quick double-tap never skips a question
    timer.current = setTimeout(() => {
      if (i < total - 1) setI(i + 1);
      else finish();
    }, 220);
  };

  const goBack = () => {
    clearTimeout(timer.current);
    if (i === 0) setStage('intro');
    else setI(i - 1);
  };

  const goNext = () => {
    clearTimeout(timer.current);
    if (i < total - 1) setI(i + 1);
    else finish();
  };

  return (
    <Shell>
      {stage === 'intro' && (
        <div data-testid="assessment-intro" data-assessment={id}>
          <p style={st.meta} data-testid="assessment-meta">📝 Assessment · about {assessment.minutes} min · {total} questions</p>
          <h1 style={st.h1} data-testid="assessment-title">{assessment.title}</h1>
          <p style={st.lead}>{assessment.intro}</p>
          {assessment.notice && <div style={st.notice} data-testid="assessment-notice">{assessment.notice}</div>}
          <div style={st.privacy} data-testid="assessment-privacy">
            <strong>🔒 Private.</strong> Just tap the answer that fits best. There are no right or wrong
            answers. Your answers are not saved on SA CoParents and are never shown to the other parent.
          </div>
          <button type="button" onClick={() => setStage('questions')} style={st.primaryBtn} data-testid="assessment-start">
            Start →
          </button>
          <Link to={`/self-journey/${id}`} style={st.backLink} data-testid="assessment-intro-back">← Back to {assessment.title}</Link>
        </div>
      )}

      {stage === 'questions' && (
        <Question
          q={assessment.questions[i]}
          index={i}
          total={total}
          value={answers[i]}
          onChoose={choose}
          onBack={goBack}
          onNext={goNext}
          canNext={answers[i] !== undefined}
        />
      )}

      {stage === 'results' && (
        <Results
          id={id}
          assessment={assessment}
          answers={answers}
          answered={answered}
          onRetake={() => { setAnswers({}); setI(0); setStage('questions'); }}
        />
      )}
    </Shell>
  );
}

function Shell({ children }) {
  return (
    <div style={st.page} data-testid="assessment-page">
      <style>{`@media print { .no-print { display: none !important; } body { background: #fff; } }`}</style>
      <header style={st.header} className="no-print">
        <Link to="/self-journey" style={st.brand} data-testid="assessment-brand">SA CoParents · Self Journey</Link>
        <button type="button" onClick={quickExit} style={st.exitBtn} aria-label="Quick exit: leave this site now" data-testid="assessment-quick-exit">
          Quick Exit ✕
        </button>
      </header>
      <div style={st.helpBar} role="note" className="no-print" data-testid="assessment-help-bar">
        In danger? <a href="tel:911" style={st.helpLink}>Call 911</a> · DV{' '}
        <a href="tel:18007997233" style={st.helpLink}>1-800-799-7233</a> · Text START to 88788 ·{' '}
        <a href="tel:988" style={st.helpLink}>988 Suicide &amp; Crisis Lifeline</a>
      </div>
      <main style={st.main}>{children}</main>
      <footer style={st.footer}>
        <Disclaimer />
      </footer>
    </div>
  );
}

function Question({ q, index, total, value, onChoose, onBack, onNext, canNext }) {
  const scale = SCALES[q.scale || 'freq'];
  const pct = Math.round((index / total) * 100);
  return (
    <div data-testid="assessment-question" data-index={index}>
      <div style={st.progressText}>
        <strong data-testid="assessment-question-count">Question {index + 1} of {total}</strong>
        <span>{pct}%</span>
      </div>
      <div style={st.track} role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Assessment progress">
        <div style={{ ...st.fill, width: `${pct}%` }} />
      </div>

      <h1 style={st.question} data-testid="assessment-question-text">{q.text}</h1>

      <div role="radiogroup" aria-label={q.text} style={st.answers}>
        {scale.map((label, v) => (
          <button
            key={label}
            type="button"
            role="radio"
            aria-checked={value === v}
            onClick={() => onChoose(v)}
            style={{ ...st.answer, ...(value === v ? st.answerOn : null) }}
            data-testid={`assessment-answer-${v}`}
          >
            {label}
          </button>
        ))}
        {q.skip && (
          <button
            type="button"
            role="radio"
            aria-checked={value === q.skip}
            onClick={() => onChoose(q.skip)}
            style={{ ...st.answer, ...st.answerSkip, ...(value === q.skip ? st.answerOn : null) }}
            data-testid="assessment-answer-skip"
          >
            {q.skip}
          </button>
        )}
      </div>

      <nav style={st.bottomNav} aria-label="Question navigation">
        <button type="button" onClick={onBack} style={st.navBtn} data-testid="assessment-back">‹ Back</button>
        <button type="button" onClick={onNext} disabled={!canNext} style={{ ...st.navBtn, ...(canNext ? null : st.disabled) }} data-testid="assessment-next">
          {index === total - 1 ? 'See my results ›' : 'Next ›'}
        </button>
      </nav>
    </div>
  );
}

function Results({ id, assessment, answers, answered, onRetake }) {
  const results = useMemo(() => scoreAssessment(assessment, answers), [assessment, answers]);
  const [withAnswers, setWithAnswers] = useState(false);
  const [allDone] = useState(isJourneyComplete);
  const firstGrow = [...results.grow, ...results.middle].find(
    (r) => r.link && r.link.href !== `/self-journey/${id}`
  );
  // Each helpful link shows once: the suggested next step first, then the first row that uses it.
  const shownLinks = new Set([`/self-journey/${id}`, ...(firstGrow ? [firstGrow.link.href] : [])]);
  const dedupe = (rows) =>
    rows.map((r) => {
      if (!r.link || shownLinks.has(r.link.href)) return { ...r, link: null };
      shownLinks.add(r.link.href);
      return r;
    });
  const middleRows = dedupe(results.middle);
  const growRows = dedupe(results.grow);
  const { setReading, mark } = useReadAlong(id);

  return (
    <div data-testid="assessment-results">
      <div {...mark('res-intro', st.celebrate)}>
        <div style={{ fontSize: 40, lineHeight: 1 }} aria-hidden="true">🌱</div>
        <h1 style={{ ...st.h1, margin: '8px 0 4px' }} data-testid="assessment-results-title">Your {assessment.title} results</h1>
        <p style={{ margin: 0 }}>
          These show where things are going well and where small steps could help. They are not a grade or a diagnosis.
        </p>
      </div>
      {answered > 0 && (
        <div className="sjg no-print" data-testid="assessment-results-listen-row">
          <div className="sjr-listen-row" style={{ margin: '0 0 6px' }}>
            <ListenButton segments={resultSegments(assessment, results.strengths, middleRows, growRows)} onSegment={setReading}
              label="Listen to my results" stopLabel="Stop reading" ariaLabel="Listen to my results" testid="assessment-results-listen" cloud />
            <VoiceSpeed testid="assessment-results-speed" />
          </div>
          <p style={{ ...st.note, margin: '0 0 14px' }} data-testid="assessment-results-listen-note">
            Listen sends these result words to our reading voice only to read them aloud. They are never saved.
          </p>
        </div>
      )}
      {assessment.notice && <div style={st.notice} data-testid="assessment-results-notice">{assessment.notice}</div>}
      {allDone && <JourneyCelebration testid="assessment-celebration" />}

      <ResultGroup testid="assessment-going-well" title="What’s going well" tone="good" rows={results.strengths} field="strong" empty="Keep going. Every step counts." mark={mark} />
      <ResultGroup testid="assessment-on-your-way" title="On your way" tone="mid" rows={middleRows} field="grow" mark={mark} />
      <ResultGroup testid="assessment-work-on" title="Areas to work on" tone="grow" rows={growRows} field="grow" mark={mark} />

      {answered === 0 && <p style={st.note}>You skipped every question, so there are no results to show.</p>}

      <div className="no-print">
        {firstGrow && firstGrow.link && (
          <>
            <h2 style={st.h2}>Suggested next step</h2>
            <LinkButton link={firstGrow.link} primary testid="assessment-next-step" />
          </>
        )}
        <Link to={`/self-journey/${id}`} style={st.secondaryLink} data-testid="assessment-back-to-journey">✓ Back to my Self Journey</Link>

        <SendPanel id={id} assessment={assessment} answers={answers} results={results} />

        <section style={st.sendCard} data-testid="assessment-print-card">
          <h2 style={st.h2}>Print for mediation</h2>
          <p style={{ margin: '0 0 10px', fontSize: 15 }}>
            A clean summary to bring with you. Choose “Save as PDF” in the print screen to keep a copy on your phone.
          </p>
          <label style={{ ...st.consent, ...(withAnswers ? st.consentOn : null) }}>
            <input type="checkbox" checked={withAnswers} onChange={(e) => setWithAnswers(e.target.checked)} style={st.box} data-testid="assessment-print-include-answers" />
            Also print every question and my answer
          </label>
          <p style={{ ...st.note, margin: '6px 0 0' }}>Your answers are personal. Only include them if you want the mediator to see them.</p>
          <button type="button" onClick={() => printSummary(assessment.title)} style={st.primaryBtn} data-testid="assessment-print">
            Print my summary
          </button>
        </section>
        <div style={st.smallRow}>
          <button type="button" onClick={onRetake} style={st.textBtn} data-testid="assessment-retake">Retake</button>
        </div>
      </div>
      <PrintSummary assessment={assessment} answers={answers} results={results} withAnswers={withAnswers} />
    </div>
  );
}

const GROUPS = [['good', 'What’s going well', 'strong'], ['mid', 'On your way', 'grow'], ['grow', 'Areas to work on', 'grow']];

// What "Listen to my results" reads, part by part, so the highlight can follow along.
function resultSegments(assessment, strengths, middleRows, growRows) {
  const segs = [{ id: 'res-intro', text: `Your ${assessment.title} results. These show where things are going well and where small steps could help. They are not a grade or a diagnosis.` }];
  [strengths, middleRows, growRows].forEach((rows, g) => {
    const [tone, title, field] = GROUPS[g];
    if (!rows.length && tone === 'good') segs.push({ id: 'good-empty', text: `${title}. Keep going. Every step counts.` });
    rows.forEach((r, i) => segs.push({ id: `${tone}-${r.id}`, text: `${i === 0 ? `${title}. ` : ''}${r.name}. ${r[field]}` }));
  });
  return segs;
}

function ResultGroup({ testid, title, tone, rows, field, empty, mark }) {
  if (!rows.length && !empty) return null;
  const look = { good: [GREEN_LIGHT, GREEN, '✓'], mid: [PURPLE_LIGHT, PURPLE, '→'], grow: [AMBER_LIGHT, AMBER, '★'] }[tone];
  return (
    <section style={{ marginBottom: 14 }} data-testid={testid}>
      <h2 style={{ ...st.h2, color: look[1] }}>{title}</h2>
      {!rows.length && <p {...mark(`${tone}-empty`, st.note)}>{empty}</p>}
      {rows.map((r) => (
        <div key={r.id} {...mark(`${tone}-${r.id}`, { background: look[0], borderRadius: 12, padding: 12, marginBottom: 8 })} data-testid={`${testid}-${r.id}`}>
          <strong style={{ color: look[1] }}>{look[2]} {r.name}</strong>
          <p style={{ margin: '4px 0 0' }}>{r[field]}</p>
          {tone !== 'good' && r.link && (
            <div className="no-print" style={{ marginTop: 6 }}><LinkButton link={r.link} testid={`${testid}-${r.id}-link`} /></div>
          )}
        </div>
      ))}
    </section>
  );
}

function LinkButton({ link, primary, testid }) {
  const style = primary ? st.primaryLink : st.inlineLink;
  const label = primary ? `${link.label} →` : `${link.label} ›`;
  return /^https?:/.test(link.href) ? (
    <a href={link.href} style={style} data-testid={testid}>{label}</a>
  ) : (
    <Link to={link.href} style={style} data-testid={testid}>{label}</Link>
  );
}

function SendPanel({ id, assessment, answers, results }) {
  const [open, setOpen] = useState(false);
  const [role, setRole] = useState('');
  const [code, setCode] = useState('');
  const [consent, setConsent] = useState(false);
  const [status, setStatus] = useState('');

  const send = async () => {
    const report = buildAssessmentReport(id, assessment, answers, results, { role, code });
    if (ALIGN.endpoint) {
      setStatus('sending');
      try {
        const res = await fetch(ALIGN.endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(report),
          credentials: 'omit',
        });
        if (!res.ok) throw new Error(String(res.status));
        setStatus('sent');
      } catch {
        setStatus('failed');
      }
      return;
    }
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'assessment-results.json';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    setStatus('saved');
  };

  if (status === 'sent' || status === 'saved') {
    return (
      <div style={st.sentBox} role="status" data-testid="assessment-send-done" data-status={status}>
        {status === 'sent' ? (
          <>✓ Sent to {ALIGN.name}. It was not sent to the other parent, and SA CoParents did not keep a copy.</>
        ) : (
          <>
            ✓ Saved as “assessment-results.json”. Upload it on {ALIGN.name} to share it with them.
            {ALIGN.uploadPage && (
              <> <a href={ALIGN.uploadPage} target="_blank" rel="noopener noreferrer" style={st.inlineLink} data-testid="assessment-align-upload">Open {ALIGN.name} ›</a></>
            )}
            <div style={{ marginTop: 6, fontSize: 14 }}>On a shared device? Delete the file from Downloads after uploading.</div>
          </>
        )}
      </div>
    );
  }

  return (
    <section style={st.sendCard} data-testid="assessment-send">
      {!open ? (
        <>
          <h2 style={st.h2}>Share with {ALIGN.name}? (optional)</h2>
          <p style={{ margin: '0 0 10px', fontSize: 15 }}>
            {ALIGN.endpoint
              ? `You can send these results to ${ALIGN.name} to help with alignment. They are never sent to the other parent.`
              : `You can save these results as a file to upload on ${ALIGN.name}. They are never sent to the other parent.`}
          </p>
          <button type="button" onClick={() => setOpen(true)} style={st.secondaryBtn} data-testid="assessment-send-open">Yes, set that up</button>
        </>
      ) : (
        <>
          <h2 style={st.h2}>Send to {ALIGN.name}</h2>
          <p style={st.fieldLabel}>I am</p>
          <div style={st.roleRow}>
            {['Mom', 'Dad', 'Other parent or guardian'].map((r, n) => (
              <button key={r} type="button" aria-pressed={role === r} onClick={() => setRole(r)} style={{ ...st.chip, ...(role === r ? st.chipOn : null) }} data-testid={`assessment-role-${n}`}>
                {r}
              </button>
            ))}
          </div>
          <label style={st.fieldLabel}>
            {ALIGN.name} family code (if you have one)
            <input value={code} onChange={(e) => setCode(e.target.value)} maxLength={40} style={st.input} data-testid="assessment-align-code" />
          </label>
          <label style={{ ...st.consent, ...(consent ? st.consentOn : null) }}>
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} style={st.box} data-testid="assessment-consent" />
            I understand my answers and results go to {ALIGN.name} only, not to the other parent.
          </label>
          <button
            type="button"
            onClick={send}
            disabled={!consent || !role || status === 'sending'}
            style={{ ...st.primaryBtn, ...(consent && role ? null : st.disabled) }}
            data-testid="assessment-send-btn"
          >
            {status === 'sending' ? 'Sending…' : ALIGN.endpoint ? `Send to ${ALIGN.name}` : `Save my results for ${ALIGN.name}`}
          </button>
          {status === 'failed' && <p style={st.warn} role="alert" data-testid="assessment-send-failed">It didn’t send. Check your connection and try again.</p>}
        </>
      )}
    </section>
  );
}

const st = {
  page: { minHeight: '100vh', background: '#FFFFFF', color: '#1F1A2E', fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif', lineHeight: 1.55 },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, padding: '10px 16px', background: PURPLE, position: 'sticky', top: 0, zIndex: 10 },
  brand: { color: '#FFFFFF', fontWeight: 700, fontSize: 16, textDecoration: 'none' },
  exitBtn: { background: RED, color: '#FFFFFF', border: 'none', borderRadius: 8, padding: '10px 14px', fontWeight: 700, fontSize: 15, cursor: 'pointer', minHeight: 44, flexShrink: 0 },
  helpBar: { background: RED_LIGHT, color: RED, fontSize: 13, padding: '6px 16px', textAlign: 'center' },
  helpLink: { color: RED, fontWeight: 700 },
  main: { maxWidth: 680, margin: '0 auto', padding: '20px 16px 32px' },
  meta: { fontSize: 14, color: GRAY, margin: '0 0 4px' },
  h1: { color: PURPLE, fontSize: 28, lineHeight: 1.25, margin: '0 0 8px' },
  h2: { color: PURPLE, fontSize: 18, margin: '0 0 8px' },
  lead: { fontSize: 17, margin: '0 0 16px' },
  note: { fontSize: 14, color: GRAY },
  privacy: { background: PURPLE_LIGHT, borderRadius: 12, padding: 12, fontSize: 14, marginBottom: 16 },
  notice: { background: RED_LIGHT, color: '#1F1A2E', border: `1px solid #F3B8B2`, borderRadius: 12, padding: 12, fontSize: 15, marginBottom: 16 },
  progressText: { display: 'flex', justifyContent: 'space-between', fontSize: 14, color: GRAY, marginBottom: 6 },
  track: { height: 10, background: '#E9E3F4', borderRadius: 99, overflow: 'hidden', marginBottom: 24 },
  fill: { height: '100%', background: PURPLE, borderRadius: 99, transition: 'width 0.3s ease' },
  question: { color: '#1F1A2E', fontSize: 23, lineHeight: 1.35, margin: '0 0 20px', fontWeight: 700 },
  answers: { display: 'grid', gap: 10 },
  answer: { minHeight: 56, borderRadius: 12, borderWidth: 2, borderStyle: 'solid', borderColor: '#D9D2E9', background: '#FFFFFF', color: '#1F1A2E', fontSize: 18, fontWeight: 600, cursor: 'pointer', textAlign: 'left', padding: '12px 16px' },
  answerOn: { borderColor: PURPLE, background: PURPLE_LIGHT, color: PURPLE },
  answerSkip: { fontWeight: 400, fontSize: 16, color: GRAY, minHeight: 48 },
  bottomNav: { display: 'flex', justifyContent: 'space-between', gap: 10, marginTop: 24 },
  navBtn: { minHeight: 48, borderRadius: 10, border: `2px solid ${PURPLE}`, background: '#FFFFFF', color: PURPLE, fontWeight: 700, fontSize: 16, padding: '10px 18px', cursor: 'pointer' },
  disabled: { opacity: 0.45, cursor: 'not-allowed' },
  primaryBtn: { display: 'block', width: '100%', background: PURPLE, color: '#FFFFFF', border: 'none', borderRadius: 10, padding: '14px 16px', fontSize: 17, fontWeight: 700, cursor: 'pointer', minHeight: 48, margin: '8px 0 14px' },
  primaryLink: { display: 'block', textAlign: 'center', background: PURPLE, color: '#FFFFFF', borderRadius: 10, padding: '14px 16px', fontWeight: 700, fontSize: 17, textDecoration: 'none', margin: '0 0 12px' },
  secondaryLink: { display: 'block', textAlign: 'center', background: '#FFFFFF', color: PURPLE, border: `2px solid ${PURPLE}`, borderRadius: 10, padding: '12px 16px', fontWeight: 700, fontSize: 16, textDecoration: 'none', margin: '0 0 16px' },
  secondaryBtn: { width: '100%', background: '#FFFFFF', color: PURPLE, border: `2px solid ${PURPLE}`, borderRadius: 10, padding: '12px 16px', fontSize: 16, fontWeight: 700, cursor: 'pointer', minHeight: 48 },
  backLink: { display: 'inline-flex', alignItems: 'center', minHeight: 44, color: PURPLE, fontWeight: 600, textDecoration: 'none' },
  inlineLink: { color: PURPLE, fontWeight: 700 },
  textBtn: { background: 'none', border: 'none', color: GRAY, textDecoration: 'underline', cursor: 'pointer', fontSize: 15, padding: 8, minHeight: 44 },
  smallRow: { display: 'flex', justifyContent: 'center', gap: 16, flexWrap: 'wrap' },
  celebrate: { textAlign: 'center', background: PURPLE_LIGHT, border: `2px solid ${PURPLE}`, borderRadius: 14, padding: '18px 16px', marginBottom: 16 },
  sendCard: { border: '2px solid #EEE9F6', borderRadius: 12, padding: 14, marginBottom: 12 },
  sentBox: { background: GREEN_LIGHT, color: '#1F1A2E', borderRadius: 12, padding: 14, marginBottom: 12 },
  fieldLabel: { display: 'block', fontSize: 14, fontWeight: 600, margin: '0 0 10px' },
  input: { display: 'block', width: '100%', boxSizing: 'border-box', minHeight: 44, borderRadius: 8, border: '2px solid #D9D2E9', padding: '10px 12px', fontSize: 16, fontFamily: 'inherit', marginTop: 4 },
  roleRow: { display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 },
  chip: { minHeight: 44, borderRadius: 99, borderWidth: 2, borderStyle: 'solid', borderColor: '#D9D2E9', background: '#FFFFFF', color: '#1F1A2E', fontSize: 15, padding: '6px 14px', cursor: 'pointer' },
  chipOn: { borderColor: PURPLE, background: PURPLE_LIGHT, color: PURPLE, fontWeight: 700 },
  consent: { display: 'flex', gap: 10, alignItems: 'flex-start', borderWidth: 2, borderStyle: 'solid', borderColor: '#E2DAF0', borderRadius: 10, padding: 12, fontSize: 15, cursor: 'pointer' },
  consentOn: { borderColor: PURPLE, background: PURPLE_LIGHT },
  box: { accentColor: PURPLE, width: 20, height: 20, margin: '1px 0 0', flexShrink: 0 },
  warn: { color: AMBER, background: AMBER_LIGHT, borderRadius: 8, padding: '8px 10px', fontSize: 14 },
  footer: { borderTop: '1px solid #EEE9F6', padding: 16, fontSize: 14, color: GRAY, textAlign: 'center' },
  footerLink: { color: PURPLE },
};
