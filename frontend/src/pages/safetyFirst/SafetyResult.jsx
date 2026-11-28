import { Link } from "react-router-dom";
import { Check, MessageSquare, Phone, RotateCcw, ShieldCheck } from "lucide-react";

import { BackToSelfJourney } from "../../components/BackToSelfJourney";
import ListenButton, { speechSupported } from "../selfJourneyGuide/ListenButton";
import { useReadAlong } from "../SelfJourney";

const TONES = {
  danger: "border-[#FECDCA] bg-[#FEF3F2] [--accent:#B42318]",
  warning: "border-[#FEDF89] bg-[#FFFAEB] [--accent:#D97706]",
  info: "border-[#B9E6FE] bg-[#F0F9FF] [--accent:#0284C7]",
  ok: "border-[#A6F4C5] bg-[#ECFDF3] [--accent:#12B76A]",
};
const PILL = "inline-flex min-h-[44px] items-center gap-2 rounded-full border border-[#E9E2F7] bg-white px-4 text-sm font-bold text-[#3D1A78] transition-colors hover:bg-[#F4EFFB]";
const LISTEN = `${PILL} [&.is-on]:bg-[#3D1A78] [&.is-on]:text-white`;
const HELP_TEXT = "Help is available any time. Trained advocates at the National Domestic Violence Hotline can help with safety planning, shelters and local resources. Call 1-800-799-7233, or text START to 88788. If you are in danger, call 911. If you are struggling, call or text 988.";

function segments(result) {
  return [
    { id: "card", text: `Your result. ${result.title}. ${result.headline} ${result.summary}` },
    ...result.recommendations.map((r, i) => ({ id: `rec-${i}`, text: `${i === 0 ? "What may help. " : ""}${r}` })),
    { id: "help", text: HELP_TEXT },
  ];
}

function Resources({ mark }) {
  return (
    <section data-testid="sfc-resources" {...mark("help", {})} className="space-y-3 rounded-2xl border border-[#E9E2F7] bg-white p-4 text-sm text-[#4B4567]">
      <h2 className="text-base font-bold text-[#1A1330]">Help is available any time</h2>
      <p>Trained advocates at the National Domestic Violence Hotline can help with safety planning, shelters and local resources.</p>
      <div className="flex flex-wrap gap-2">
        <a href="tel:18007997233" className={PILL} data-testid="sfc-call-ndv"><Phone size={16} aria-hidden="true" /> 800-799-7233</a>
        <a href="sms:88788?&body=START" className={PILL} data-testid="sfc-text-start"><MessageSquare size={16} aria-hidden="true" /> Text START to 88788</a>
        <a href="tel:911" className={`${PILL} border-[#FECDCA] text-[#B42318]`} data-testid="sfc-call-911"><Phone size={16} aria-hidden="true" /> 911</a>
        <a href="tel:988" className={PILL} data-testid="sfc-call-988"><Phone size={16} aria-hidden="true" /> 988 if you are struggling</a>
      </div>
      <Link to="/help" className="inline-block min-h-[44px] pt-2 font-bold text-[#3D1A78] underline" data-testid="sfc-get-help">
        Find local help in San Antonio
      </Link>
    </section>
  );
}

export function SafetyResult({ result, onStartOver }) {
  const { setReading, mark } = useReadAlong(result.level);
  return (
    <div data-testid="sfc-result" data-level={result.level} className="space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300">
      <section {...mark("card", {})} className={`rounded-2xl border border-l-4 border-l-[color:var(--accent)] p-4 ${TONES[result.tone]}`} data-testid="sfc-result-card">
        <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#5A5378]">
          <ShieldCheck size={14} aria-hidden="true" /> Your result
        </p>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-[#1A1330]" data-testid="sfc-result-title">{result.title}</h1>
        <p className="mt-1 font-semibold text-[#1A1330]">{result.headline}</p>
        <p className="mt-2 text-sm leading-relaxed text-[#4B4567]">{result.summary}</p>
      </section>
      {speechSupported() && (
        <div data-testid="sfc-result-listen-row">
          <ListenButton segments={segments(result)} onSegment={setReading} label="Listen to my result" stopLabel="Stop reading"
            ariaLabel="Listen to my result" testid="sfc-result-listen" className={LISTEN} />
          <p className="mt-1.5 text-xs text-[#5A5378]" data-testid="sfc-result-listen-note">
            Read by your phone&apos;s own voice, so your result never leaves this screen.
          </p>
        </div>
      )}
      <section className="rounded-2xl border border-[#E9E2F7] bg-white p-4" data-testid="sfc-recommendations">
        <h2 className="text-base font-bold text-[#1A1330]">What may help</h2>
        <ul className="mt-3 space-y-2 text-sm text-[#1A1330]">
          {result.recommendations.map((r, i) => (
            <li key={r} {...mark(`rec-${i}`, {})} className="flex items-start gap-2" data-testid={`sfc-rec-${i}`}>
              <Check size={16} className="mt-0.5 shrink-0 text-[#3D1A78]" aria-hidden="true" /> <span>{r}</span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-[#5A5378]">This is guidance for you only, not a diagnosis or a legal finding. You choose your own path.</p>
      </section>
      <Resources mark={mark} />
      <p className="rounded-xl bg-[#F4EFFB] px-3 py-2 text-xs text-[#3D1A78]" data-testid="sfc-result-private">
        These answers and this result were never saved or sent anywhere. They disappear when you leave or refresh this page or use Quick Exit.
      </p>
      <div className="flex flex-col gap-2">
        <BackToSelfJourney stepId="safety-first" />
        <button type="button" onClick={onStartOver} data-testid="sfc-start-over"
          className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-full text-sm font-semibold text-[#4B4567] underline">
          <RotateCcw size={14} aria-hidden="true" /> Clear my answers and start over
        </button>
        <Link to="/start-with-safety" className="min-h-[44px] pt-2 text-center text-xs text-[#4B4567] underline" data-testid="sfc-align-link">
          Have a case code from a professional? You can also do the check-in on SA CoParents Align.
        </Link>
      </div>
    </div>
  );
}
