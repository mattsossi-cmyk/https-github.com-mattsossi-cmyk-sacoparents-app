import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { AlignmentBooksCard } from "@/components/books/AlignmentBooks";
import { HowItWorksNotes } from "@/components/howItWorks/HowItWorksNotes";
import { HowItWorksVideo } from "@/components/howItWorks/HowItWorksVideo";
import { api } from "@/lib/api";
import { quickExitAction } from "./portal/JourneyShell";
import { SafetyCrisisStrip } from "./portal/SafetyCrisisStrip";

// Public watch page for the shared "How it works" link: the video, the books and a way in. No sign-in needed; a
// signed-in parent's finish is saved like on the dashboard card.
export default function HowItWorksWatch() {
  const [s, setS] = useState(null);
  useEffect(() => {
    api.get("/how-it-works/me").then((r) => setS(r.data)).catch(() => setS(null));
  }, []);
  const finished = () => {
    if (s && !s.watched_at) api.post("/how-it-works/watched").then((r) => setS((p) => ({ ...p, watched_at: r.data.watched_at }))).catch(() => {});
  };
  return (
    <div className="min-h-screen bg-[#F7F4FC] pb-36" data-testid="how-it-works-page">
      <header className="bg-[#3D1A78] px-4 py-3 text-white">
        <div className="mx-auto flex max-w-2xl items-center justify-between gap-3">
          <Link to="/" data-testid="how-it-works-home-link" className="font-extrabold tracking-tight">SA CoParents</Link>
          <button type="button" onClick={quickExitAction} data-testid="how-it-works-quick-exit" className="min-h-[40px] rounded-full bg-rose-600 px-4 text-xs font-bold hover:bg-rose-700">
            Quick Exit
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-2xl space-y-4 px-4 py-6">
        <div>
          <p className="text-[0.625rem] font-bold uppercase tracking-wider text-purple-700">Alignment before agreement</p>
          <h1 className="text-2xl font-bold text-[#1D1730] sm:text-3xl">How SA CoParents works</h1>
          <p className="mt-1 text-sm text-[#4B4567]">Two parents. Different perspectives. One shared goal: meeting the needs of their child.</p>
        </div>
        <section className="rounded-2xl border border-[#E2DAF0] bg-white p-3 shadow-sm">
          <HowItWorksVideo testid="how-it-works-video" onEnded={finished} />
          <p className="mt-2 text-[0.6875rem] text-[#4B4567]">About 4 minutes. Captions: tap CC on the player.</p>
          <HowItWorksNotes s={s} testid="how-it-works" />
        </section>
        <Link to="/" data-testid="how-it-works-get-started" className="flex min-h-[48px] items-center justify-center rounded-full bg-[#3D1A78] px-6 text-sm font-bold text-white hover:bg-[#2C1259]">
          Get started
        </Link>
        <AlignmentBooksCard testid="how-it-works-books" />
        <p className="text-xs text-[#6E6787]">
          SA CoParents provides educational information and communication tools, not legal, medical, or mental-health advice.
        </p>
      </main>
      <SafetyCrisisStrip bottom="bottom-0" />
    </div>
  );
}
