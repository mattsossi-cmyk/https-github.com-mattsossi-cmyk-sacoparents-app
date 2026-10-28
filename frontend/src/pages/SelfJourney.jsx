import { useEffect, useRef, useState } from 'react';
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom';
import Disclaimer from '../components/Disclaimer';
import StartWithSafetyBanner from '../components/startWithSafety/StartWithSafetyBanner';
import startWithSafetyPhoto from '../components/startWithSafety/start-with-safety-photo.jpg';
import { AbuseReportingNote } from '../components/privacy/AbuseReportingNote';
import { useEscQuickExit } from '../lib/useEscQuickExit';
import { VIDEOS_WATCHED_KEY, clearPrivateMarks } from '../lib/privateMarks';
import { JourneyCelebration } from './selfJourney/JourneyCelebration';
import { FoundationBanner } from '../components/foundation/FoundationBanner';
import { SECTION_1, SECTION_2 } from './safetyFirst/safetyScreenData';
import SelfJourneyHandout, { fitHandoutToPage } from './SelfJourneyHandout';
import SelfJourneyGuide from './selfJourneyGuide/SelfJourneyGuide';
import ListenButton, { stopReading } from './selfJourneyGuide/ListenButton';
import VoiceSpeed from './selfJourneyGuide/VoiceSpeed';

/**
 * SelfJourney — SA CoParents (the reading Self Journey, open to anyone)
 * The guided Self Journey (saved privately to the parent's account) lives at /self-journey/guided.
 *
 * Routes (frontend/src/App.js, above the catch-all "*" route):
 *   <Route path="/self-journey" element={<SelfJourney />} />
 *   <Route path="/self-journey/:stepId" element={<SelfJourney />} />
 *
 * PRIVACY: the Family check-in questions live on /safety-first (pages/safetyFirst/SafetyFirstCheckin.jsx),
 * which never saves, shows to anyone else, or sends the answers. This file asks nothing.
 * The only thing remembered is WHICH pages a parent marked complete (page ids),
 * on their own device, so the percentage survives a refresh. Quick Exit and
 * "Clear my progress" erase it.
 *
 * TO EDIT CONTENT: change the STEPS list below. Add, remove or reorder pages
 * there, and the menu, progress bar, times and Back/Next buttons update themselves.
 */

const BASE = '/self-journey';
const GUIDED = '/self-journey/guided';
// Old guided-journey links (/self-journey/safety, …) open the same page in the guided journey.
const GUIDED_ONLY_SLUGS = ['safety', 'situation', 'child-needs', 'foundation', 'mediation', 'summary'];
// Medical, Educational and Mental Health left the Self Journey (they stay on the court-ordered path).
const RETIRED_SLUGS = ['medical', 'educational', 'psychological'];
const STORAGE_KEY = 'sacp_self_journey_done';
// The retired Journey library's ticks (same page ids) carry over once, then the old key is removed.
const OLD_LIBRARY_KEY = 'sacp_journey_library_done';
const SAFETY_CHECK = '/safety-first'; // the in-app Family check-in (answers never saved)
const SAFETY_QUESTIONS = SECTION_1.length + SECTION_2.length;
const EXIT_URL = 'https://www.google.com/search?q=weather';

// "Reviewed by" line on pages marked reviewed: true.
// Leave as null until a real professional has actually reviewed the text.
// Example: const REVIEWER = { name: 'Jane Doe, LPC', role: 'Licensed Professional Counselor', date: 'November 2026' };
const REVIEWER = null;

// ─────────────── FINISH PAGE: "WHAT'S NEXT" LINKS (edit these) ───────────────
// Set each href to the real page in your app. Links starting with http open in a new tab.
const NEXT_STEPS = [
  {
    icon: '💬',
    title: 'Communication Builder & BIFF Tool',
    text: 'Write calm, child-focused messages to the other parent: Brief, Informative, Friendly, Firm.',
    href: '/communication-builder',
    testid: 'biff',
  },
  {
    icon: '📄',
    title: 'Export your Journey Report (PDF)',
    text: 'Save a summary to bring to a mediator, attorney or counselor.',
    href: `${GUIDED}/summary`, // the guided journey's summary page has "Download my PDF" (sign-in needed)
    testid: 'report',
  },
  {
    icon: '🧑‍⚖️',
    title: 'Find a mediator or legal help',
    text: 'A family mediator can help you turn priorities into a written parenting plan.',
    href: '/help',
    testid: 'help',
  },
  {
    icon: '⚖️',
    title: 'Court Ordered Path',
    text: 'If a court has ordered co-parenting education or mediation, continue on that path.',
    href: '/dashboard?open=court',
    testid: 'court',
  },
];
const FINISH_ID = 'complete';

const PURPLE = '#3D1A78';
const PURPLE_LIGHT = '#F4EFFB';
const RED = '#B42318';
const RED_LIGHT = '#FEF3F2';
const GRAY = '#6B6480';

