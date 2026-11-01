import { CheckCircle2 } from "lucide-react";

import { HowItWorksVideo } from "../../../components/howItWorks/HowItWorksVideo";
import { HowItWorksShare } from "../../../components/howItWorks/HowItWorksShare";
import { HowItWorksNotes } from "../../../components/howItWorks/HowItWorksNotes";
import { useHowItWorksStatus } from "../../../components/howItWorks/useHowItWorksStatus";
import { DemoTourNudge, useDemoTourNudge } from "../../../components/howItWorks/DemoTourNudge";

// Top of the parent home for everyone: the founder's "How it works" tour with a "Watched" tick and stopping point saved
// on the account, and one-tap sending to the co-parent (hidden during a Safety Hold, in demo mode and when signed out).
export function HowItWorksCard({ guest, demo }) {
  const { s, setS, finished, saveSpot } = useHowItWorksStatus();
  const nudge = useDemoTourNudge(demo);
  return (
    <section aria-labelledby="pd-how-it-works-title" data-testid="pd-how-it-works" className="rounded-2xl border border-[#E2DAF0] bg-white p-4 shadow-sm">
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <p className="text-[0.625rem] font-bold uppercase tracking-wider text-purple-700">Start here</p>
          <h2 id="pd-how-it-works-title" className="text-base font-bold text-[#3D1A78]">How it works</h2>
          <p className="mt-0.5 text-xs text-[#4B4567]">A short, spoken tour of SA CoParents.</p>
        </div>
        {s?.watched_at ? (
          <span data-testid="pd-how-it-works-watched" className="inline-flex shrink-0 items-center gap-1 rounded-full bg-[#E5F5EE] px-2.5 py-1 text-[0.6875rem] font-bold text-[#1F7A5C]">
            <CheckCircle2 size={13} aria-hidden="true" /> Watched
          </span>
        ) : (
          <span data-testid="pd-how-it-works-length" className="shrink-0 rounded-full bg-[#F4EFFB] px-2.5 py-1 text-[0.6875rem] font-semibold text-[#3D1A78]">
            About 4 min
          </span>
        )}
      </div>
      {nudge.show && <DemoTourNudge />}
      <HowItWorksVideo testid="pd-how-it-works-video" onEnded={finished} resumeAt={s?.position} onSpot={saveSpot} onStart={nudge.started} />
      <p data-testid="pd-how-it-works-captions-hint" className="mt-2 text-[0.6875rem] text-[#4B4567]">
        Captions are available: tap CC on the player to turn them on.
      </p>
      {!guest && s?.can_send && (
        <HowItWorksShare linked={s.coparent_linked} sentAt={s.sent_at} onSent={(at) => setS((p) => ({ ...p, sent_at: at }))} />
      )}
      {!guest && <HowItWorksNotes s={s} testid="pd-how-it-works" />}
    </section>
  );
}
