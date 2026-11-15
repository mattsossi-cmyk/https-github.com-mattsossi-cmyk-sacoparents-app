import { useEffect, useState } from "react";
import { AlertTriangle, CalendarDays, FileCheck2, PenLine, RefreshCw, ShieldAlert, Clock } from "lucide-react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";

const Chip = ({ children, tone = "bg-secondary text-[#1F2A44]", testId }) => <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${tone}`} data-testid={testId}>{children}</span>;

// Weekly in-portal digest for the judge: every referred case grouped by hearing date, with this week's filings,
// unsigned Important Notices and orders awaiting acceptance. Snapshot each Monday; "Refresh" rebuilds it now.
export function JudgeDigest({ onOpenCase, refreshKey }) {
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get("/court-dashboard/digest").then((r) => setD(r.data)).catch(() => setD({ groups: [], totals: {} })); }, [refreshKey]);
  const refresh = async () => { setBusy(true); try { const { data } = await api.post("/court-dashboard/digest/refresh"); setD(data); } catch { /* keep the snapshot */ } finally { setBusy(false); } };
  if (!d) return null;
  const t = d.totals || {};
  return (
    <details className="mb-6 rounded-lg border border-border bg-white" data-testid="judge-digest" id="judge-digest" open={Boolean(t.hearings_7d || t.filed_this_week || t.unsigned_notices)}>
      <summary className="flex cursor-pointer flex-wrap items-center justify-between gap-3 px-5 py-4">
        <div>
          <p className="flex items-center gap-2 text-sm font-semibold"><CalendarDays className="h-4 w-4 text-brand-purple" /> Weekly digest · week of {d.week}</p>
          <p className="mt-0.5 flex flex-wrap gap-1.5 text-xs" data-testid="judge-digest-totals">
            <Chip testId="judge-digest-total-cases">{t.cases || 0} case{t.cases === 1 ? "" : "s"}</Chip>
            <Chip tone={t.hearings_7d ? "bg-red-600 text-white" : undefined} testId="judge-digest-total-hearings">{t.hearings_7d || 0} hearing{t.hearings_7d === 1 ? "" : "s"} within 7 days</Chip>
            {t.not_filed_7d > 0 && <Chip tone="bg-red-600 text-white" testId="judge-digest-total-notfiled"><AlertTriangle className="mr-0.5 inline h-3 w-3" />{t.not_filed_7d} not yet filed</Chip>}
            <Chip tone={t.filed_this_week ? "bg-align-green/30 text-green-900" : undefined} testId="judge-digest-total-filed">{t.filed_this_week || 0} filed this week</Chip>
            <Chip tone={t.unsigned_notices ? "bg-amber-100 text-amber-900" : undefined} testId="judge-digest-total-unsigned">{t.unsigned_notices || 0} unsigned notice{t.unsigned_notices === 1 ? "" : "s"}</Chip>
            <Chip testId="judge-digest-total-pending">{t.pending_acceptance || 0} awaiting acceptance</Chip>
          </p>
        </div>
        <span className="flex items-center gap-2 text-xs text-muted-foreground">
          <Clock className="h-3.5 w-3.5" /> Live · {d.built_at?.slice(11, 16)} UTC{d.snapshot_at && <span data-testid="judge-digest-snapshot"> · Monday snapshot {d.snapshot_at.slice(0, 16).replace("T", " ")} UTC</span>}
          <Button size="sm" variant="outline" onClick={(e) => { e.preventDefault(); refresh(); }} disabled={busy} className="h-7 gap-1 text-xs" data-testid="judge-digest-refresh"><RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} /> Refresh</Button>
        </span>
      </summary>
      <div className="border-t border-border px-5 py-4">
        {(d.groups || []).length === 0 ? <p className="text-sm text-muted-foreground" data-testid="judge-digest-empty">No referred cases yet.</p> : (d.groups || []).map((g) => (
          <section key={g.key} className="mb-4 last:mb-0" data-testid={`judge-digest-group-${g.key}`}>
            <h3 className={`text-xs font-bold uppercase tracking-widest ${g.key === "week" ? "text-red-700" : g.key === "past" ? "text-amber-700" : "text-muted-foreground"}`}>{g.label} <span className="font-normal">· {g.items.length}</span></h3>
            <ul className="mt-2 divide-y divide-border">
              {g.items.map((it) => (
                <li key={it.ref_id} className="flex flex-wrap items-center justify-between gap-2 py-2 text-sm" data-testid={`judge-digest-row-${it.ref_id}`}>
                  <div className="min-w-0">
                    <p className="font-semibold">Cause No. {it.cause_number} {it.case_code && <span className="ml-1 font-mono text-xs font-normal text-muted-foreground">{it.case_code}</span>}</p>
                    <p className="text-xs text-muted-foreground">{it.professional_name} · {it.stage}{it.hearing_date ? ` · hearing ${it.hearing_date}` : ""}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {it.hearing_alert && <Chip tone="bg-red-600 text-white" testId={`judge-digest-notfiled-${it.ref_id}`}><AlertTriangle className="mr-0.5 inline h-3 w-3" />{it.hearing_alert.text}</Chip>}
                    {it.protective_order && <Chip tone="bg-red-600 text-white"><ShieldAlert className="mr-0.5 inline h-3 w-3" />Protective order</Chip>}
                    {it.filed_this_week && <Chip tone="bg-align-green/30 text-green-900" testId={`judge-digest-filed-${it.ref_id}`}><FileCheck2 className="mr-0.5 inline h-3 w-3" />Filed this week</Chip>}
                    {it.unsigned_notices.length > 0 && <Chip tone="bg-amber-100 text-amber-900" testId={`judge-digest-unsigned-${it.ref_id}`}><PenLine className="mr-0.5 inline h-3 w-3" />Unsigned notices: Parent {it.unsigned_notices.join(" & ")}</Chip>}
                    {it.pending_acceptance && <Chip tone="bg-align-yellow/40 text-yellow-900" testId={`judge-digest-pending-${it.ref_id}`}>Awaiting acceptance</Chip>}
                    <button type="button" onClick={() => onOpenCase?.(it.ref_id)} className="text-xs font-semibold text-brand-purple underline" data-testid={`judge-digest-open-${it.ref_id}`}>Open case</button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        ))}
        <p className="mt-3 text-[11px] text-muted-foreground">Procedural status only — whether a report was filed and whether each parent has signed the Important Notices. No message text or parent answers.</p>
      </div>
    </details>
  );
}
