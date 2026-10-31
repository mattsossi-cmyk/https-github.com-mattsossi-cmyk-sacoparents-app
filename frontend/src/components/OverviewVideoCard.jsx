import { useState } from "react";
import { ChevronDown, PlayCircle } from "lucide-react";

const TRANSCRIPT = [
  "SA CoParents Align turns two individual perspectives into child-focused alignment, built for San Antonio family professionals.",
  "Every family case on your desk starts with two parents, two separate stories, and one child at the center.",
  "Align isn’t about adding more assessments. It’s about making both perspectives useful.",
  "Here’s how it works. You invite each parent privately. Each completes their own assessment, without seeing the other’s answers. Align maps shared ground, differences, and child-focused issues. You review, edit, and certify every section. Then options and resources go only to authorized recipients.",
  "Instead of starting with positions, you start where the parents already agree, without assigning blame or deciding who is right.",
  "Joint Reports cover eight subjects, from communication and high-conflict parenting to medical, educational, and safety needs. You can also combine them into one Complete Alignment Report.",
  "And nothing is automatic. The professional stays in control from start to finish.",
  "Mediators, attorneys, therapists, and parenting coordinators manage the case. Courts can refer and track it. Parents reflect privately in the SA CoParents App.",
  "These are self-reported perspectives, not verdicts. Align gives no legal advice, therapy, or custody evaluations.",
  "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.",
  "SA CoParents Align — Alignment Before Agreement.",
  "Discover how different perspectives can become a foundation for child-focused solutions.",
  "Create your free professional account at sacoparentsalign.com.",
];

export const OverviewVideoCard = () => {
  const [open, setOpen] = useState(false);
  return (
    <section className="mb-6 rounded-lg border border-border bg-white overflow-hidden" data-testid="overview-video-card">
      <div className="grid lg:grid-cols-[minmax(0,1fr)_320px]">
        <video className="w-full aspect-video bg-[#0b0b10]" controls preload="metadata" poster="/align-overview-poster.jpg" crossOrigin="anonymous" data-testid="overview-video">
          <source src="/align-overview.mp4" type="video/mp4" />
          <track kind="captions" srcLang="en" label="English" src="/align-overview.vtt" default />
          Your browser does not support embedded video. <a href="/align-overview.mp4">Download the overview (MP4)</a>.
        </video>
        <div className="p-5 flex flex-col">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand-purple"><PlayCircle className="h-4 w-4" /> 1 minute 46 seconds</p>
          <h2 className="mt-1 text-base md:text-lg font-semibold text-[#1F2A44]" data-testid="overview-video-title">SA CoParents Align, in under two minutes</h2>
          <p className="mt-2 text-sm text-muted-foreground">How two private assessments become one child-focused Joint Report — and why the professional stays in control from start to finish. Narrated, with captions.</p>
          <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} className="mt-auto pt-4 inline-flex items-center gap-1 text-sm font-medium text-brand-purple hover:underline self-start" data-testid="overview-transcript-toggle">
            {open ? "Hide transcript" : "Read the transcript"} <ChevronDown className={`h-4 w-4 transition-transform ${open ? "rotate-180" : ""}`} />
          </button>
        </div>
      </div>
      {open && (
        <div className="border-t border-border bg-[#faf9fc] px-5 py-4 space-y-2 text-sm leading-relaxed text-[#1F2A44]" data-testid="overview-transcript">
          {TRANSCRIPT.map((line, i) => <p key={i}>{line}</p>)}
        </div>
      )}
    </section>
  );
};
