import { useRef, useState } from "react";

import HighConcernOverlay from "../../components/HighConcernOverlay";
import { QuestionRow } from "../../components/safety/SafetyAssessmentPrimitives";
import { SECTION_1, SECTION_2 } from "../safetyFirst/safetyScreenData";

const PARTS = [
  { key: "s1", title: "Has the other parent ever…", hint: "Answer for any time in your relationship.", questions: SECTION_1 },
  { key: "s2", title: "Communicating with the other parent", hint: "Think about how things are right now.", questions: SECTION_2 },
];

// Any "yes" in part 1 is a flagged answer. "I'd rather not answer" never counts.
export const isConcern = (s1) => SECTION_1.some((q) => s1[q.id] === "yes");

function Finished({ onRetake }) {
  return (
    <div data-testid="sj30-safety-done" className="flex flex-col gap-1.5 rounded-[10px] bg-[#F7F4FD] p-3 text-[13px] text-[#4A4358]">
      <div className="text-sm font-extrabold text-[#221C30]">Safety check finished</div>
      <div>Your answers weren't saved. Only whether concerns came up is kept, privately, on your account.</div>
      <button type="button" onClick={onRetake} data-testid="sj30-safety-retake" className="min-h-[44px] self-start text-sm font-bold text-[#5B3FA0]">
        Take the check again
      </button>
    </div>
  );
}

// Today's Safety First (36 questions) inside the journey: answers stay in this screen's memory, only clear / concern goes back.
export function JourneySafetyCheck({ status, onResult }) {
  const [part, setPart] = useState(status && status !== "none" ? PARTS.length : 0);
  const [answers, setAnswers] = useState({ s1: {}, s2: {} });
  const [missing, setMissing] = useState([]);
  const [overlay, setOverlay] = useState(null);
  const warned = useRef(new Set());
  const top = useRef(null);

  if (part === PARTS.length) {
    return <Finished onRetake={() => { setAnswers({ s1: {}, s2: {} }); warned.current = new Set(); setPart(0); }} />;
  }
  const sec = PARTS[part];
  const answer = (q) => (v) => {
    setAnswers((a) => ({ ...a, [sec.key]: { ...a[sec.key], [q.id]: v } }));
    setMissing((m) => m.filter((id) => id !== q.id));
    if (v === "yes" && q.high && !warned.current.has(q.id)) {
      warned.current.add(q.id);
      setOverlay({ key: sec.key, id: q.id });
    }
  };
  const next = () => {
    const left = sec.questions.filter((q) => !answers[sec.key][q.id]).map((q) => q.id);
    if (left.length) {
      setMissing(left);
      document.querySelector(`[data-testid="question-${left[0]}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    if (part === PARTS.length - 1) onResult(isConcern(answers.s1) ? "concern" : "clear");
    setPart(part + 1);
    top.current?.scrollIntoView({ block: "start" });
  };
  const changeAnswer = () => {
    if (overlay) {
      setAnswers((a) => {
        const { [overlay.id]: _cleared, ...rest } = a[overlay.key];
        return { ...a, [overlay.key]: rest };
      });
    }
    setOverlay(null);
  };

  return (
    <div ref={top} className="flex flex-col gap-3" data-testid={`sj30-safety-part-${sec.key}`}>
      <div className="flex justify-between text-xs font-bold text-[#5E5672]">
        <span>Part {part + 1} of {PARTS.length}</span>
        <span data-testid="sj30-safety-answered">{Object.keys(answers[sec.key]).length} of {sec.questions.length} answered</span>
      </div>
      <div>
        <div className="text-sm font-extrabold">{sec.title}</div>
        <div className="text-xs text-[#5E5672]">{sec.hint} Your answers stay on this screen and are never saved.</div>
      </div>
      {sec.questions.map((q, i) => (
        <QuestionRow key={q.id} idx={i} question={q} value={answers[sec.key][q.id]} onChange={answer(q)} highConcern={!!q.high} missing={missing.includes(q.id)} />
      ))}
      {missing.length > 0 && (
        <p role="alert" data-testid="sj30-safety-missing" className="rounded-xl bg-[#FEF3F2] px-3 py-2 text-sm font-semibold text-[#B42318]">
          Please answer every question. &ldquo;I&rsquo;d rather not answer&rdquo; is always fine.
        </p>
      )}
      <div className="flex gap-2">
        {part > 0 && (
          <button type="button" onClick={() => setPart(part - 1)} data-testid="sj30-safety-prev" className="min-h-[48px] rounded-xl border-[1.5px] border-[#D8D0EA] px-4 text-sm font-extrabold text-[#3E2A78]">
            Back
          </button>
        )}
        <button type="button" onClick={next} data-testid="sj30-safety-next" className="min-h-[48px] flex-1 rounded-xl bg-[#5B3FA0] text-sm font-extrabold text-white">
          {part === PARTS.length - 1 ? "Finish the safety check" : "Next part"}
        </button>
      </div>
      <HighConcernOverlay open={!!overlay} onContinue={() => setOverlay(null)} onClose={changeAnswer} />
    </div>
  );
}