// ─────────────────────────── EDIT YOUR PAGES HERE ───────────────────────────
const STEPS = [
  {
    id: 'self-assessment',
    title: 'Self Assessment',
    icon: '🪞',
    image: '/images/journey/self.webp',
    video: '/videos/self-journey/self-assessment.mp4', // photo + Shimmer voice + captions (scripts/build_self_journey_videos.py)
    assessment: { label: 'Start the Self Assessment', href: '/assessment/self-assessment' },
    minutes: 10,
    summary: 'Take a quiet look at where you are right now, for you and your child.',
    sections: [
      {
        heading: 'Why start here',
        body: 'Before choosing a path, it helps to understand your own needs, worries and hopes. There are no right or wrong answers, and nothing here is saved or shared.',
      },
      {
        heading: 'Caring for yourself',
        body: 'Your well-being affects your child. Support from a counselor, a support group or trusted friends counts as part of the plan. If you are struggling, call or text 988 any time.',
      },
    ],
    prompts: [
      'What does my child need most from both parents right now?',
      'What are my biggest worries about the coming months?',
      'Which parts of parenting with the other parent are working, even a little?',
      'What would a good day look like for my child a year from now?',
      'What support do I need for myself?',
    ],
  },
  {
    id: 'safety-first',
    title: 'Safety First',
    icon: '🛡️',
    image: startWithSafetyPhoto,
    video: '/videos/self-journey/safety-first.mp4',
    assessment: { label: 'Open Family check-in', href: SAFETY_CHECK },
    minutes: 10,
    summary: 'Make sure working with the other parent is safe before choosing a path.',
    sections: [
      {
        heading: 'Safety comes before any plan',
        body: 'If there has been violence, threats, stalking or control, standard co-parenting advice may not be safe for you. Parallel parenting, separate mediation sessions or a protective order may be better options.',
      },
      {
        heading: 'Take the Family check-in',
        body: `${SAFETY_QUESTIONS} private questions, about 10 minutes. Your answers are never saved, shown to anyone else, or sent anywhere. When you finish, this page is marked complete.`,
      },
    ],
    alert: true,
    banner: true, // shows the Start with Safety picture banner at the top of the page
    reviewed: true,
  },
  {
    id: 'parallel-parenting',
    title: 'Parallel Parenting',
    icon: '↔️',
    image: '/images/journey/parallel.webp',
    video: '/videos/self-journey/parallel-parenting.mp4',
    assessment: { label: 'Start the Parallel Parenting assessment', href: '/assessment/parallel-parenting' },
    minutes: 9,
    summary: 'A low-contact option for high-conflict or unsafe situations.',
    reviewed: true,
    sections: [
      {
        heading: 'What it is',
        body: 'Each parent makes everyday decisions during their own time, with as little direct contact as possible. Communication is short, written and about the child only.',
      },
      {
        heading: 'When it can help',
        body: 'When conversations often turn into conflict, when one parent feels unsafe or pressured, or when a cooling-off period is needed.',
      },
      {
        heading: 'Common tools',
        body: 'A detailed written parenting plan, exchanges at a neutral or public place, a co-parenting app for messages, and BIFF responses (Brief, Informative, Friendly, Firm).',
      },
      {
        heading: 'Protecting your child',
        body: 'Keep adult conflict away from your child: no messages carried through them and no questions about the other home. Predictable routines and permission to love both parents help. Write health and school basics (doctors, medicines, school contacts) into the plan so each home can follow them without needing to talk.',
      },
    ],
  },
  {
    id: 'coparenting',
    title: 'Co-Parenting',
    icon: '🤝',
    image: '/images/journey/coparent.webp',
    video: '/videos/self-journey/coparenting.mp4',
    assessment: { label: 'Start the Co-Parenting assessment', href: '/assessment/coparenting' },
    minutes: 10,
    summary: 'Working together on shared decisions when it is safe to do so.',
    sections: [
      {
        heading: 'What it is',
        body: 'Both parents communicate directly, coordinate schedules and make major decisions together, keeping the focus on the child.',
      },
      {
        heading: 'When it can help',
        body: 'When both parents feel safe, can disagree respectfully and are willing to put the child’s needs first.',
      },
      {
        heading: 'Habits that help',
        body: 'Regular check-ins, consistent rules across both homes, never using the child as a messenger, and agreeing ahead of time how to handle disagreements.',
      },
      {
        heading: 'How children may react',
        body: 'Children can show stress through sleep changes, clinginess, anger, falling grades or physical complaints. Reactions often depend on age and on how much conflict they see. Predictable routines, permission to love both parents and a counselor when needed all help.',
      },
      {
        heading: 'Health and school across two homes',
        body: 'Agree who the doctors and dentists are, how appointments and results are shared, how medicines travel between homes, and what each home does in an emergency. Ask the school to send messages, report cards and conference invitations to both parents, and keep homework routines similar. If your child has an IEP or 504 plan, both parents can usually ask to be included in meetings.',
      },
    ],
  },
];
// ────────────────────────────────────────────────────────────────────────────

const TOTAL_MINUTES = STEPS.reduce((sum, s) => sum + s.minutes, 0);

