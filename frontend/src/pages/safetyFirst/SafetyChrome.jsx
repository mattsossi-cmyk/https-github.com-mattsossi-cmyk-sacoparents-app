import { Link } from "react-router-dom";
import { ArrowLeft, X } from "lucide-react";

import { leaveNow } from "../SelfJourney";

const BAR_LINK = "font-bold underline underline-offset-2";

// Sticky header with Quick Exit, and the always-visible help line.
export function SafetyChrome() {
  return (
    <>
      <header className="sticky top-0 z-50 border-b border-[#E9E2F7] bg-white/95 px-4 py-2.5 backdrop-blur-md">
        <div className="mx-auto flex max-w-xl items-center justify-between gap-3">
        <Link
          to="/self-journey/safety-first"
          data-testid="sfc-back"
          className="inline-flex min-h-[44px] items-center gap-1.5 text-sm font-bold text-[#3D1A78] transition-colors hover:text-[#2D105E]"
        >
          <ArrowLeft size={16} aria-hidden="true" /> My Self Journey
        </Link>
        <button
          type="button"
          onClick={leaveNow}
          data-testid="sfc-quick-exit"
          aria-label="Quick exit: leave this site now"
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full bg-[#B42318] px-4 text-[0.95rem] font-bold text-white transition-[background-color,transform] hover:bg-[#912018] active:scale-[0.98]"
        >
          Quick Exit <X size={16} aria-hidden="true" />
        </button>
        </div>
      </header>
      <div role="note" className="border-b border-[#FECDCA] bg-[#FEF3F2] px-4 py-1.5 text-center text-xs font-medium text-[#B42318] sm:text-sm" data-testid="sfc-help-bar">
        In danger? <a href="tel:911" className={BAR_LINK} data-testid="sfc-bar-call-911">Call 911</a> · DV{" "}
        <a href="tel:18007997233" className={BAR_LINK} data-testid="sfc-bar-call-ndv">1-800-799-7233</a> · Text START to{" "}
        <a href="sms:88788?&body=START" className={BAR_LINK} data-testid="sfc-bar-text-start">88788</a> ·{" "}
        <a href="tel:988" className={BAR_LINK} data-testid="sfc-bar-call-988">988 Suicide &amp; Crisis Lifeline</a> ·{" "}
        <Link to="/help" className={BAR_LINK} data-testid="sfc-bar-get-help">Local help</Link>
      </div>
    </>
  );
}
