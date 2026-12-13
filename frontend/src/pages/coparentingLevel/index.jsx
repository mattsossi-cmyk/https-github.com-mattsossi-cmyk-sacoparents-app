import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "@/context/AuthContext";
import { api } from "@/lib/api";
import { useEscQuickExit } from "@/lib/useEscQuickExit";
import { quickExitAction } from "@/pages/portal/JourneyShell";
import { SafetyCrisisStrip } from "@/pages/portal/SafetyCrisisStrip";
import { STEPS } from "@/pages/selfJourney30/SelfJourney30";

import { HistoryCard, LevelCard, Notice } from "./LevelCard";
import { StepList } from "./StepList";

const LAST = STEPS.length - 1;
// Self Journey steps 1 to 7. Step 0, the safety check, stays off this screen.
const journeyRows = (reached) =>
  STEPS.slice(1).map((s, k) => ({ label: s.title, status: reached > k + 1 || reached >= LAST ? "done" : "todo" }));

function Loaded({ data }) {
  return (
    <div className="mt-6 grid items-start gap-5 lg:grid-cols-2">
      <div className="space-y-5">
        <LevelCard levels={data.levels} latest={data.history[0]} previous={data.history[1]} />
        <HistoryCard history={data.history} />
      </div>
      <div className="space-y-5" data-testid="cpl-steps">
        <h2 className="text-lg font-bold text-slate-900">Your journey steps</h2>
        {data.court && <StepList testid="cpl-court" title="Court Ordered Path" rows={data.court} />}
        <StepList testid="cpl-journey" title="Self Journey" rows={journeyRows(data.self_journey_reached)} to="/self-journey" openLabel="Open Self Journey" />
        <StepList testid="cpl-tools" title="Your tools" rows={data.tools.map((t) => ({ label: t.label, status: t.done ? "done" : "todo" }))} />
      </div>
    </div>
  );
}

export default function CoParentingLevelPage() {
  const { user } = useAuth();
  const guest = !!user?.is_guest;
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  useEscQuickExit(quickExitAction);

  const load = useCallback(() => {
    setFailed(false);
    api.get("/coparenting-level/me").then((r) => setData(r.data)).catch(() => setFailed(true));
  }, []);
  useEffect(() => {
    if (!guest) load();
  }, [guest, load]);

  let body = <p role="status" data-testid="cpl-loading" className="mt-6 text-sm text-slate-600">Loading your level…</p>;
  if (guest) {
    body = (
      <Notice testid="cpl-signin" title="Sign in to see your level" to="/login?redirect=%2Fmy-coparenting-level" action="Sign in">
        Your level comes from your own saved Co-Parenting Assessment, so it needs your account.
      </Notice>
    );
  } else if (failed) {
    body = (
      <Notice testid="cpl-error" title="We couldn't load your level" onAction={load} action="Try again">
        Nothing was changed. Please try again.
      </Notice>
    );
  } else if (data) {
    body = <Loaded data={data} />;
  }

  return (
    <div data-testid="cpl-page" className="min-h-screen bg-[#F6F3FB] pb-24 text-slate-800">
      <header className="sticky top-0 z-30 border-b border-[#E5E0EE] bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-2 px-4 py-2">
          <Link to="/" data-testid="cpl-back" className="inline-flex min-h-[44px] items-center gap-2 text-sm font-bold text-[#3D1A78] transition-colors hover:text-[#2A0F5F]">
            <i className="fa-solid fa-arrow-left" aria-hidden="true"></i>
            Pick your path
          </Link>
          <button type="button" onClick={quickExitAction} data-testid="cpl-quick-exit" className="min-h-[44px] rounded-full bg-rose-600 px-4 text-sm font-bold text-white shadow-sm transition-colors hover:bg-rose-700">
            <i className="fa-solid fa-bolt mr-1" aria-hidden="true"></i>
            Quick Exit
          </button>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 pt-6">
        <h1 data-testid="cpl-title" className="text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">My Co-Parenting Level</h1>
        <p className="mt-1 text-sm text-slate-600">Your current level and how it has changed over time.</p>
        {body}
        <p data-testid="cpl-disclaimer" className="mt-8 text-sm text-slate-700">
          This is an educational tool. It is not legal advice or a clinical assessment.
        </p>
        <Link to="/who-can-see-my-information" data-testid="cpl-who-can-see" className="mt-1 inline-flex min-h-[44px] items-center text-sm font-semibold text-[#3D1A78] underline">
          Who can see my information
        </Link>
      </main>
      <SafetyCrisisStrip bottom="bottom-0" />
    </div>
  );
}
