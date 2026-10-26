import { Link } from "react-router-dom";

import { BackToSelfJourney } from "../../components/BackToSelfJourney";

const TONES = {
  danger: "border-[#F3B8B2] bg-[#FEF3F2] text-[#9A3A23]",
  warning: "border-amber-200 bg-amber-50 text-amber-900",
  info: "border-sky-200 bg-sky-50 text-sky-900",
  ok: "border-emerald-200 bg-emerald-50 text-emerald-900",
};

function Resources() {
  return (
    <section data-testid="sfc-resources" className="rounded-2xl border border-[#E5E0EE] bg-white p-4 text-sm text-[#1A1330] space-y-2">
      <h2 className="font-bold text-[#3D1A78]">Help is available any time</h2>
      <p>
        National Domestic Violence Hotline: call{" "}
        <a href="tel:18007997233" className="font-bold underline" data-testid="sfc-call-ndv">800-799-7233</a>, text START to{" "}
        <a href="sms:88788?&body=START" className="font-bold underline" data-testid="sfc-text-start">88788</a>, or chat online through the Hotline website.
        Trained advocates can help with safety planning, shelters and local resources.
      </p>
      <p>
        In immediate danger, call <a href="tel:911" className="font-bold underline" data-testid="sfc-call-911">911</a>. If you are struggling, call or text{" "}
        <a href="tel:988" className="font-bold underline" data-testid="sfc-call-988">988</a>.
      </p>
      <Link to="/help" className="inline-block font-bold text-[#3D1A78] underline" data-testid="sfc-get-help">
        Find local help in San Antonio
      </Link>
    </section>
  );
}

export function SafetyResult({ result, onStartOver }) {
  return (
    <div data-testid="sfc-result" data-level={result.level} className="space-y-4">
      <section className={`rounded-2xl border p-4 ${TONES[result.tone]}`} data-testid="sfc-result-card">
        <p className="text-xs font-bold uppercase tracking-[0.16em]">Your result</p>
        <h1 className="mt-1 text-2xl font-bold text-[#1A1330]" data-testid="sfc-result-title">{result.title}</h1>
        <p className="mt-1 font-semibold">{result.headline}</p>
        <p className="mt-2 text-sm text-[#1A1330]">{result.summary}</p>
      </section>
      <section className="rounded-2xl border border-[#E5E0EE] bg-white p-4" data-testid="sfc-recommendations">
        <h2 className="font-bold text-[#3D1A78]">What may help</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[#1A1330]">
          {result.recommendations.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-[#4B4567]">
          This is guidance for you only, not a diagnosis or a legal finding. You choose your own path.
        </p>
      </section>
      <Resources />
      <p className="rounded-xl bg-[#F4EFFB] px-3 py-2 text-xs text-[#3D1A78]" data-testid="sfc-result-private">
        These answers and this result were never saved or sent anywhere. They disappear when you leave or refresh this page or use Quick Exit.
      </p>
      <div className="flex flex-col gap-2">
        <BackToSelfJourney stepId="safety-first" />
        <button
          type="button"
          onClick={onStartOver}
          data-testid="sfc-start-over"
          className="min-h-[44px] rounded-full text-sm font-semibold text-[#4B4567] underline"
        >
          Clear my answers and start over
        </button>
        <Link to="/start-with-safety" className="text-center text-xs text-[#4B4567] underline" data-testid="sfc-align-link">
          Have a case code from a professional? You can also do the check-in on SACOparentsAlign.
        </Link>
      </div>
    </div>
  );
}