function readIds(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

// Finished page ids on this device (never answers).
export function readJourneyDone() {
  const ids = new Set([...readIds(STORAGE_KEY), ...readIds(OLD_LIBRARY_KEY)]);
  return STEPS.filter((s) => ids.has(s.id)).map((s) => s.id);
}

// Assessment pages call this when a parent finishes, so the Self Journey
// shows that page as completed. Only the page id is stored, never answers.
export function markJourneyStepDone(stepId) {
  if (!STEPS.some((s) => s.id === stepId)) return;
  try {
    const ids = readIds(STORAGE_KEY);
    if (!ids.includes(stepId)) localStorage.setItem(STORAGE_KEY, JSON.stringify([...ids, stepId]));
  } catch {}
}

export function leaveNow() {
  quickExit();
}

export function isJourneyComplete() {
  return readJourneyDone().length === STEPS.length;
}

// Pages whose "Watch first" video was watched to the end (or nearly), on this device only.
export function readVideosWatched() {
  const ids = new Set(readIds(VIDEOS_WATCHED_KEY));
  return STEPS.filter((s) => ids.has(s.id)).map((s) => s.id);
}

function markVideoWatched(stepId) {
  try {
    const ids = readIds(VIDEOS_WATCHED_KEY);
    if (!ids.includes(stepId)) localStorage.setItem(VIDEOS_WATCHED_KEY, JSON.stringify([...ids, stepId]));
  } catch {}
}

function quickExit() {
  clearPrivateMarks();
  try { window.speechSynthesis?.cancel(); } catch {}
  window.location.replace(EXIT_URL);
}

// Prints only the one-page handout (see SelfJourneyHandout), named after the page for "Save as PDF".
function printHandout(step) {
  const title = document.title;
  document.title = `SA CoParents Self Journey - ${step.title}`;
  document.body.classList.add('sjr-printing');
  const cleanup = () => {
    document.body.classList.remove('sjr-printing');
    document.title = title;
    window.removeEventListener('afterprint', cleanup);
  };
  window.addEventListener('afterprint', cleanup);
  fitHandoutToPage();
  window.print();
}

export default function SelfJourney() {
  const { stepId } = useParams();
  const navigate = useNavigate();
  const [done, setDone] = useState(readJourneyDone);
  const [clears, setClears] = useState(0); // remounts the hub so its "Video watched" ticks clear too
  useEscQuickExit(quickExit);

  useEffect(() => {
    const prev = document.title;
    document.title = 'Notes';
    return () => {
      document.title = prev;
    };
  }, []);
  useEffect(() => {
    try {
      if (done.length) localStorage.setItem(STORAGE_KEY, JSON.stringify(done));
      else localStorage.removeItem(STORAGE_KEY);
      localStorage.removeItem(OLD_LIBRARY_KEY);
    } catch {}
  }, [done]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [stepId]);

  const isFinish = stepId === FINISH_ID;
  const index = STEPS.findIndex((s) => s.id === stepId);
  const step = index >= 0 ? STEPS[index] : null;

  const percent = Math.round((done.length / STEPS.length) * 100);
  const minutesLeft = STEPS.filter((s) => !done.includes(s.id)).reduce((sum, s) => sum + s.minutes, 0);
  const nextUnfinished = STEPS.find((s) => !done.includes(s.id));

  const toggleDone = (id) =>
    setDone((prev) => (prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]));

  const completeAndNext = () => {
    if (!done.includes(step.id)) setDone((prev) => [...prev, step.id]);
    const next = STEPS[index + 1];
    navigate(next ? `${BASE}/${next.id}` : `${BASE}/${FINISH_ID}`);
  };

  const clearProgress = () => {
    if (window.confirm('Clear your progress on this device?')) {
      setDone([]);
      try { localStorage.removeItem(VIDEOS_WATCHED_KEY); } catch {}
      setClears((n) => n + 1);
    }
  };

  if (GUIDED_ONLY_SLUGS.includes(stepId)) return <Navigate to={`${GUIDED}/${stepId}`} replace />;
  if (RETIRED_SLUGS.includes(stepId)) return <Navigate to={BASE} replace />;

  return (
    <div style={st.page} data-testid="sjr-page">
      <header style={st.header}>
        <Link to={BASE} style={st.brand} data-testid="sjr-brand">SA CoParents · Self Journey</Link>
        <button type="button" onClick={quickExit} style={st.exitBtn} aria-label="Quick exit: leave this site now" data-testid="sjr-quick-exit">
          Quick Exit ✕
        </button>
      </header>
      <div style={st.helpBar} role="note" data-testid="sjr-help-bar">
        In danger? <a href="tel:911" style={st.helpLink} data-testid="sjr-call-911">Call 911</a> · DV{' '}
        <a href="tel:18007997233" style={st.helpLink} data-testid="sjr-call-dv">1-800-799-7233</a> · Text START to 88788 ·{' '}
        <a href="tel:988" style={st.helpLink} data-testid="sjr-call-988">988 Suicide &amp; Crisis Lifeline</a>
      </div>

      <ProgressBar percent={percent} doneCount={done.length} minutesLeft={minutesLeft} />

      <main style={st.main}>
        {isFinish ? (
          <FinishPage done={done} />
        ) : step ? (
          <StepPage
            step={step}
            index={index}
            isDone={done.includes(step.id)}
            onToggleDone={() => toggleDone(step.id)}
            onCompleteAndNext={completeAndNext}
            onJump={(id) => navigate(id ? `${BASE}/${id}` : BASE)}
            done={done}
          />
        ) : (
          <Hub key={clears} done={done} nextUnfinished={nextUnfinished} onClear={clearProgress} />
        )}
      </main>

      <footer style={st.footer} data-testid="sjr-footer">
        <Disclaimer />
        <Link to="/privacy-notice" style={st.footerLink} data-testid="sjr-footer-privacy">Privacy Notice</Link> ·{' '}
        <Link to="/who-can-see-my-information" style={st.footerLink} data-testid="sjr-footer-who-can-see">Who can see my information</Link> ·{' '}
        <Link to="/help" style={st.footerLink} data-testid="sjr-footer-help">Get help</Link>
      </footer>

      <SelfJourneyGuide steps={STEPS} step={step} />
    </div>
  );
}

function ProgressBar({ percent, doneCount, minutesLeft }) {
  return (
    <div style={st.progressWrap} data-testid="sjr-progress" data-percent={percent}>
      <div style={st.progressText}>
        <strong data-testid="sjr-progress-percent">{percent}% complete</strong>
        <span>
          {doneCount} of {STEPS.length} pages · {minutesLeft > 0 ? `about ${minutesLeft} min left` : 'all done 🎉'}
        </span>
      </div>
      <div
        style={st.track}
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Self Journey progress"
      >
        <div style={{ ...st.fill, width: `${percent}%` }} />
      </div>
    </div>
  );
}

