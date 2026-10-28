import { useEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";

import HighConcernOverlay from "../../components/HighConcernOverlay";
import { useEscQuickExit } from "../../lib/useEscQuickExit";
import { QuestionRow } from "../../components/safety/SafetyAssessmentPrimitives";
import { leaveNow, markJourneyStepDone } from "../SelfJourney";
import { SECTION_1, SECTION_2, scoreScreen } from "./safetyScreenData";
import { SafetyChrome } from "./SafetyChrome";
import { PRIMARY_BTN, SafetyIntro } from "./SafetyIntro";
import { SafetyResult } from "./SafetyResult";

const SECTIONS = [
  { key: "s1", title: "Has the other parent ever…", subtitle: "Answer for any time in your relationship.", questions: SECTION_1 },
  { key: "s2", title: "Communicating with the other parent", subtitle: "Think about how things are right now.", questions: SECTION_2 },
];

function SectionHeader({ stage, answered, total, title, subtitle }) {
  const pct = Math.round((answered / total) * 100);
  return (
    <div className="space-y-3" data-testid="sfc-section-header">
      <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-[#6E678E]">
        <span data-testid="sfc-section-count">Section {stage + 1} of {SECTIONS.length}</span>
        <span data-testid="sfc-answered">{answered} of {total} answered</span>
      </div>
      <div className="h-2 overflow-hidden rounded-full bg-[#E9E2F7]" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Answered in this section">
        <div className="h-full rounded-full bg-[#3D1A78] transition-[width] duration-300" style={{ width: `${pct}%` }} />
      </div>
      <h1 className="text-xl font-bold tracking-tight text-[#1A1330] sm:text-2xl" data-testid="sfc-section-title">{title}</h1>
      <p className="text-sm text-[#5A5378]">{subtitle}</p>
    </div>
  );
}

// Safety First check-in: answers live only in this page's memory. Never saved, shown to anyone, or sent anywhere.
export default function SafetyFirstCheckin() {
  const [stage, setStage] = useState(-1);
  const [answers, setAnswers] = useState({ s1: {}, s2: {} });
  const [missing, setMissing] = useState([]);
  const [overlay, setOverlay] = useState(null); // the high-concern question just answered Yes
  const [result, setResult] = useState(null);
  const warned = useRef(new Set());
  useEscQuickExit(leaveNow);

  useEffect(() => window.scrollTo(0, 0), [stage, result]);

  const section = SECTIONS[stage];
  const answer = (key, q) => (v) => {
    setAnswers((a) => ({ ...a, [key]: { ...a[key], [q.id]: v } }));
    setMissing((m) => m.filter((id) => id !== q.id));
    if (v === "yes" && q.high && !warned.current.has(q.id)) {
      warned.current.add(q.id);
      setOverlay({ key, id: q.id });
    }
  };
  const next = () => {
    const left = section.questions.filter((q) => !answers[section.key][q.id]).map((q) => q.id);
    if (left.length) {
      setMissing(left);
      document.querySelector(`[data-testid="question-${left[0]}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    if (stage + 1 < SECTIONS.length) return setStage(stage + 1);
    setResult(scoreScreen(answers.s1, answers.s2));
    markJourneyStepDone("safety-first");
  };
  // "Change my answer" clears that Yes so the parent can pick again.
  const changeAnswer = () => {
    if (overlay) {
      setAnswers((a) => {
        const { [overlay.id]: _cleared, ...rest } = a[overlay.key];
        return { ...a, [overlay.key]: rest };
      });
    }
    setOverlay(null);
  };
  const startOver = () => {
    setAnswers({ s1: {}, s2: {} });
    setResult(null);
    setMissing([]);
    warned.current = new Set();
    setStage(-1);
  };

  return (
    <div className="min-h-screen bg-[#F7F4FD] pb-16 text-[#1A1330]" data-testid="safety-first-checkin">
      <SafetyChrome />
      <main className="mx-auto max-w-xl space-y-4 px-4 py-6">
        {result ? (
          <SafetyResult result={result} onStartOver={startOver} />
        ) : stage < 0 ? (
          <SafetyIntro onStart={() => setStage(0)} />
        ) : (
          <div key={section.key} className="space-y-4 animate-in fade-in duration-300">
            <SectionHeader stage={stage} answered={Object.keys(answers[section.key]).length} total={section.questions.length} title={section.title} subtitle={section.subtitle} />
            <div className="space-y-3" data-testid={`sfc-section-${section.key}`}>
              {section.questions.map((q, i) => (
                <QuestionRow key={q.id} idx={i} question={q} value={answers[section.key][q.id]} onChange={answer(section.key, q)}
                  highConcern={!!q.high} missing={missing.includes(q.id)} />
              ))}
            </div>
            {missing.length > 0 && (
              <p role="alert" className="rounded-xl bg-[#FEF3F2] px-3 py-2 text-sm font-semibold text-[#B42318]" data-testid="sfc-missing">
                Please answer every question. &ldquo;I&rsquo;d rather not answer&rdquo; is always fine.
              </p>
            )}
            <button type="button" onClick={next} className={PRIMARY_BTN} data-testid="sfc-next">
              {stage + 1 < SECTIONS.length ? "Next section" : "See my result"} <ArrowRight size={18} aria-hidden="true" />
            </button>
            <button type="button" onClick={() => setStage(stage - 1)} className="inline-flex w-full min-h-[44px] items-center justify-center gap-1.5 text-sm font-semibold text-[#4B4567] underline" data-testid="sfc-prev">
              <ArrowLeft size={15} aria-hidden="true" /> Back
            </button>
          </div>
        )}
      </main>
      <HighConcernOverlay open={!!overlay} onContinue={() => setOverlay(null)} onClose={changeAnswer} />
    </div>
  );
}
