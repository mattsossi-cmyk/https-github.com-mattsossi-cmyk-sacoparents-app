import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Check, Download, Link2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { BrandLogo } from "@/components/Brand";
import { OverviewVideoCard } from "@/components/OverviewVideoCard";
import { SocialCutPicker } from "@/components/SocialCutPicker";
import { usePageTitle } from "@/lib/usePageTitle";

const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/align-overview`;
const BIO_URL = `${window.location.origin}/go`;

const CopyField = ({ label, value, hint, testId }) => {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    try { await navigator.clipboard.writeText(value); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* clipboard unavailable */ }
  };
  return (
    <div className="flex flex-wrap items-center gap-3 text-sm" data-testid={`${testId}-row`}>
      <span className="text-muted-foreground w-36 shrink-0">{label}</span>
      <input readOnly value={value} onFocus={(e) => e.target.select()} className="min-w-0 flex-1 basis-64 rounded-md border border-border bg-white px-3 py-1.5 text-xs text-muted-foreground" aria-label={label} data-testid={`${testId}-url`} />
      <Button size="sm" variant="outline" onClick={copy} className="gap-1.5" data-testid={`${testId}-copy-btn`}>{copied ? <Check className="h-4 w-4" /> : <Link2 className="h-4 w-4" />} {copied ? "Copied" : "Copy"}</Button>
      {hint && <span className="basis-full text-xs text-muted-foreground -mt-1 pl-0 sm:pl-[9.75rem]">{hint}</span>}
    </div>
  );
};

export default function Overview() {
  usePageTitle("SA CoParents Align — Overview");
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
        <div className="mt-8 space-y-3" data-testid="overview-links-block">
          <CopyField label="Share this overview:" value={SHARE_URL} hint="For LinkedIn, email and messages — shows the cover image as the link preview." testId="overview-share" />
          <CopyField label="Instagram bio link:" value={BIO_URL} hint="Short link for your Instagram or TikTok bio. Arrivals are counted anonymously." testId="overview-bio" />
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <span className="text-muted-foreground w-36 shrink-0">Downloads:</span>
            <a href="/align-overview.mp4" download="SA-CoParents-Align-Overview.mp4" className="inline-flex items-center gap-1.5 rounded-md border border-border bg-white px-3 h-8 text-xs font-medium hover:bg-secondary" data-testid="overview-download-mp4-link"><Download className="h-4 w-4" /> Download landscape MP4 <span className="hidden sm:inline text-muted-foreground">· 16:9, 4 MB</span></a>
            <a href="/facebook-cover.jpg" download="SA-CoParents-Align-Facebook-Cover.jpg" className="inline-flex items-center gap-1.5 rounded-md border border-border bg-white px-3 h-8 text-xs font-medium hover:bg-secondary" data-testid="overview-download-fb-cover-link"><Download className="h-4 w-4" /> Facebook Page cover <span className="hidden sm:inline text-muted-foreground">· 1640×624 JPG</span></a>
            <Link to="/samples" className="text-brand-purple underline" data-testid="overview-samples-link">See sample reports</Link>
          </div>
        </div>
        <p className="mt-3 text-xs text-muted-foreground max-w-2xl" data-testid="overview-privacy-line">Self-reported perspectives, not verdicts. Align gives no legal advice, therapy or custody evaluations. Watching this video records only anonymous play counts — no personal information.</p>
        <SocialCutPicker />
        <SocialCutPicker
          video="teaser"
          title="Under-a-minute teaser"
          blurb="The seven strongest lines of the narration over the matching slides, ending on the call to action. White captions burned in. Made for Reels, Facebook and the LinkedIn feed."
          formats={["vertical", "facebook", "landscape"]}
          styled={false}
          length="0:51"
          file={(fmt) => `/align-teaser-${fmt}.mp4`}
          testIdPrefix="teaser-cut"
        />
      </main>
    </div>
  );
}