// The path's picture; if it can't load, the path's emoji shows instead so there's never a broken image.
function PathImage({ step, style, emojiSize = 44, testid }) {
  const [failed, setFailed] = useState(false);
  if (!step.image || failed) {
    return (
      <span style={{ ...style, ...st.imgFallback, fontSize: emojiSize }} aria-hidden="true" data-testid={testid} data-fallback="true">
        {step.icon}
      </span>
    );
  }
  return (
    <img
      src={step.image}
      alt=""
      loading="lazy"
      onError={() => setFailed(true)}
      style={{ ...style, objectPosition: step.imagePosition || 'center' }}
      data-testid={testid}
    />
  );
}

function Hub({ done, nextUnfinished, onClear }) {
  const [watched] = useState(readVideosWatched);
  return (
    <>
      <h1 style={st.h1} data-testid="sjr-hub-title">Your Self Journey</h1>
      <p style={st.lead}>
        Go at your own pace, in any order. Pick a page below, and come back here any time with{' '}
        <em>“My Self Journey”</em>. The whole journey takes about {TOTAL_MINUTES} minutes.
      </p>

      {nextUnfinished ? (
        <Link to={`${BASE}/${nextUnfinished.id}`} style={st.primaryLink} data-testid="sjr-start">
          {done.length === 0 ? 'Start' : 'Continue'}: {nextUnfinished.title} →
        </Link>
      ) : (
        <>
          <JourneyCelebration testid="sjr-celebration" />
          <Link to={`${BASE}/${FINISH_ID}`} style={{ display: 'block', textAlign: 'center', color: PURPLE, fontWeight: 700, padding: '10px 0', marginBottom: 12 }} data-testid="sjr-start">
            See more next steps →
          </Link>
        </>
      )}

      <p style={{ ...st.note, margin: '0 0 10px' }}>Tap a picture to open that page.</p>
      <ol style={st.tileGrid} data-testid="sjr-tiles">
        {STEPS.map((s, i) => {
          const isDone = done.includes(s.id);
          const seen = watched.includes(s.id);
          return (
            <li key={s.id}>
              <Link
                to={`${BASE}/${s.id}`}
                aria-label={`${i + 1}. ${s.title}, about ${s.minutes} minutes, ${isDone ? 'completed' : 'not started'}${seen ? ', intro video watched' : ''}`}
                style={{ ...st.tile, ...(s.alert ? st.tileAlert : null), ...(isDone ? st.tileDone : null) }}
                data-testid={`sjr-card-${s.id}`}
                data-done={isDone ? 'true' : 'false'}
                data-video-watched={seen ? 'true' : 'false'}
              >
                <span style={st.tileImgWrap}>
                  <PathImage step={s} style={st.tileImg} testid={`sjr-card-img-${s.id}`} />
                  {isDone && <span style={st.tileBadge} data-testid={`sjr-card-done-${s.id}`}>✓ Done</span>}
                  {seen && <span style={st.tileVideoBadge} data-testid={`sjr-card-video-watched-${s.id}`}>✓ Video watched</span>}
                </span>
                <span style={st.tileBody}>
                  <span style={st.tileTitle}>
                    {i + 1}. {s.title}
                  </span>
                  <span style={st.tileSummary}>{s.summary}</span>
                  <span style={st.cardMeta}>
                    ⏱ about {s.minutes} min
                    {s.assessment && s.assessment.href && (
                      <span data-testid={`sjr-card-assessment-${s.id}`}> · 📝 Assessment</span>
                    )}
                  </span>
                </span>
              </Link>
            </li>
          );
        })}
      </ol>

      {done.length > 0 && (
        <button type="button" onClick={onClear} style={st.textBtn} data-testid="sjr-clear">
          Clear my progress
        </button>
      )}
      <p style={st.note} data-testid="sjr-device-note">
        Only which pages you've finished and which intro videos you've watched is remembered, on this device only. None of your thoughts or
        answers are saved. Quick Exit erases your progress.
      </p>

      <section style={st.section} data-testid="sjr-guided">
        <h2 style={st.h2}>Want a guided version?</h2>
        <p style={{ margin: '0 0 8px' }}>
          The guided Self Journey walks you through each step with your own private notes, saved to your account.
        </p>
        <Link to={GUIDED} style={{ color: PURPLE, fontWeight: 700 }} data-testid="sjr-open-guided">
          Open the guided Self Journey →
        </Link>
      </section>

      <FoundationBanner testid="sjr-foundation-banner" />
      <Link to={`${BASE}/safety-first`} style={st.primaryLink} data-testid="sjr-hub-safety">
        Go to Safety First →
      </Link>
    </>
  );
}
// else is treated as a video file with a poster and captions beside it (same name). Never autoplays.
function IntroVideo({ step }) {
  const v = step.video;
  if (!v) return null;
  const yt = v.match(/(?:youtube\.com\/(?:watch\?v=|embed\/|shorts\/)|youtu\.be\/)([\w-]{11})/);
  const vm = v.match(/vimeo\.com\/(?:video\/)?(\d+)/);
  const src = yt
    ? `https://www.youtube-nocookie.com/embed/${yt[1]}?rel=0`
    : vm
    ? `https://player.vimeo.com/video/${vm[1]}?dnt=1`
    : null;
  const local = !src && v.startsWith('/videos/self-journey/');
  return (
    <section style={st.videoWrap} data-testid="sjr-intro-video">
      <div style={st.videoHead}>
        <h2 style={{ ...st.h2, margin: 0 }} data-testid="sjr-video-title">Watch first</h2>
        <span style={st.videoChip} data-testid="sjr-video-length">Under a minute · with captions</span>
      </div>
      <div style={st.videoBox}>
        {src ? (
          <iframe
            src={src}
            title={`${step.title} introduction video`}
            allow="encrypted-media; picture-in-picture; fullscreen"
            allowFullScreen
            style={st.video}
            data-testid="sjr-video"
          />
        ) : (
          <video
            key={step.id}
            src={v}
            poster={local ? v.replace(/\.mp4$/, '-poster.jpg') : step.image || undefined}
            controls
            playsInline
            preload="metadata"
            style={{ ...st.video, objectFit: 'cover' }}
            aria-label={`${step.title} intro video`}
            onPlay={stopReading}
            onTimeUpdate={(e) => {
              const { currentTime, duration } = e.currentTarget;
              if (duration && currentTime >= duration - 2) markVideoWatched(step.id);
            }}
            onEnded={() => markVideoWatched(step.id)}
            data-testid="sjr-video"
          >
            {local && <track kind="captions" src={v.replace(/\.mp4$/, '.vtt')} srcLang="en" label="English" default />}
          </video>
        )}
      </div>
    </section>
  );
}

