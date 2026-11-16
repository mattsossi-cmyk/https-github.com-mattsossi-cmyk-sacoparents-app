import { useEffect, useState } from "react";
import { BookOpen, ChevronLeft, ChevronRight, ExternalLink } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { CAT, CatPill } from "./TopicStrip";

const STEPS = [
  { t: "What Exhibit A is", b: "Exhibit A — Summary of the Parents' Situation — is the two-page attachment at the end of every Legal Lens Report. It restates what each parent reported and how their answers compare. It is not a finding, a recommendation or an order; the professional's findings are on page 2 of the report itself." },
  { t: "Page 1 · Where the parents stand", b: "The framed box lists, in the professional's words, where the parents agree and where they ultimately conflict. Each conflict shows what Parent A wants, what Parent B wants, and whether the issue is Open, Resolved, or not yet raised. The required safety statement under the box never names which party raised a concern." },
  { t: "Page 1 · The parents and the child, in brief", b: "Short, neutral briefs for Parent A, Parent B and the child, written by the appointed professional from the court-selected sources. Parent A is always listed first by fixed rule — the order carries no meaning. Children appear by initials and age only." },
  { t: "Page 2 · The colour-coded comparison", b: "Each row is one question both parents were asked in the same words. The pill shows how the two answers compare; the summary gives each answer in plain words (A: … B: …). Every category was confirmed by the professional before release.", pills: true },
  { t: "What the colours do not mean", b: "\"Different\" means the two answers differ — not that either parent is wrong. \"One parent answered\" and \"Neither answered\" are never counted against a parent; a source not completed is simply not compared. \"Not included\" marks an answer the professional withheld (logged). Screening answers are never shown." },
];

export function ExhibitAGuide({ variant = "button", className = "", autoOpen = false, seenKey = "" }) {
  const [open, setOpen] = useState(false);
  const [i, setI] = useState(0);
  const [auto, setAuto] = useState(false);
  const manual = () => { setAuto(false); setI(0); setOpen(true); };
  useEffect(() => {
    if (!autoOpen || !seenKey) return;
    try {
      if (localStorage.getItem(seenKey)) return;
    } catch { return; }
    // Mark as seen only when the tour actually opens (StrictMode/dev double-runs effects and clears the first timer).
    const t = setTimeout(() => {
      try { localStorage.setItem(seenKey, new Date().toISOString()); } catch { /* storage unavailable */ }
      setAuto(true); setI(0); setOpen(true);
    }, 600);
    return () => clearTimeout(t);
  }, [autoOpen, seenKey]);
  const s = STEPS[i];
  const sample = `${process.env.REACT_APP_BACKEND_URL}/api/joint/sample-exhibit-a/pdf?inline=1`;
  const trigger = variant === "hb"
    ? <button type="button" className={`hb ghost ${className}`} onClick={manual} data-testid="exhibit-a-guide-btn"><BookOpen size={14} /> How to read Exhibit A</button>
    : <button type="button" className={`inline-flex items-center gap-2 rounded-md border border-border bg-white px-3 py-2 text-sm font-semibold hover:bg-secondary ${className}`} onClick={manual} data-testid="exhibit-a-guide-btn"><BookOpen className="h-4 w-4" /> How to read Exhibit A</button>;
  return (
    <>
      {trigger}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto" data-testid="exhibit-a-guide">
          <DialogHeader>
            <DialogTitle className="text-base">Guided tour · Exhibit A <span className="text-xs font-normal text-muted-foreground ml-2" data-testid="exhibit-a-guide-step">Step {i + 1} of {STEPS.length}</span></DialogTitle>
            <DialogDescription className="sr-only">A short guided tour of how to read Exhibit A's colour-coded comparison.</DialogDescription>
          </DialogHeader>
          <div className="flex gap-1 mb-1" aria-hidden="true">{STEPS.map((_, n) => <span key={n} className={`h-1.5 flex-1 rounded-full ${n <= i ? "bg-brand-purple" : "bg-secondary"}`} />)}</div>
          {auto && i === 0 && <p className="text-xs text-muted-foreground" data-testid="exhibit-a-guide-auto-note">Shown once, the first time you open this report. You can reopen it any time from "How to read Exhibit A".</p>}
          <h3 className="font-semibold text-base" data-testid="exhibit-a-guide-title">{s.t}</h3>
          <p className="text-sm text-muted-foreground" data-testid="exhibit-a-guide-body">{s.b}</p>
          {s.pills && (
            <ul className="lr lr-inline space-y-2 text-sm" data-testid="exhibit-a-guide-pills">
              {[["aligned", "both parents reported the same approach or view"], ["partly_aligned", "the answers overlap but differ in method, timing or degree"], ["different", "the answers point in different directions"], ["one_parent", "only one parent answered this question"], ["neither", "neither parent answered"]].map(([k, d]) => (
                <li key={k} className="flex items-start gap-2"><CatPill cat={k} /><span>— {d}</span></li>
              ))}
            </ul>
          )}
          <div className="flex flex-wrap items-center justify-between gap-2 mt-2">
            <a href={sample} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-purple underline" data-testid="exhibit-a-guide-sample"><ExternalLink className="h-3.5 w-3.5" /> Open the sample Exhibit A (fictional family)</a>
            <div className="flex gap-2">
              <button type="button" className="inline-flex items-center gap-1 rounded-md border border-border px-3 py-1.5 text-sm font-semibold disabled:opacity-40" disabled={i === 0} onClick={() => setI(i - 1)} data-testid="exhibit-a-guide-prev"><ChevronLeft className="h-4 w-4" /> Back</button>
              {i < STEPS.length - 1
                ? <button type="button" className="inline-flex items-center gap-1 rounded-md bg-primary px-3 py-1.5 text-sm font-semibold text-primary-foreground" onClick={() => setI(i + 1)} data-testid="exhibit-a-guide-next">Next <ChevronRight className="h-4 w-4" /></button>
                : <button type="button" className="inline-flex items-center gap-1 rounded-md bg-primary px-3 py-1.5 text-sm font-semibold text-primary-foreground" onClick={() => setOpen(false)} data-testid="exhibit-a-guide-done">Done</button>}
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}

export const CAT_LEGEND = CAT;
