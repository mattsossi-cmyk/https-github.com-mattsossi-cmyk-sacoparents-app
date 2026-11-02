import { useEffect, useState } from "react";

import { useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";
import { useCoparentingDone } from "../portal/selfJourney/useCoparentingDone";

// Draft short check: one question per section of today's 67-question assessment, word for word, saved the same way
// so the co-parenting report and next steps keep working. Shown only when an admin turns it on.
export const SHORT_IDS = ["s1q3", "s2q1", "s3q1", "s4q7", "s5q5", "s6q5", "s7q6", "s8q1", "s9q3", "s10q6"];
export const MIN_ANSWERS = 8; // parents may skip up to 2 of the 10
// "Not applicable" counts as answered (not a skip) and isn't saved as a score.
export const NA_IDS = ["s7q6"];
const NA = "na";

export function ShortCoParentingCheck({ onComplete, done }) {
  const { user } = useAuth();
  const [qs, setQs] = useState([]);
  const [scale, setScale] = useState([]);
  const [answers, setAnswers] = useState({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const finished = useCoparentingDone(user?.user_id, busy);
  useEffect(() => {
    api.get("/coparenting/schema").then(({ data }) => {
      const all = Object.fromEntries(data.sections.flatMap((s) => s.questions.map((q) => [q.id, q])));
      setQs(SHORT_IDS.map((id) => all[id]).filter(Boolean));
      setScale(data.response_scale);
    }).catch(() => setErr("Couldn't load the questions. Please refresh."));
  }, []);

  const save = async () => {
    setBusy(true); setErr("");
    try {
      await api.post("/coparenting/answers/bulk", { answers: Object.fromEntries(Object.entries(answers).filter(([, v]) => v !== NA)) });
      await api.post("/coparenting/complete");
      await api.post("/coparenting/report/generate").catch(() => {});
      onComplete({ completed: true, short: true });
    } catch { setErr("Couldn't save just now. Please try again."); }
    setBusy(false);
  };

  if ((finished || done) && !busy) {
    return (
      <div data-testid="sj30-cp-done" className="rounded-[10px] bg-[#EEF7F1] px-3 py-2.5 text-sm font-bold text-[#1D6B40]">
        Finished ✓ Your co-parenting check is saved on your account.
      </div>
    );
  }
  return (
    <div className="flex flex-col gap-3.5 rounded-[14px] border border-[#E3DCF3] p-4" data-testid="sj30-cp-short">
      <div className="text-[15px] font-extrabold">Co-Parenting Check</div>
      <div className="text-[13px] text-[#5E5672]">10 quick questions. Tap how often each is true. Answer at least {MIN_ANSWERS}; you can skip up to {SHORT_IDS.length - MIN_ANSWERS} that don&rsquo;t apply. Only you see your answers.</div>
      {qs.map((q, n) => (
        <div key={q.id} className="flex flex-col gap-1.5" data-testid={`sj30-cp-q-${q.id}`}>
          <div className="text-sm font-bold">{n + 1}. {q.prompt}</div>
          <div className="flex flex-wrap gap-1.5">
            {scale.concat(NA_IDS.includes(q.id) ? [{ value: NA, label: "Not applicable" }] : []).map((o) => (
              <button key={o.value} type="button" aria-pressed={answers[q.id] === o.value} data-testid={`sj30-cp-q-${q.id}-${o.value}`}
                onClick={() => setAnswers((a) => ({ ...a, [q.id]: o.value }))}
                className={`min-h-[40px] rounded-full border-[1.5px] px-3 text-[13px] font-bold ${answers[q.id] === o.value ? "border-[#5B3FA0] bg-[#5B3FA0] text-white" : "border-[#D8D0EA] bg-white text-[#3E2A78]"}`}>
                {o.label}
              </button>
            ))}
          </div>
        </div>
      ))}
      {err && <p role="alert" className="text-sm font-semibold text-[#B42318]" data-testid="sj30-cp-error">{err}</p>}
      <button type="button" disabled={busy || Object.keys(answers).length < MIN_ANSWERS} onClick={save} data-testid="sj30-cp-save"
        className="min-h-[48px] rounded-xl bg-[#5B3FA0] text-[15px] font-extrabold text-white disabled:opacity-40">
        {busy ? "Saving…" : Object.keys(answers).length < MIN_ANSWERS ? `Answer at least ${MIN_ANSWERS} to save (${Object.keys(answers).length} of ${SHORT_IDS.length} so far)` : "Save my answers"}
      </button>
    </div>
  );
}