function AssessmentButton({ step, testid }) {
  const a = step.assessment;
  if (!a || !a.href) return null;
  const style = { ...st.assessBtn, ...(step.alert ? { background: RED } : null) };
  const label = `📝 ${a.label} →`;
  return /^https?:/.test(a.href) ? (
    <a href={a.href} style={style} data-testid={testid}>{label}</a>
  ) : (
    <Link to={a.href} style={style} data-testid={testid}>{label}</Link>
  );
}

function AssessmentCard({ step, isDone }) {
  if (!step.assessment || !step.assessment.href) return null;
  return (
    <section style={{ ...st.assessCard, ...(step.alert ? st.assessCardAlert : null) }} data-testid="sjr-assessment-card">
      <h2 style={{ ...st.h2, ...(step.alert ? { color: RED } : null) }}>
        {isDone ? '✓ You can take this again any time' : step.video ? 'Watched the intro? Take the next step' : 'Ready? Take the next step'}
      </h2>
      <p style={{ margin: '0 0 12px' }}>
        {step.assessment.note ||
          `Complete the ${/assessment/i.test(step.title) ? step.title : `${step.title} assessment`}. It takes about ${step.minutes} minutes.`}
      </p>
      <AssessmentButton step={step} testid="sjr-assessment-btn" />
    </section>
  );
}

// What "Listen to this page" reads, in parts that light up as they're read: title, summary, sections, questions.
function pageSegments(step) {
  const segs = [
    { id: 'title', text: `${step.title}.` },
    { id: 'summary', text: step.summary },
    ...step.sections.map((sec, i) => ({ id: `sec-${i}`, text: `${sec.heading}. ${sec.body}` })),
  ];
  if (step.prompts) segs.push({ id: 'prompts', text: ['Questions to think about.', ...step.prompts].join('\n') });
  return segs;
}

// Highlights the part being read and keeps it on screen.
export function useReadAlong(stepId) {
  const [reading, setReading] = useState(null);
  const refs = useRef({});
  useEffect(() => setReading(null), [stepId]);
  useEffect(() => {
    const el = reading && refs.current[reading];
    if (!el?.scrollIntoView) return;
    const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    el.scrollIntoView({ behavior: still ? 'auto' : 'smooth', block: 'center' });
  }, [reading]);
  const mark = (id, base) => ({
    ref: (el) => { refs.current[id] = el; },
    style: reading === id ? { ...base, ...st.reading } : { ...base, transition: 'background-color .2s ease, outline-color .2s ease' },
    'data-reading': reading === id ? 'true' : 'false',
  });
  return { setReading, mark };
}

