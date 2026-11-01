import { useEffect, useRef, useState } from "react";

import CHAPTERS from "./chapters.json";
import { ResumePrompt } from "./ResumePrompt";

export const HOW_IT_WORKS_PATH = "/how-it-works";
// Static page with the link preview (soccer picture) that forwards to HOW_IT_WORKS_PATH; this is the link people share.
// Its name must not match a route: the live host serves /x from x.html, so /how-it-works.html looped forever.
export const HOW_IT_WORKS_SHARE_PATH = "/how-it-works-video.html";
const CAPTIONS = "/videos/how-it-works.vtt";

// The live host labels .vtt files as a download, which some browsers refuse for captions; re-label them as text/vtt.
function useCaptionsUrl() {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    let made;
    fetch(CAPTIONS)
      .then((r) => r.text())
      .then((text) => setUrl((made = URL.createObjectURL(new Blob([text], { type: "text/vtt" })))))
      .catch(() => setUrl(CAPTIONS));
    return () => made && URL.revokeObjectURL(made);
  }, []);
  return url;
}

// The founder's tour, read aloud in Shimmer, with chapter buttons. Captions stay off until the viewer taps CC.
// resumeAt (seconds, from the account) offers Resume / Start over; onSpot reports where the parent stopped.
export function HowItWorksVideo({ testid, onEnded, resumeAt, onSpot, onStart }) {
  const ref = useRef(null);
  const captions = useCaptionsUrl();
  const saved = useRef(0);
  const [ask, setAsk] = useState(false);
  const [dur, setDur] = useState(0);
  useEffect(() => {
    const v = ref.current;
    if (resumeAt > 5 && v.paused && v.currentTime < 1) setAsk(true);
  }, [resumeAt]);
  const offer = ask && !(dur && resumeAt > dur - 5); // a spot in the last 5 seconds counts as finished
  useEffect(() => {
    const v = ref.current;
    return () => !v.ended && v.currentTime > 1 && onSpot?.(v.currentTime);
  }, [onSpot]);
  const spot = (t) => {
    saved.current = t;
    onSpot?.(t);
  };
  const jump = (start) => {
    setAsk(false);
    const v = ref.current;
    v.currentTime = start;
    v.play().catch(() => {});
  };
  return (
    <>
      <div className="relative">
        <video
          ref={ref}
          src="/videos/how-it-works.mp4"
          poster="/videos/how-it-works-poster.jpg"
          controls
          playsInline
          preload="metadata"
          aria-label="How SA CoParents works video"
          onEnded={onEnded}
          onPause={(e) => !e.currentTarget.ended && spot(e.currentTarget.currentTime)}
          onTimeUpdate={(e) => Math.abs(e.currentTarget.currentTime - saved.current) >= 15 && spot(e.currentTarget.currentTime)}
          onPlay={() => {
            setAsk(false);
            onStart?.();
          }}
          onLoadedMetadata={(e) => setDur(e.currentTarget.duration)}
          data-testid={testid}
          className="aspect-video w-full rounded-xl bg-[#2A1260] object-contain"
        >
          {captions && <track kind="captions" src={captions} srcLang="en" label="English" />}
        </video>
        {offer && <ResumePrompt at={resumeAt} testid={testid} onResume={() => jump(resumeAt)} onRestart={() => jump(0)} />}
      </div>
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
