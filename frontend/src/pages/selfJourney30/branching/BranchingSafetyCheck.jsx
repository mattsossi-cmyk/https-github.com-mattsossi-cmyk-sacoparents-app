import { useEffect, useMemo, useState } from "react";

import { useAuth } from "../../../context/AuthContext";
import { api } from "../../../lib/api";
import { ContactScreen, NoteScreen } from "./Closing";
import { needsContact, onlyVisible, visibleIds } from "./flow";
import { Emergency, Gate, Later, Privacy, Question } from "./Screens";

function Finished({ onRetake }) {
  return (
    <div data-testid="sj30-safety-done" className="flex flex-col gap-1.5 rounded-[10px] bg-[#F7F4FD] p-3 text-[13px] text-[#4A4358]">
      <div className="text-sm font-extrabold text-[#221C30]">Thank you. Your safety check is finished.</div>
      <div>The other parent never sees your answers, or whether you took this check.</div>
      <button type="button" onClick={onRetake} data-testid="sj30-safety-retake" className="min-h-[44px] self-start text-sm font-bold text-[#5B3FA0]">
        Take the check again
      </button>
    </div>
  );
}

// The approved branching safety check: gate, privacy note, one question per screen, closing questions.
// Answers stay in this screen until the end; the server decides the tier and keeps answers only when they need review.
export function BranchingSafetyCheck({ status, onResult }) {
  const { user } = useAuth();
  const [set, setSet] = useState(null);
  // "Not now" saves nothing: coming back later simply starts at this gate again.
  const [phase, setPhase] = useState(status && status !== "none" ? "done" : "gate");
  const [answers, setAnswers] = useState({});
  const [i, setI] = useState(0);
  const [note, setNote] = useState("");
  const [contact, setContact] = useState({});
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/self-journey/safety-check/questions").then((r) => setSet(r.data)).catch(() => setErr("load")); }, []);
  const ids = useMemo(() => (set ? visibleIds(set, answers) : []), [set, answers]);

  const submit = async (c) => {
    setPhase("sending");
    try {
      const { data } = await api.post(`/self-journey/${encodeURIComponent(user.user_id)}/safety-check`,
        { answers: onlyVisible(set, answers), note: note || null, contact: c });
      onResult(data.safety);
      setPhase("done");
    } catch { setErr("send"); setPhase(needsContact(set, answers) ? "e2" : "e1"); }
  };
  const restart = () => { setAnswers({}); setI(0); setNote(""); setContact({}); setPhase("gate"); };

  if (phase === "done") return <Finished onRetake={restart} />;
  if (phase === "later") return <Later onReady={() => setPhase("gate")} />;
  if (phase === "gate") return <Gate onYes={() => setPhase("privacy")} onLater={() => setPhase("later")} />;
  if (err === "load" || !set) return <p className="text-sm text-[#5E5672]" data-testid="sjb-loading">{err ? "Couldn't load the check. Please refresh." : "Loading…"}</p>;
  if (phase === "privacy") return <Privacy onNext={() => setPhase("q")} />;
  if (phase === "emergency") return <Emergency onNext={() => { setI(1); setPhase("q"); }} />;
  if (phase === "e1") return <NoteScreen value={note} onBack={() => { setI(ids.length - 1); setPhase("q"); }}
    onNext={(v) => { setNote(v); if (needsContact(set, answers)) setPhase("e2"); else submit({}); }} />;
  if (phase === "e2") return <ContactScreen channels={set.channels} value={contact} onBack={() => setPhase("e1")}
    onNext={(c) => { setContact(c); submit(c); }} />;
  if (phase === "sending") return <p className="text-sm text-[#5E5672]" data-testid="sjb-sending">Saving…</p>;

  const q = set.questions.find((x) => x.id === ids[i]);
  const pick = (v) => {
    const next = { ...answers, [q.id]: v };
    setAnswers(next);
    setErr("");
    if (q.emergency_on?.includes(v)) { setPhase("emergency"); return; }
    if (i + 1 < visibleIds(set, next).length) setI(i + 1); else setPhase("e1");
  };
  return (
    <>
      {err === "send" && <p role="alert" className="mb-2 text-sm font-semibold text-[#B42318]">Couldn&rsquo;t save just now. Please try again.</p>}
      <Question q={q} n={i + 1} value={answers[q.id]} onPick={pick} onBack={i > 0 ? () => setI(i - 1) : null}
        options={[...set.kinds[q.kind], [set.skip, "Prefer not to answer"]]} />
    </>
  );
}
