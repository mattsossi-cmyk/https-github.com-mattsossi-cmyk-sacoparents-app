import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import HighConcernOverlay from "../../components/HighConcernOverlay";
import { AbuseReportingNote } from "../../components/privacy/AbuseReportingNote";
import { useEscQuickExit } from "../../lib/useEscQuickExit";
import { QuestionRow, StepHeader } from "../../components/safety/SafetyAssessmentPrimitives";
import { leaveNow, markJourneyStepDone } from "../SelfJourney";
import { SECTION_1, SECTION_2, scoreScreen } from "./safetyScreenData";
import { SafetyResult } from "./SafetyResult";

const SECTIONS = [
  { key: "s1", title: "Section 1 of 2: Has the other parent ever…", subtitle: "Answer for any time in your relationship.", questions: SECTION_1 },
  { key: "s2", title: "Section 2 of 2: Communicating with the other parent", subtitle: "Think about how things are right now.", questions: SECTION_2 },
];
const PRIMARY = "w-full min-h-[48px] rounded-full bg-[#3D1A78] px-5 text-base font-bold text-white transition-colors hover:bg-[#2d105e]";

// Safety First check-in: answers live only in this page's memory. Never saved, shown to anyone, or sent anywhere.
export default function SafetyFirstCheckin() {
  const [stage, setStage] = useState(-1);
  const [answers, setAnswers] = useState({ s1: {}, s2: {} });
  const [missing, setMissing] = useState([]);
  const [overlay, setOverlay] = useState(false);
  const warned = useRef(new Set());
  const [result, setResult] = useState(null);
  useEscQuickExit(leaveNow);

  useEffect(() => window.scrollTo(0, 0), [stage, result]);

  const section = SECTIONS[stage];
  const answer = (key, q) => (v) => {
    setAnswers((a) => ({ ...a, [key]: { ...a[key], [q.id]: v } }));
    setMissing((m) => m.filter((id) => id !== q.id));
    if (v === "yes" && q.high && !warned.current.has(q.id)) {
      warned.current.add(q.id);
      setOverlay(true);
    }
  };
  const next = () => {
    const left = section.questions.filter((q) => !answers[section.key][q.id]).map((q) => q.id);
    if (left.length) {
      setMissing(left);
      document.querySelector(`[data-testid="question-${left[0]}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    if (stage + 1 < SECTIONS.length) setStage(stage + 1);
    else {
      setResult(scoreScreen(answers.s1, answers.s2));
      markJourneyStepDone("safety-first");
    }
  };
  const startOver = () => {
    setAnswers({ s1: {}, s2: {} });
    setResult(null);
    setMissing([]);
    warned.current = new Set();
    setStage(-1);
  };

  return (
    <div className="min-h-screen bg-[#f7f4fd] pb-16 text-[#1A1330]" data-testid="safety-first-checkin">
      <header className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-[#f1ecfc] bg-white px-4 py-2.5">
        <Link to="/self-journey/safety-first" data-testid="sfc-back" className="inline-flex min-h-[44px] items-center text-sm font-bold text-[#3d1f80]">
          ← My Self Journey
        </Link>
        <button type="button" onClick={leaveNow} data-testid="sfc-quick-exit" className="min-h-[44px] rounded-full bg-[#b42318] px-4 text-[0.95rem] font-bold text-white">
          Quick Exit <span aria-hidden="true">✕</span>
        </button>
      </header>
      <div role="note" className="bg-[#FEF3F2] px-4 py-1.5 text-center text-[13px] text-[#B42318]" data-testid="sfc-help-bar">
        In danger? <a href="tel:911" className="font-bold underline">Call 911</a> · DV <a href="tel:18007997233" className="font-bold underline">1-800-799-7233</a> · Text START to 88788 ·{" "}
        <a href="tel:988" className="font-bold underline">988 Suicide &amp; Crisis Lifeline</a>
      </div>
      <main className="mx-auto max-w-xl space-y-4 px-4 py-5">
        {result ? (
          <SafetyResult result={result} onStartOver={startOver} />
        ) : stage < 0 ? (
          <Intro onStart={() => setStage(0)} />
        ) : (
          <>
            <StepHeader step={stage} total={SECTIONS.length} title={section.title} subtitle={section.subtitle} />
            <div className="space-y-3" data-testid={`sfc-section-${section.key}`}>
              {section.questions.map((q, i) => (
                <QuestionRow
                  key={q.id}
                  idx={i}
                  question={q}
                  value={answers[section.key][q.id]}
                  onChange={answer(section.key, q)}
                  highConcern={!!q.high}
                  missing={missing.includes(q.id)}
                />
              ))}
            </div>
            {missing.length > 0 && (
              <p className="text-sm font-semibold text-[#9A3A23]" data-testid="sfc-missing">
                Please answer every question. &ldquo;I&rsquo;d rather not answer&rdquo; is always fine.
              </p>
            )}
            <button type="button" onClick={next} className={PRIMARY} data-testid="sfc-next">
              {stage + 1 < SECTIONS.length ? "Next section →" : "See my result →"}
            </button>
            <button type="button" onClick={() => setStage(stage - 1)} className="w-full min-h-[44px] text-sm font-semibold text-[#4B4567] underline" data-testid="sfc-prev">
              Back
            </button>
          </>
        )}
      </main>
      <HighConcernOverlay open={overlay} onContinue={() => setOverlay(false)} onClose={() => setOverlay(false)} />
    </div>
  );
}

function Intro({ onStart }) {
  return (
    <div className="space-y-4" data-testid="sfc-intro">
      <AbuseReportingNote testid="sfc-abuse-note" />
      <h1 className="text-3xl font-bold text-[#3D1A78]">Safety First check-in</h1>
      <p className="text-base">
        A private Family Violence &amp; Communication Safety Screen: {SECTION_1.length + SECTION_2.length} questions, about 10 minutes. It helps you see what kind of
        contact with the other parent may be safe right now.
      </p>
      <p className="rounded-2xl border border-[#D9D1EA] bg-white p-4 text-sm" data-testid="sfc-private-note">
        <strong>Your answers stay on your own screen.</strong> They are never saved, shown to anyone else, or sent anywhere, and they disappear when you
        leave or refresh this page or use Quick Exit. If someone checks your phone or computer, consider using a device they can&apos;t see.
      </p>
      <button type="button" onClick={onStart} className={PRIMARY} data-testid="sfc-start">
        Start the check-in →
      </button>
    </div>
  );
}