function StepPage({ step, index, isDone, onToggleDone, onCompleteAndNext, onJump, done }) {
  const prev = STEPS[index - 1];
  const next = STEPS[index + 1];
  const { setReading, mark } = useReadAlong(step.id);

  return (
    <>
      <div style={st.topNav}>
        <Link to={BASE} style={st.backLink} data-testid="sjr-back-to-hub">← My Self Journey</Link>
        <label style={st.jumpLabel}>
          <span style={st.srOnly}>Jump to a page</span>
          <select value={step.id} onChange={(e) => onJump(e.target.value)} style={st.select} data-testid="sjr-jump">
            <option value="">☰ All pages</option>
            {STEPS.map((s, i) => (
              <option key={s.id} value={s.id}>
                {i + 1}. {s.title} {done.includes(s.id) ? '✓' : ''}
              </option>
            ))}
          </select>
        </label>
      </div>

      <p style={st.stepMeta} data-testid="sjr-step-meta">
        Page {index + 1} of {STEPS.length} · ⏱ about {step.minutes} min
        {isDone && <span style={st.doneBadge} data-testid="sjr-done-badge">✓ Completed</span>}
      </p>
      {step.banner ? (
        <div style={{ margin: '4px 0 16px' }}>
          <StartWithSafetyBanner testid="sjr-safety-banner" photoSrc={step.image} />
        </div>
      ) : (
        !step.video && <PathImage step={step} style={st.heroImg} emojiSize={64} testid="sjr-step-image" />
      )}
      <IntroVideo step={step} />
      <h1 {...mark('title', st.h1)} data-testid="sjr-step-title">
        {step.title}
      </h1>
      <p {...mark('summary', st.lead)} data-testid="sjr-step-summary">{step.summary}</p>
      <div className="sjg sjr-listen-row" data-testid="sjr-page-listen-row">
        <ListenButton
          key={step.id}
          segments={pageSegments(step)}
          onSegment={setReading}
          label="Listen to this page"
          stopLabel="Stop reading"
          ariaLabel="Listen to this page"
          testid="sjr-page-listen"
          cloud
        />
        <VoiceSpeed testid="sjr-page-speed" />
      </div>
      {step.reviewed && REVIEWER && (
        <p style={st.reviewed}>
          ✓ Reviewed by {REVIEWER.name}, {REVIEWER.role} · {REVIEWER.date}
        </p>
      )}

      <AssessmentCard step={step} isDone={isDone} />

      {step.sections.length > 0 && <h2 style={{ ...st.h2, margin: '20px 0 10px' }}>Learn more</h2>}
      {step.sections.map((sec, i) => (
        <section key={sec.heading} {...mark(`sec-${i}`, step.alert ? st.sectionAlert : st.section)} data-testid={`sjr-section-${i}`}>
          <h2 style={{ ...st.h2, ...(step.alert ? { color: RED } : null) }}>{sec.heading}</h2>
          <p style={{ margin: 0 }}>{sec.body}</p>
        </section>
      ))}

      {step.prompts && (
        <section {...mark('prompts', st.section)} data-testid="sjr-section-prompts">
          <h2 style={st.h2}>Questions to think about</h2>
          <p style={{ ...st.note, marginTop: 0 }}>Just for reflection. Nothing is typed in or saved.</p>
          <ul style={st.promptList}>
            {step.prompts.map((p) => (
              <li key={p} style={{ marginBottom: 6 }}>{p}</li>
            ))}
          </ul>
        </section>
      )}

      {step.alert && <AbuseReportingNote testid="sjr-abuse-note" className="mb-3" />}
      <AssessmentButton step={step} testid="sjr-assessment-btn-bottom" />

      <div style={st.completeRow}>
        {isDone ? (
          <button type="button" onClick={onToggleDone} style={st.textBtn} data-testid="sjr-mark-not-finished">
            Mark as not finished
          </button>
        ) : (
          <button type="button" onClick={onCompleteAndNext} style={st.completeBtn} data-testid="sjr-complete">
            ✓ I've finished this page{next ? ' — next' : ' — see my next steps'}
          </button>
        )}
      </div>

      <div style={{ textAlign: 'center', marginBottom: 8 }}>
        <button type="button" onClick={() => printHandout(step)} style={st.printBtn} data-testid="sjr-print">
          🖨️ Print this page (one-page handout)
        </button>
      </div>
      <SelfJourneyHandout step={step} reviewer={step.reviewed ? REVIEWER : null} />

      <nav style={st.bottomNav} aria-label="Page navigation">
        {prev ? (
          <Link to={`${BASE}/${prev.id}`} style={st.navBtn} data-testid="sjr-prev">‹ {prev.title}</Link>
        ) : (
          <Link to={BASE} style={st.navBtn} data-testid="sjr-prev">‹ My Self Journey</Link>
        )}
        {next ? (
          <Link to={`${BASE}/${next.id}`} style={{ ...st.navBtn, textAlign: 'right' }} data-testid="sjr-next">{next.title} ›</Link>
        ) : (
          <Link to={`${BASE}/${FINISH_ID}`} style={{ ...st.navBtn, textAlign: 'right' }} data-testid="sjr-next">My next steps ›</Link>
        )}
      </nav>
    </>
  );
}

