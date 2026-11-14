import { useRef, useState } from "react";
import { ChevronDown, PlayCircle } from "lucide-react";

const BACKEND = process.env.REACT_APP_BACKEND_URL;

export const OVERVIEW_TRANSCRIPT = [
  "SA CoParents Align turns two individual perspectives into child-focused alignment, built for San Antonio family professionals.",
  "Every family case on your desk starts with two parents, two separate stories, and one child at the center.",
  "Align isn’t about adding more assessments. It’s about making both perspectives useful.",
  "Here’s how it works. You invite each parent privately. Each completes their own assessment, without seeing the other’s answers. Align maps shared ground, differences, and child-focused issues. You review, edit, and certify every section. Then options and resources go only to authorized recipients.",
  "Instead of starting with positions, you start where the parents already agree, without assigning blame or deciding who is right.",
  "Joint Reports cover eight subjects: General Co-Parenting, Communication, High-Conflict Parenting, IPV and Family-Violence Safety, Medical Needs, Educational Needs, Psychological and Behavioral Needs, and Preparation for Mediation or Court. Combine any of them into one Complete Alignment Report.",
  "And nothing is automatic. The professional stays in control from start to finish.",
  "Mediators, attorneys, therapists, and parenting coordinators manage the case. Courts can refer and track it. Parents reflect privately in the SA CoParents App.",
  "These are self-reported perspectives, not verdicts. Align gives no legal advice, therapy, or custody evaluations.",
  "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.",
  "SA CoParents Align — Alignment Before Agreement.",
  "Ready to see where your next two parents already agree? Create your free professional account today at sacoparentsalign.com, and open your first case in minutes.",
];

const fmt = (s) => (s ? `${Math.floor(s / 60)} minute${Math.floor(s / 60) === 1 ? "" : "s"} ${Math.round(s % 60)} seconds` : "Under two minutes");
const MARKS = [["q25", 0.25], ["q50", 0.5], ["q75", 0.75]];

// Anonymous counters only: which page, which milestone. No user id, IP, cookie or device details are sent or stored.
const track = (video, page, event) => {
  const body = JSON.stringify({ video, page, event });
  try {
    if (navigator.sendBeacon) navigator.sendBeacon(`${BACKEND}/api/video-stats/event`, new Blob([body], { type: "application/json" }));
    else fetch(`${BACKEND}/api/video-stats/event`, { method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true });
  } catch { /* stats are best-effort */ }
};

export const OverviewVideoCard = ({
  title = "SA CoParents Align, in under two minutes",
  blurb = "How two private assessments become one child-focused Joint Report — and why the professional stays in control from start to finish. Narrated, with captions.",
  cta = null,
  className = "mb-6",
  testIdPrefix = "overview",
  page = "dashboard",
  video = "align-overview",
  src = "/align-overview.mp4",
  poster = "/align-overview-poster.jpg",
  captions = `${process.env.REACT_APP_BACKEND_URL}/api/media/captions/align-overview.vtt`,
  transcript = OVERVIEW_TRANSCRIPT,
}) => {
  const [open, setOpen] = useState(false);
  const [len, setLen] = useState(0);
  const sent = useRef(new Set());
  const once = (event) => { if (!sent.current.has(event)) { sent.current.add(event); track(video, page, event); } };
  const onTime = (e) => {
    const { currentTime, duration } = e.currentTarget;
    if (!duration) return;
    MARKS.forEach(([ev, frac]) => { if (currentTime / duration >= frac) once(ev); });
  };
  return (
    <section className={`rounded-lg border border-border bg-white overflow-hidden ${className}`} data-testid={`${testIdPrefix}-video-card`}>
      <div className="grid lg:grid-cols-[minmax(0,1fr)_320px]">
        <video className="w-full aspect-video bg-[#0b0b10]" controls preload="metadata" poster={poster} onLoadedMetadata={(e) => setLen(e.currentTarget.duration)} onPlay={() => once("play")} onTimeUpdate={onTime} onEnded={() => once("complete")} data-testid={`${testIdPrefix}-video`}>
          <source src={src} type="video/mp4" />
          {captions && <track kind="captions" srcLang="en" label="English" src={captions} default />}
          Your browser does not support embedded video. <a href={src}>Download the video (MP4)</a>.
        </video>
        <div className="p-5 flex flex-col">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand-purple" data-testid={`${testIdPrefix}-video-length`}><PlayCircle className="h-4 w-4" /> {fmt(len)}</p>
          <h2 className="mt-1 text-base md:text-lg font-semibold text-[#1F2A44]" data-testid={`${testIdPrefix}-video-title`}>{title}</h2>
          <p className="mt-2 text-sm text-muted-foreground">{blurb}</p>
          {cta && <div className="mt-4">{cta}</div>}
          {transcript && (
            <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} className="mt-auto pt-4 inline-flex items-center gap-1 text-sm font-medium text-brand-purple hover:underline self-start" data-testid={`${testIdPrefix}-transcript-toggle`}>
              {open ? "Hide transcript" : "Read the transcript"} <ChevronDown className={`h-4 w-4 transition-transform ${open ? "rotate-180" : ""}`} />
            </button>
          )}
        </div>
      </div>
      {open && transcript && (
        <div className="border-t border-border bg-[#faf9fc] px-5 py-4 space-y-2 text-sm leading-relaxed text-[#1F2A44]" data-testid={`${testIdPrefix}-transcript`}>
          {transcript.map((line, i) => <p key={i}>{line}</p>)}
        </div>
      )}
    </section>
  );
};
