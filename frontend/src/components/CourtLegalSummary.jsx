import { CheckCircle2, Circle, ShieldAlert } from "lucide-react";
import { IndividualScaleTable, JointScaleTable } from "@/components/LensScale";
import { CatPill, catKey, TopicStrip } from "@/components/legalreport/TopicStrip";
import { ExhibitAGuide } from "@/components/legalreport/ExhibitAGuide";

const TONE = { "Co-Parenting Ratings (1–10)": "purple", "1–10 Scale Placement — Individual, then Joint": "white", "Safety First — IPV Risk Screening Summary": "orange", "Key Growth Areas — progress at reassessment": "green", "Conflict Resolution Pathways": "teal", "Child-Focused Issues": "blue", "Concise Court / Referral Summary": "court", "Professional Statement": "blue", "Short-Term Goals (30–90 days)": "teal", "Long-Term Goals (6–12 months)": "purple", "Resource & Support Options": "white" };
const TONE_CLS = { purple: "border-[#dcd7e6] bg-[#f3edfb] [&>p:first-child]:text-brand-purple", teal: "border-[#dcd7e6] bg-[#e8f7f7] [&>p:first-child]:text-teal-700", blue: "border-[#dcd7e6] bg-[#eaf4fb] [&>p:first-child]:text-align-blue", green: "border-[#dcd7e6] bg-[#eaf7f1] [&>p:first-child]:text-align-green", orange: "border-[#dcd7e6] bg-[#fff0e8] [&>p:first-child]:text-[#d86936]", court: "border-brand-purple bg-white [&>p:first-child]:text-brand-purple", white: "border-border bg-white [&>p:first-child]:text-muted-foreground" };
const Block = ({ title, children, testId }) => <div className={`rounded-xl border p-4 ${TONE_CLS[TONE[title] || "white"]}`} data-testid={testId}><p className="text-xs font-bold uppercase tracking-widest">{title}</p><div className="mt-2 text-sm space-y-2">{children}</div></div>;
const RISK_STYLE = { "High Risk": "bg-red-100 text-red-800", "Moderate-to-High Risk": "bg-orange-100 text-orange-800", "Moderate Risk": "bg-amber-100 text-amber-800", "Low Risk": "bg-align-green/15 text-align-green", "Not assessed": "bg-secondary text-muted-foreground" };
const Score = ({ s }) => s?.score ? <span className="inline-flex items-center gap-2"><span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-brand-purple text-sm font-bold text-white">{s.score}</span><span>{s.label}{s.mode ? ` · ${s.mode} Mode` : ""}</span></span> : <span className="text-muted-foreground">—</span>;

export function GrowthList({ items = [], testId }) {
  return <ul className="space-y-1" data-testid={testId}>{items.map((g, i) => <li key={i} className="flex items-start gap-2">{g.met ? <CheckCircle2 className="h-4 w-4 shrink-0 text-align-green" /> : <Circle className="h-4 w-4 shrink-0 text-muted-foreground" />}<span className={g.met ? "" : "text-muted-foreground"}>{g.text}{g.met && <span className="ml-1 text-[10px] font-semibold text-align-green">MET</span>}</span></li>)}</ul>;
}

export function GrowthProgress({ met = 0, total = 0, testId }) {
  const pct = total ? Math.round((met / total) * 100) : 0;
  return (
    <div className="mt-1 mb-2" data-testid={testId} role="progressbar" aria-valuenow={met} aria-valuemin={0} aria-valuemax={total}>
      <div className="h-2 w-full overflow-hidden rounded-full bg-secondary"><div className="h-full rounded-full bg-align-green transition-[width] duration-500" style={{ width: `${pct}%` }} /></div>
      <p className="mt-1 text-[11px] text-muted-foreground">{total ? `${met} of ${total} growth areas met (${pct}%)` : "No growth areas recorded"}</p>
    </div>
  );
}

const CAT_STYLE = { Aligned: "bg-align-green/15 text-align-green", "Partly aligned": "bg-amber-100 text-amber-800", Different: "bg-orange-100 text-orange-800", "One parent answered": "bg-secondary text-muted-foreground", "Neither answered": "bg-secondary text-muted-foreground" };

