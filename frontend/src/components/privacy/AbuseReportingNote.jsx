import React from "react";
import { Scale } from "lucide-react";

import ListenButton from "../../pages/selfJourneyGuide/ListenButton";

// Written for the device voice: numbers in small groups, the web address spelled out.
const SPOKEN = [
  "Limits of privacy.",
  "In Texas, anyone who believes a child is being abused or neglected must report it, and professionals must report within 48 hours.",
  "If SA CoParents staff or a professional learns of suspected abuse or neglect, they may have to report it.",
  "The Texas Abuse Hotline number is 1, 800, 252, 5400.",
  "Again, that is 1, 800, 252, 5400.",
  "You can also report online at t x abuse hotline dot org.",
  "In an emergency, call 9 1 1.",
].join(" ");

const LISTEN_CLASS =
  "mt-2 inline-flex min-h-[36px] items-center gap-1.5 rounded-full border border-[#D9D1EA] bg-white px-3 text-[0.75rem] font-bold text-[#3D1A78] transition-colors hover:bg-[#F5F2FA] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#3D1A78] [&.is-on]:border-[#3D1A78] [&.is-on]:bg-[#3D1A78] [&.is-on]:text-white";

// Limits of privacy (draft Privacy Notice, Section 4), shown before parents open Safety First.
export function AbuseReportingNote({ testid = "abuse-reporting-note", className = "" }) {
  return (
    <div role="note" data-testid={testid} className={`flex items-start gap-2 rounded-xl border border-[#E5E0EE] bg-white/80 px-3 py-2 text-[0.75rem] leading-snug text-[#4B4567] ${className}`}>
      <Scale size={14} className="mt-0.5 shrink-0 text-[#3D1A78]" aria-hidden="true" />
      <div>
        <p className="m-0">
          <strong className="text-[#1A1330]">Limits of privacy:</strong> In Texas, anyone who believes a child is being abused or neglected must report it,
          and professionals must report within 48 hours. If SA CoParents staff or a professional learns of suspected abuse or neglect, they may have to
          report it. Texas Abuse Hotline:{" "}
          <a href="tel:18002525400" className="font-bold underline" data-testid={`${testid}-phone`}>1-800-252-5400</a> or{" "}
          <a href="https://www.txabusehotline.org" target="_blank" rel="noopener noreferrer" className="font-bold underline" data-testid={`${testid}-web`}>
            txabusehotline.org<span className="sr-only"> (opens in a new tab)</span>
          </a>
          . In an emergency, call <a href="tel:911" className="font-bold underline" data-testid={`${testid}-911`}>911</a>.
        </p>
        <ListenButton
          text={SPOKEN}
          testid={`${testid}-listen`}
          label="Listen"
          ariaLabel="Listen to the hotline details"
          className={LISTEN_CLASS}
          maxRate={0.85}
        />
      </div>
    </div>
  );
}
