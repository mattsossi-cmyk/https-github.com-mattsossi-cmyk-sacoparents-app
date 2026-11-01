import { useRef } from "react";

import CHAPTERS from "./chapters.json";

export const HOW_IT_WORKS_PATH = "/how-it-works";
// Static page with the link preview (soccer picture) that forwards to HOW_IT_WORKS_PATH; this is the link people share.
export const HOW_IT_WORKS_SHARE_PATH = "/how-it-works.html";

// The founder's tour, read aloud in Shimmer, with chapter buttons. Captions stay off until the viewer taps CC.
export function HowItWorksVideo({ testid, onEnded }) {
  const ref = useRef(null);
  const jump = (start) => {
    const v = ref.current;
    v.currentTime = start;
    v.play().catch(() => {});
  };
  return (
    <>
      <video
        ref={ref}
        src="/videos/how-it-works.mp4"
        poster="/videos/how-it-works-poster.jpg"
        controls
        playsInline
        preload="metadata"
        aria-label="How SA CoParents works video"
        onEnded={onEnded}
        data-testid={testid}
        className="aspect-video w-full rounded-xl bg-[#2A1260] object-contain"
      >
        <track kind="captions" src="/videos/how-it-works.vtt" srcLang="en" label="English" />
      </video>
      <div className="mt-2 flex flex-wrap items-center gap-1.5" role="group" aria-label="Jump to a chapter" data-testid={`${testid}-chapters`}>
        <span className="text-[0.6875rem] font-semibold text-[#4B4567]">Jump to:</span>
        {CHAPTERS.map((c) => (
          <button
            key={c.id}
            type="button"
            onClick={() => jump(c.start)}
            data-testid={`${testid}-chapter-${c.id}`}
            className="min-h-[32px] rounded-full border border-[#D9CFEE] bg-[#FBF9FE] px-3 text-xs font-bold text-[#3D1A78] transition-colors hover:bg-[#F4EFFB]"
          >
            {c.label}
          </button>
        ))}
      </div>
    </>
  );
}