// Court-safe snapshot of a Legal Lens Report (Parts 1/2/3) frozen with the submission: Part 2 counts + Part 3 conclusions, options and unresolved issues.
function LensV3Summary({ s, autoTour = false, tourKey = "" }) {
  const names = s.parent_names || {};
  return (
    <div className="space-y-3" data-testid="court-legal-summary-v3">
      <Block title="Legal Lens Report — released document" testId="court-v3-head">
        <p className="text-sm">Version {s.version} · finalized {String(s.finalized_at || "").slice(0, 10)} · 4-page report with Exhibit A (2 pages) · SHA-256 {String(s.sha256 || "").slice(0, 16)}…</p>
        <p className="text-xs text-muted-foreground mt-1">{s.role}{s.scope ? ` · ${s.scope}` : ""}{s.period ? ` · ${s.period}` : ""}</p>
      </Block>
      <Block title="Professional findings (page 2)" testId="court-v3-findings">
        {[["observations", "Observations"], ["conclusions", "Conclusions"], ["safety", "Safety and protective concerns"], ["limits", "Limits"]].map(([k, t]) => s[k] ? <p key={k} className="text-sm mt-1"><b>{t}.</b> {s[k]}</p> : null)}
      </Block>
      <Block title="Options proposed and open issues" testId="court-v3-options">
        <p className="text-sm">{s.proposed}</p>
        {s.open_issues?.length ? <ul className="mt-2 list-disc pl-5 text-sm">{s.open_issues.map((i) => <li key={i}>{i}</li>)}</ul> : null}
      </Block>
      <Block title="Exhibit A — where the parents align and differ" testId="court-v3-topics">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <p className="text-xs text-muted-foreground">{names.a || "Parent A"} · {names.b || "Parent B"} · every category confirmed by the professional before release</p>
          <ExhibitAGuide autoOpen={autoTour} seenKey={tourKey} />
        </div>
        <div className="lr lr-inline"><TopicStrip topics={s.topics || []} testId="court-v3-topic-strip" /></div>
        <ul className="lr lr-inline text-sm space-y-1 mt-2">{(s.topics || []).map((t, i) => <li key={i} className="flex justify-between items-center gap-3"><span>{t.label}</span><CatPill cat={catKey(t)} label={t.category} /></li>)}</ul>
      </Block>
    </div>
  );
}

