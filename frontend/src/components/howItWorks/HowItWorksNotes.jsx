import { CheckCircle2, Eye } from "lucide-react";

// Neutral lines about the co-parent (never shown during a Safety Hold: the server leaves these flags off).
export function HowItWorksNotes({ s, testid }) {
  return (
    <>
      {s?.coparent_watched && (
        <p data-testid={`${testid}-coparent-watched`} className="mt-2 flex items-center gap-1.5 text-xs font-semibold text-[#1F7A5C]">
          <CheckCircle2 size={14} aria-hidden="true" /> Your co-parent has watched the video.
        </p>
      )}
      {s?.coparent_sent && (
        <p data-testid={`${testid}-sender-sees`} className="mt-2 flex items-start gap-1.5 text-[0.6875rem] text-[#4B4567]">
          <Eye size={13} aria-hidden="true" className="mt-0.5 shrink-0" />
          Your co-parent sent you this video. They&rsquo;ll see a short note once you&rsquo;ve watched it to the end.
        </p>
      )}
    </>
  );
}
