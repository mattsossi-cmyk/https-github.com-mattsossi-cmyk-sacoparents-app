import { ArrowRight, Clock, ListChecks, Lock } from "lucide-react";

import { AbuseReportingNote } from "../../components/privacy/AbuseReportingNote";
import { SECTION_1, SECTION_2 } from "./safetyScreenData";

export const PRIMARY_BTN =
  "inline-flex w-full min-h-[48px] items-center justify-center gap-2 rounded-full bg-[#3D1A78] px-5 text-base font-bold text-white transition-[background-color,transform] hover:bg-[#2D105E] active:scale-[0.99] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#3D1A78]";

const TOTAL = SECTION_1.length + SECTION_2.length;
const FACTS = [
  { Icon: ListChecks, label: `${TOTAL} questions`, testid: "sfc-fact-questions" },
  { Icon: Clock, label: "About 10 minutes", testid: "sfc-fact-minutes" },
  { Icon: Lock, label: "Never saved", testid: "sfc-fact-private" },
];

export function SafetyIntro({ onStart }) {
  return (
    <div className="space-y-5 animate-in fade-in slide-in-from-bottom-2 duration-300" data-testid="sfc-intro">
      <AbuseReportingNote testid="sfc-abuse-note" />
      <div>
        <p className="text-xs font-semibold uppercase tracking-wider text-[#6E678E]">Safety First</p>
        <h1 className="mt-1 text-2xl font-extrabold tracking-tight text-[#3D1A78] sm:text-3xl" data-testid="sfc-title">Safety First check-in</h1>
        <p className="mt-2 text-base leading-relaxed text-[#4B4567]" data-testid="sfc-intro-text">
          A private Family Violence &amp; Communication Safety Screen: {TOTAL} questions, about 10 minutes. It helps you see what kind of
          contact with the other parent may be safe right now.
        </p>
      </div>
      <ul className="grid grid-cols-3 gap-2" aria-label="About this check-in">
        {FACTS.map(({ Icon, label, testid }) => (
          <li key={testid} className="flex flex-col items-center gap-1.5 rounded-2xl border border-[#E9E2F7] bg-white px-2 py-3 text-center" data-testid={testid}>
            <Icon size={20} className="text-[#3D1A78]" aria-hidden="true" />
            <span className="text-xs font-semibold leading-tight text-[#1A1330] sm:text-sm">{label}</span>
          </li>
        ))}
      </ul>
      <section className="rounded-2xl border border-[#E9E2F7] bg-white p-4 text-sm leading-relaxed text-[#4B4567]" data-testid="sfc-private-note">
        <h2 className="mb-1 flex items-center gap-2 text-base font-bold text-[#1A1330]">
          <Lock size={16} className="text-[#3D1A78]" aria-hidden="true" /> Your answers stay on your own screen
        </h2>
        They are never saved, shown to anyone else, or sent anywhere, and they disappear when you leave or refresh this page or use Quick
        Exit. If someone checks your phone or computer, consider using a device they can&apos;t see.
      </section>
      <section className="rounded-2xl border-l-4 border-[#1B93A4] bg-white p-4 text-sm leading-relaxed text-[#4B4567]" data-testid="sfc-what-next">
        <h2 className="mb-1 text-base font-bold text-[#1A1330]">What happens next</h2>
        Two short sections: first what has happened, then how talking with the other parent feels now. &ldquo;I&rsquo;d rather not
        answer&rdquo; is always fine. At the end you&apos;ll see a suggested way to communicate and practical steps, on this screen only.
      </section>
      <button type="button" onClick={onStart} className={PRIMARY_BTN} data-testid="sfc-start">
        Start the check-in <ArrowRight size={18} aria-hidden="true" />
      </button>
    </div>
  );
}