function LensV2Summary({ s }) {
  const c = s.counts || {};
  return (
    <div className="space-y-3" data-testid="court-legal-summary">
      <Block title="Legal Lens Report — appointment" testId="court-lens-appointment"><p>{s.role || "Appointed professional"}{s.period ? ` · period covered ${s.period}` : ""}</p>{s.scope && <p className="whitespace-pre-wrap text-muted-foreground">{s.scope}</p>}</Block>
      <Block title="Part 2 — Assessment Comparison (reported perspectives, not findings)" testId="court-lens-part2">
        <p className="text-xs text-muted-foreground">Aligned {c.aligned ?? 0} · Partly aligned {c.partly_aligned ?? 0} · Different {c.different ?? 0} · One parent answered {c.one_parent ?? 0} · Neither {c.neither ?? 0}</p>
        <ul className="grid gap-1 sm:grid-cols-2">{(s.topics || []).map((t) => <li key={t.label} className="flex flex-wrap items-center gap-2"><span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${CAT_STYLE[t.category] || CAT_STYLE["Neither answered"]}`}>{t.category || "—"}</span><span className="font-medium">{t.label}</span></li>)}</ul>
      </Block>
      {s.conclusions && <Block title="Part 3 — Conclusions within the scope of the appointment" testId="court-lens-conclusions"><p className="whitespace-pre-wrap">{s.conclusions}</p></Block>}
      <div className="grid gap-3 sm:grid-cols-2">
        {s.unresolved && <Block title="Part 3 — Unresolved issues" testId="court-lens-unresolved"><p className="whitespace-pre-wrap">{s.unresolved}</p></Block>}
        {s.options && <Block title="Part 3 — Options or recommendations" testId="court-lens-options"><p className="whitespace-pre-wrap">{s.options}</p></Block>}
      </div>
      <p className="text-xs text-muted-foreground">{s.attestation ? `Signed electronically by ${s.attestation.name} · ${s.attestation.at?.slice(0, 10)}` : ""}{s.finalized_at ? ` · report finalized ${s.finalized_at.slice(0, 10)}` : ""} · Parts 1 and 2 are what each parent reported; only Part 3 is the professional's finding.</p>
    </div>
  );
}

export function CourtLegalSummary({ s, autoTour = false, tourKey = "" }) {
  if (!s) return null;
  if (s.format === "lens_v3") return <LensV3Summary s={s} autoTour={autoTour} tourKey={tourKey} />;
  if (s.format === "lens_v2") return <LensV2Summary s={s} />;
  const names = s.parent_names || {};
  return (
    <div className="space-y-3" data-testid="court-legal-summary">
      <Block title="Co-Parenting Ratings (1–10)" testId="court-legal-ratings">
        <div className="grid gap-2 sm:grid-cols-3">
          <div><p className="text-xs text-muted-foreground">{names.a || "Parent A"}</p><Score s={s.ratings?.parent_a} /></div>
          <div><p className="text-xs text-muted-foreground">{names.b || "Parent B"}</p><Score s={s.ratings?.parent_b} /></div>
          <div><p className="text-xs text-muted-foreground">Joint dynamic</p><Score s={s.ratings?.joint} /></div>
        </div>
      </Block>
      {s.scale_table && <Block title="1–10 Scale Placement — Individual, then Joint" testId="court-legal-scale">
        <div className="space-y-5">
          <IndividualScaleTable scale={s.scale_table} row={s.placement?.a} rating={s.ratings?.parent_a?.score} role="a" name={names.a} growth={s.growth?.a} />
          <IndividualScaleTable scale={s.scale_table} row={s.placement?.b} rating={s.ratings?.parent_b?.score} role="b" name={names.b} growth={s.growth?.b} />
          <JointScaleTable scale={s.scale_table} row={s.placement?.joint} rating={s.ratings?.joint?.score} />
        </div>
        <p className="text-[11px] italic text-muted-foreground">Reference scale recorded by the professional at finalization; placements are professional ratings, not court findings.</p>
      </Block>}
      <Block title="Safety First — IPV Risk Screening Summary" testId="court-legal-risk">
        <p className="text-xs text-muted-foreground">Family Violence assessments: Parent A {s.fv_received?.a || "—"} · Parent B {s.fv_received?.b || "—"} · Joint process appropriate: <strong>{s.joint_process_appropriate || "—"}</strong></p>
        <ul className="grid gap-1 sm:grid-cols-2">{(s.risk_screening || []).map((r) => <li key={r.label} className="flex flex-wrap items-center gap-2"><span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${RISK_STYLE[r.level] || RISK_STYLE["Not assessed"]}`}>{r.level}</span><span className="font-medium">{r.label}</span>{r.note && <span className="text-xs text-muted-foreground">— {r.note}</span>}</li>)}</ul>
        {s.safety_takeaway && <p className="flex gap-2 rounded-md bg-amber-50 p-2 text-xs"><ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" /><span><strong>Takeaway:</strong> {s.safety_takeaway}</span></p>}
        <p className="text-[11px] italic text-muted-foreground">Screening summary recorded by the professional; not a finding that any allegation is true.</p>
      </Block>
      <Block title="Key Growth Areas — progress at reassessment" testId="court-legal-growth">
        <div className="grid gap-3 sm:grid-cols-2">
          {["a", "b"].map((r) => { const items = s.growth?.[r] || []; const met = items.filter((g) => g.met).length; return <div key={r}><p className="font-semibold">{names[r] || `Parent ${r.toUpperCase()}`} <span className="text-xs text-muted-foreground">({met} of {items.length} met)</span></p><GrowthProgress met={met} total={items.length} testId={`court-legal-growth-progress-${r}`} /><GrowthList items={items} testId={`court-legal-growth-${r}`} /></div>; })}
        </div>
      </Block>
      <Block title="Conflict Resolution Pathways" testId="court-legal-pathway">
        {(s.pathways || (s.pathway ? [s.pathway] : [])).length ? <ul className="list-disc pl-4">{(s.pathways || [s.pathway]).map((p) => <li key={p}><strong>{p}</strong></li>)}</ul> : <p><strong>Not selected</strong></p>}
        {s.pathway_rationale && <p className="whitespace-pre-wrap text-muted-foreground">{s.pathway_rationale}</p>}
      </Block>
      {s.child_focus?.length > 0 && <Block title="Child-Focused Issues" testId="court-legal-child-focus"><ul className="list-disc pl-4 space-y-1">{s.child_focus.map((c) => <li key={c.label}><strong>{c.label}</strong>{c.note ? ` — ${c.note}` : ""}</li>)}</ul></Block>}
      {s.court_summary && <Block title="Concise Court / Referral Summary" testId="court-legal-court-summary"><p className="whitespace-pre-wrap">{s.court_summary}</p></Block>}
      {s.research_sources?.citations?.length > 0 && <Block title="Research Base — Sources" testId="court-legal-research-sources"><ol className="list-decimal pl-4 space-y-0.5 text-xs">{s.research_sources.citations.map((c) => <li key={c.index}><a href={c.url} target="_blank" rel="noreferrer" className="text-brand-purple underline break-all">{c.url}</a></li>)}</ol><p className="text-[11px] italic text-muted-foreground mt-1">{s.research_sources.note}</p></Block>}
      {s.professional_summary && <Block title="Professional Statement" testId="court-legal-statement"><p className="whitespace-pre-wrap">{s.professional_summary}</p><p className="text-[11px] italic text-muted-foreground">The professional's own judgment, distinct from parent-reported information and system/AI summaries.</p></Block>}
      <div className="grid gap-3 sm:grid-cols-2">
        <Block title="Short-Term Goals (30–90 days)" testId="court-legal-short"><ul className="list-disc pl-4 space-y-1">{(s.short_term_goals || []).map((g, i) => <li key={i}>{g}</li>)}</ul></Block>
        <Block title="Long-Term Goals (6–12 months)" testId="court-legal-long"><ul className="list-disc pl-4 space-y-1">{(s.long_term_goals || []).map((g, i) => <li key={i}>{g}</li>)}</ul></Block>
      </div>
      {s.resources?.length > 0 && <Block title="Resource & Support Options" testId="court-legal-resources"><ul className="space-y-1">{s.resources.map((r, i) => <li key={i}><span className="text-xs font-semibold text-brand-purple">{r.category}</span> · <strong>{r.resource}</strong>{r.focus && <span className="text-muted-foreground"> — {r.focus}</span>}</li>)}</ul></Block>}
      <p className="text-xs text-muted-foreground">Reassessment {s.reassess_interval ? s.reassess_interval.toLowerCase() : "—"}{s.next_review_date ? ` · next review ${s.next_review_date}` : ""}{s.finalized_at ? ` · report finalized ${s.finalized_at.slice(0, 10)}` : ""}</p>
    </div>
  );
}