function FinishPage({ done }) {
  const remaining = STEPS.filter((s) => !done.includes(s.id));
  const allDone = remaining.length === 0;

  return (
    <>
      <div style={st.topNav}>
        <Link to={BASE} style={st.backLink} data-testid="sjr-finish-back">← My Self Journey</Link>
      </div>

      {allDone ? (
        <div data-testid="sjr-finish" data-all-done="true">
          <h1 style={{ ...st.h1, position: 'absolute', left: -9999 }} data-testid="sjr-finish-title">You finished your Self Journey</h1>
          <JourneyCelebration testid="sjr-finish-celebration" />
        </div>
      ) : (
      <div style={st.celebrate} data-testid="sjr-finish" data-all-done="false">
        <div style={{ fontSize: 44, lineHeight: 1 }} aria-hidden="true">🧭</div>
        <h1 style={{ ...st.h1, margin: '10px 0 6px' }} data-testid="sjr-finish-title">Almost there</h1>
        <p style={{ margin: 0 }}>
          {`You have ${remaining.length} page${remaining.length === 1 ? '' : 's'} left. You can finish them now, or look at your next steps first.`}
        </p>
      </div>
      )}

      {!allDone && (
        <section style={st.section}>
          <h2 style={st.h2}>Pages left</h2>
          <ul style={st.promptList}>
            {remaining.map((s) => (
              <li key={s.id} style={{ marginBottom: 6 }}>
                <Link to={`${BASE}/${s.id}`} style={{ color: PURPLE, fontWeight: 600 }} data-testid={`sjr-left-${s.id}`}>
                  {s.title}
                </Link>{' '}
                <span style={{ color: GRAY, fontSize: 14 }}>· about {s.minutes} min</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <h2 style={{ ...st.h2, marginTop: 20 }}>Your next steps</h2>
      <ul style={st.cardList}>
        {NEXT_STEPS.map((n) => {
          const external = /^https?:/.test(n.href);
          const inner = (
            <>
              <span style={st.cardIcon} aria-hidden="true">{n.icon}</span>
              <span style={{ flex: 1 }}>
                <span style={st.cardTitle}>{n.title}</span>
                <span style={st.cardSummary}>{n.text}</span>
              </span>
              <span aria-hidden="true" style={st.chevron}>›</span>
            </>
          );
          return (
            <li key={n.title}>
              {external ? (
                <a href={n.href} target="_blank" rel="noopener noreferrer" style={st.card} data-testid={`sjr-next-${n.testid}`}>{inner}</a>
              ) : (
                <Link to={n.href} style={st.card} data-testid={`sjr-next-${n.testid}`}>{inner}</Link>
              )}
            </li>
          );
        })}
      </ul>

      <FoundationBanner testid="sjr-finish-foundation-banner" finish />

      <section style={st.sectionAlert}>
        <h2 style={{ ...st.h2, color: RED }}>If safety becomes a concern</h2>
        <p style={{ margin: 0 }}>
          Things can change. You can return to{' '}
          <Link to={SAFETY_CHECK} style={{ color: RED, fontWeight: 700 }} data-testid="sjr-finish-safety">the Family check-in</Link> any time, or
          call the National DV Hotline at <a href="tel:18007997233" style={{ color: RED, fontWeight: 700 }} data-testid="sjr-finish-dv">1-800-799-7233</a>.
        </p>
      </section>

      <p style={{ ...st.note, textAlign: 'center' }}>
        You can come back and review any page of your Self Journey whenever you like.
      </p>
    </>
  );
}

const st = {
  page: {
    minHeight: '100vh',
    background: '#FFFFFF',
    color: '#1F1A2E',
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
    lineHeight: 1.6,
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 12,
    padding: '10px 16px',
    background: PURPLE,
    position: 'sticky',
    top: 0,
    zIndex: 30, // above the Journey Guide sheet so Quick Exit always stays reachable
  },
  brand: { color: '#FFFFFF', fontWeight: 700, fontSize: 17, textDecoration: 'none' },
  exitBtn: {
    background: RED, color: '#FFFFFF', border: 'none', borderRadius: 8,
    padding: '10px 14px', fontWeight: 700, fontSize: 15, cursor: 'pointer', minHeight: 44, flexShrink: 0,
  },
  helpBar: { background: RED_LIGHT, color: RED, fontSize: 13, padding: '6px 16px', textAlign: 'center' },
  helpLink: { color: RED, fontWeight: 700 },
  progressWrap: { maxWidth: 680, margin: '0 auto', padding: '14px 16px 0' },
  progressText: {
    display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 4,
    fontSize: 14, color: GRAY, marginBottom: 6,
  },
  track: { height: 10, background: '#E9E3F4', borderRadius: 99, overflow: 'hidden' },
  fill: { height: '100%', background: PURPLE, borderRadius: 99, transition: 'width 0.4s ease' },
  main: { maxWidth: 680, margin: '0 auto', padding: '20px 16px 40px' },
  h1: { color: PURPLE, fontSize: 28, lineHeight: 1.25, margin: '0 0 8px' },
  h2: { color: PURPLE, fontSize: 19, margin: '0 0 6px' },
  lead: { fontSize: 17, margin: '0 0 18px' },
  note: { fontSize: 14, color: GRAY },
  primaryLink: {
    display: 'block', textAlign: 'center', background: PURPLE, color: '#FFFFFF', borderRadius: 10,
    padding: '14px 16px', fontWeight: 700, fontSize: 17, textDecoration: 'none', margin: '8px 0 20px',
  },
  cardList: { listStyle: 'none', padding: 0, margin: '0 0 16px', display: 'grid', gap: 10 },
  card: {
    display: 'flex', alignItems: 'center', gap: 12, padding: 14, borderRadius: 12,
    borderWidth: 2, borderStyle: 'solid', borderColor: '#E2DAF0', textDecoration: 'none', color: 'inherit', background: '#FFFFFF',
  },
  cardIcon: { fontSize: 26, width: 34, textAlign: 'center', flexShrink: 0 },
  cardTitle: { display: 'block', fontWeight: 700, color: PURPLE, fontSize: 17 },
  cardSummary: { display: 'block', fontSize: 15 },
  cardMeta: { display: 'block', fontSize: 13, color: GRAY, marginTop: 2 },
  chevron: { fontSize: 28, color: PURPLE, flexShrink: 0 },
  topNav: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    gap: 10, flexWrap: 'wrap', marginBottom: 14,
  },
  backLink: { color: PURPLE, fontWeight: 700, textDecoration: 'none', padding: '8px 0', minHeight: 44, display: 'inline-flex', alignItems: 'center' },
  jumpLabel: { flex: '0 1 220px' },
  select: {
    width: '100%', minHeight: 44, borderRadius: 8, border: `2px solid #D9D2E9`,
    padding: '8px 10px', fontSize: 15, background: '#FFFFFF', color: '#1F1A2E',
  },
  srOnly: { position: 'absolute', width: 1, height: 1, overflow: 'hidden', clip: 'rect(0 0 0 0)' },
  stepMeta: { fontSize: 14, color: GRAY, margin: '0 0 4px', display: 'flex', flexWrap: 'wrap', gap: 8, alignItems: 'center' },
  doneBadge: { background: PURPLE_LIGHT, color: PURPLE, fontWeight: 700, borderRadius: 99, padding: '2px 10px', fontSize: 13 },
  section: { background: PURPLE_LIGHT, borderRadius: 12, padding: 16, marginBottom: 12 },
  sectionAlert: { background: RED_LIGHT, border: `1px solid #F3B8B2`, borderRadius: 12, padding: 16, marginBottom: 12 },
  promptList: { paddingLeft: 20, margin: '8px 0 0' },
  completeRow: { margin: '20px 0 8px', textAlign: 'center' },
  completeBtn: {
    width: '100%', background: '#FFFFFF', color: PURPLE, border: `2px solid ${PURPLE}`, borderRadius: 10,
    padding: '13px 16px', fontSize: 16, fontWeight: 700, cursor: 'pointer', minHeight: 48,
  },
  textBtn: {
    background: 'none', border: 'none', color: GRAY, textDecoration: 'underline',
    cursor: 'pointer', fontSize: 15, padding: 8, minHeight: 44,
  },
  // The part of the page being read aloud.
  reading: {
    background: '#FFF6D6', outline: `3px solid ${PURPLE}`, outlineOffset: 3, borderRadius: 12,
    transition: 'background-color .2s ease, outline-color .2s ease',
  },
  printBtn: {
    background: PURPLE_LIGHT, color: PURPLE, border: '1px solid #E2DAF0', borderRadius: 99,
    padding: '10px 16px', fontSize: 15, fontWeight: 600, cursor: 'pointer', minHeight: 44,
  },
  bottomNav: {
    display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10,
    borderTop: '1px solid #EEE9F6', paddingTop: 16, marginTop: 8,
  },
  navBtn: {
    color: PURPLE, fontWeight: 600, textDecoration: 'none', padding: '10px 4px', minHeight: 44,
    display: 'block', fontSize: 15,
  },
  footer: { borderTop: '1px solid #EEE9F6', padding: 16, fontSize: 14, color: GRAY, textAlign: 'center' },
  footerLink: { color: PURPLE },
  videoWrap: { margin: '4px 0 18px', background: '#FFFFFF', border: '1px solid #E5E0EE', borderRadius: 16, padding: 12, boxShadow: '0 1px 3px rgba(61,26,120,0.08)' },
  videoHead: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' },
  videoChip: { fontSize: 13, fontWeight: 700, color: '#4B4567', background: PURPLE_LIGHT, borderRadius: 999, padding: '3px 10px' },
  videoBox: { position: 'relative', width: '100%', aspectRatio: '16 / 9', borderRadius: 12, overflow: 'hidden', background: '#000000', marginTop: 8 },
  video: { position: 'absolute', inset: 0, width: '100%', height: '100%', border: 0 },
  assessCard: { background: PURPLE_LIGHT, borderWidth: 2, borderStyle: 'solid', borderColor: PURPLE, borderRadius: 14, padding: 16, margin: '4px 0 16px' },
  assessCardAlert: { background: RED_LIGHT, borderColor: RED },
  assessBtn: {
    display: 'block', textAlign: 'center', background: PURPLE, color: '#FFFFFF', borderRadius: 10,
    padding: '14px 16px', fontWeight: 700, fontSize: 17, textDecoration: 'none', minHeight: 48, boxSizing: 'border-box', margin: '8px 0',
  },
  tileGrid: {
    listStyle: 'none', padding: 0, margin: '0 0 16px', display: 'grid', gap: 12,
    gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))',
  },
  tile: {
    display: 'flex', flexDirection: 'column', height: '100%', borderRadius: 14, overflow: 'hidden',
    borderWidth: 2, borderStyle: 'solid', borderColor: '#E2DAF0', background: '#FFFFFF', color: 'inherit', textDecoration: 'none',
    boxShadow: '0 1px 3px rgba(61, 26, 120, 0.08)',
  },
  tileAlert: { borderColor: '#F3B8B2' },
  tileDone: { borderColor: PURPLE },
  tileImgWrap: { position: 'relative', display: 'block' },
  tileImg: { display: 'block', width: '100%', aspectRatio: '4 / 3', objectFit: 'cover', background: PURPLE_LIGHT },
  tileVideoBadge: {
    position: 'absolute', bottom: 8, left: 8, background: '#FFFFFF', color: PURPLE, border: `1px solid ${PURPLE}`,
    fontSize: 12, fontWeight: 700, borderRadius: 99, padding: '2px 8px',
  },
  tileBadge: {
    position: 'absolute', top: 8, right: 8, background: PURPLE, color: '#FFFFFF',
    fontSize: 12, fontWeight: 700, borderRadius: 99, padding: '3px 9px',
  },
  tileBody: { display: 'flex', flexDirection: 'column', gap: 2, padding: '10px 12px 12px', flex: 1 },
  tileTitle: { fontWeight: 700, color: PURPLE, fontSize: 16, lineHeight: 1.3 },
  tileSummary: { fontSize: 14, lineHeight: 1.4 },
  heroImg: {
    display: 'block', width: '100%', aspectRatio: '16 / 9', objectFit: 'cover',
    borderRadius: 14, margin: '4px 0 14px', background: PURPLE_LIGHT,
  },
  imgFallback: { display: 'flex', alignItems: 'center', justifyContent: 'center', background: PURPLE_LIGHT },
  celebrate: {
    textAlign: 'center', background: PURPLE_LIGHT, border: `2px solid ${PURPLE}`,
    borderRadius: 14, padding: '22px 16px', marginBottom: 16,
  },
  reviewed: {
    fontSize: 14, color: PURPLE, background: PURPLE_LIGHT, borderRadius: 8,
    padding: '6px 10px', margin: '-8px 0 16px', display: 'inline-block',
  },
};
