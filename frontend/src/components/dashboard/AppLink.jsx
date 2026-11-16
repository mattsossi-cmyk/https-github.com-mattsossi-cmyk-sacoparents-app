import { ExternalLink, Share2 } from "lucide-react";
import { APP_SHARE_URL, shareApp } from "@/components/court/ProposedOrderButton";

const APP_URL = APP_SHARE_URL;

// Link to the companion SA CoParents app (parents' assessments, agreements and communication tools live there).
export const AppLink = () => (
  <section className="rounded-xl border border-border bg-white p-4 sm:p-5 flex flex-wrap items-center gap-4" data-testid="sacoparents-app-link">
    <img src="/sacoparents-app-logo.png" alt="SA CoParents app logo" width={64} height={64} className="h-16 w-16 rounded-2xl shadow-sm shrink-0" data-testid="sacoparents-app-logo" />
    <div className="flex-1 min-w-[200px]">
      <p className="text-xs font-bold uppercase tracking-widest text-brand-purple">Companion app</p>
      <h2 className="text-base md:text-lg font-semibold leading-tight">SA CoParents</h2>
      <p className="text-sm text-muted-foreground">Begin with reflection. Build alignment. Create better agreements — the parents' app at <span className="font-medium text-foreground">sacoparentsapp.online</span>.</p>
    </div>
    <div className="flex flex-wrap gap-2">
      <button type="button" onClick={shareApp} className="inline-flex items-center gap-2 rounded-full border border-border bg-white px-4 py-2 text-sm font-semibold transition-colors hover:border-brand-purple hover:text-brand-purple" data-testid="sacoparents-app-share">
        <Share2 className="h-4 w-4" /> Share
      </button>
      <a href={APP_URL} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 rounded-full bg-primary px-4 py-2 text-sm font-semibold text-primary-foreground transition-transform hover:-translate-y-0.5" data-testid="sacoparents-app-open">
        Open the app <ExternalLink className="h-4 w-4" />
      </a>
    </div>
  </section>
);
