import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Gavel, ShieldCheck } from "lucide-react";
import { BrandLogo } from "@/components/Brand";
import { Button } from "@/components/ui/button";
import { OverviewVideoCard } from "@/components/OverviewVideoCard";
import { COURT_ORDERED_TRANSCRIPT } from "@/data/courtOrderedTranscript";
import { CourtNoticesText, fetchCourtNotices } from "@/components/CourtNotices";

export const COURT_ORDERED_STEPS = [
  ["Getting started", "Download the free SA CoParents app or use your computer at sacoparentsalign.com, and create your personal account."],
  ["Select your court-ordered path", "From your dashboard choose the SA CoParents court-ordered path and follow the instructions to reach your assessments."],
  ["Complete your assessments", "Questionnaires about your family, your concerns and your child's needs. Take your time, answer honestly — there are no right or wrong answers — and finish within the court's timeline."],
  ["Connect with your professional", "Review scheduled interviews, receive reminders and message your professional inside the platform. You never have to communicate directly with the other parent."],
  ["Review and sign", "Your professional prepares a draft reflecting your responses. Review it with your attorney, request corrections, then sign electronically. Your signature means you were heard — not that you agree with the other parent."],
  ["The final report to the court", "Your professional submits the final report: where parents agree, where they differ, and what the children need — so the court can make informed, child-focused decisions."],
];

export const CourtOrderedVideoCard = ({ page, compact = false, className = "" }) => (
  <OverviewVideoCard
    className={className} testIdPrefix="court-ordered-video" page={page} video="court-ordered-parents"
    src="/court-ordered-parents.mp4" poster="/court-ordered-parents-poster.jpg" captions={`${process.env.REACT_APP_BACKEND_URL}/api/media/captions/court-ordered-parents.vtt`} transcript={COURT_ORDERED_TRANSCRIPT}
    title="The Six Step Path — what happens after your court order"
    blurb={compact ? "Part 2: six simple steps, from creating your account to the report going to court. 4 min 20 s, voice only, captioned." : "Part 2, a calm step-by-step walkthrough for parents: creating your account, the court-ordered path and your designated professional, your questions, staying in touch, read and sign, and the report to the court — plus how your information is protected. 4 min 20 s, voice only, captioned, with a full transcript."}
  />
);

export default function CourtOrdered() {
  const [notices, setNotices] = useState(null);
  useEffect(() => { fetchCourtNotices().then(setNotices); }, []);
  return (
    <div className="min-h-screen bg-background" data-testid="court-ordered-page">
      <header className="bg-white border-b border-border">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <Link to="/" data-testid="court-ordered-brand-link"><BrandLogo size="text-xl" /></Link>
          <Link to="/auth" data-testid="court-ordered-signin-link"><Button size="sm" variant="outline">Sign in</Button></Link>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-accent flex items-center gap-1.5"><Gavel className="h-3.5 w-3.5" /> For parents</p>
        <h1 className="mt-2 text-3xl font-semibold sm:text-4xl lg:text-5xl" data-testid="court-ordered-title">You've received a court order.<br className="hidden sm:block" /> Here's what happens next.</h1>
        <p className="mt-3 max-w-2xl text-base text-muted-foreground">The court has appointed a neutral professional to work with your family. Watch the walkthrough, then start with step one — you complete everything on your own, privately, and nothing you enter is shown to the other parent.</p>
        <div className="mt-8"><CourtOrderedVideoCard page="court-ordered" /></div>
        <section className="mt-8" data-testid="court-ordered-professional-notice">
          <h2 className="text-base font-semibold text-[#1F2A44] md:text-lg">The three Important Notices every court-referred parent acknowledges</h2>
          <p className="mt-1 text-sm text-muted-foreground">All three are included in your invitation email, and you confirm you have read each one — with a checkbox under each and your typed name — from the email or when you open your case. A signed copy is yours to download for your attorney.</p>
          <div className="mt-4"><CourtNoticesText notices={notices} /></div>
        </section>
        <ol className="mt-10 grid gap-4 sm:grid-cols-2" data-testid="court-ordered-steps">
          {COURT_ORDERED_STEPS.map(([title, text], i) => (
            <li key={title} className="rounded-lg border border-border bg-white p-5" data-testid={`court-ordered-step-${i + 1}`}>
              <p className="text-[11px] font-bold uppercase tracking-widest text-brand-purple">Step {i + 1} of 6</p>
              <h2 className="mt-1 text-base font-semibold md:text-lg">{title}</h2>
              <p className="mt-1 text-sm text-muted-foreground leading-relaxed">{text}</p>
            </li>
          ))}
        </ol>
        <div className="mt-10 rounded-lg border border-brand-purple/20 bg-brand-purple/5 p-6" data-testid="court-ordered-cta">
          <p className="flex items-center gap-2 text-sm font-semibold text-brand-purple"><ShieldCheck className="h-4 w-4" /> Your next step starts today</p>
          <p className="mt-1 text-sm text-muted-foreground">Use the private link or participation code your professional sent you. Create your account, select the court-ordered path, and begin your assessments.</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Link to="/auth?mode=register" data-testid="court-ordered-start-link"><Button className="bg-brand-purple hover:bg-brand-purple/90 text-white">Create my account <ArrowRight className="h-4 w-4 ml-1" /></Button></Link>
            <Link to="/auth" data-testid="court-ordered-code-link"><Button variant="outline">I have a participation code</Button></Link>
          </div>
        </div>
        <p className="mt-6 text-center text-sm italic text-muted-foreground">Two parents. Two perspectives. One child-focused process.</p>
      </main>
    </div>
  );
}
