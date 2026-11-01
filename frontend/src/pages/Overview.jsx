import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Check, Download, Link2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BrandLogo } from "@/components/Brand";
import { OverviewVideoCard } from "@/components/OverviewVideoCard";
import { usePageTitle } from "@/lib/usePageTitle";

const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/align-overview`;
const DOWNLOADS = [
  { id: "mp4", href: "/align-overview.mp4", file: "SA-CoParents-Align-Overview.mp4", label: "Landscape 16:9", meta: "LinkedIn, YouTube, website · 4 MB" },
  { id: "square", href: "/align-overview-square.mp4", file: "SA-CoParents-Align-Overview-Square.mp4", label: "Square 1:1", meta: "Instagram & LinkedIn feed · 1080×1080" },
  { id: "vertical", href: "/align-overview-vertical.mp4", file: "SA-CoParents-Align-Overview-Vertical.mp4", label: "Vertical 9:16", meta: "Reels, Stories, TikTok · 1080×1920" },
];

export default function Overview() {
  usePageTitle("SA CoParents Align — Overview");
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(SHARE_URL); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* clipboard unavailable */ }
  };
  return (
    <div className="min-h-screen bg-background" data-testid="overview-page">
      <header className="max-w-5xl mx-auto px-6 py-5 flex items-center justify-between">
        <Link to="/" data-testid="overview-brand-link"><BrandLogo /></Link>
        <Link to="/auth?mode=register" data-testid="overview-header-cta-link"><Button size="sm" data-testid="overview-header-cta-btn"><span className="hidden sm:inline">Create a free professional account</span><span className="sm:hidden">Create account</span> <ArrowRight className="h-4 w-4 ml-1" /></Button></Link>
      </header>
      <main className="max-w-5xl mx-auto px-6 pb-20">
        <p className="text-sm uppercase tracking-widest text-primary font-bold mb-3" data-testid="overview-eyebrow">SA CoParents Align · For San Antonio family professionals</p>
        <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-brand-purple leading-tight max-w-3xl" data-testid="overview-heading">Two perspectives. One child at the center.</h1>
        <p className="mt-4 text-base md:text-lg text-muted-foreground max-w-2xl" data-testid="overview-subtext">Watch how two private parent assessments become one child-focused Joint Report — with the professional in control from start to finish.</p>
        <div className="mt-8">
          <OverviewVideoCard
            className="shadow-sm"
            testIdPrefix="share-overview"
            page="overview"
            title="How SA CoParents Align works"
            blurb="Invite each parent privately, map where they already agree, review and certify every section, and release options only to authorized recipients. Narrated, with captions and a full transcript."
            cta={<Link to="/auth?mode=register" data-testid="overview-video-cta-link"><Button size="sm" data-testid="overview-video-cta-btn">Create a free professional account <ArrowRight className="h-4 w-4 ml-1" /></Button></Link>}
          />
        </div>
        <div className="mt-8 flex flex-wrap items-center gap-3 text-sm" data-testid="overview-share-row">
          <span className="text-muted-foreground">Share this overview:</span>
          <input readOnly value={SHARE_URL} onFocus={(e) => e.target.select()} className="min-w-0 flex-1 basis-64 rounded-md border border-border bg-white px-3 py-1.5 text-xs text-muted-foreground" aria-label="Share link" data-testid="overview-share-url" />
          <Button size="sm" variant="outline" onClick={copy} className="gap-1.5" data-testid="overview-copy-link-btn">{copied ? <Check className="h-4 w-4" /> : <Link2 className="h-4 w-4" />} {copied ? "Link copied" : "Copy link"}</Button>
          <Link to="/samples" className="text-brand-purple underline" data-testid="overview-samples-link">See sample reports</Link>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-3 text-sm" data-testid="overview-download-row">
          <span className="text-muted-foreground">Download for social media:</span>
          {DOWNLOADS.map((d) => (
            <a key={d.id} href={d.href} download={d.file} className="inline-flex items-center gap-1.5 rounded-md border border-border bg-white px-3 h-8 text-xs font-medium hover:bg-secondary" data-testid={`overview-download-${d.id}-link`}>
              <Download className="h-4 w-4" /> <span className="whitespace-nowrap">{d.label}</span> <span className="hidden sm:inline text-muted-foreground">· {d.meta}</span>
            </a>
          ))}
        </div>
        <p className="mt-3 text-xs text-muted-foreground max-w-2xl" data-testid="overview-privacy-line">Self-reported perspectives, not verdicts. Align gives no legal advice, therapy or custody evaluations. Watching this video records only anonymous play counts — no personal information.</p>
      </main>
    </div>
  );
}
