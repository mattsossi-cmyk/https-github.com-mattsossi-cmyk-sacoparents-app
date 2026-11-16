import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Download } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { FrameworkPanel } from "@/components/FrameworkPanel";
import { IndividualSummaries } from "@/components/IndividualSummaries";

export const STATEMENT_FIELDS = [
  ["role_basis", "Role and basis of involvement", "How you came to facilitate this matter (court referral, appointment, parties' agreement) and your professional role.", "Case, role & process"],
  ["process_summary", "Process completed by the parents", "What each parent completed independently and how the Joint Alignment Report was produced.", "Case, role & process"],
  ["alignment_areas", "Where the Parents Agree / Are Aligned", "Shared priorities, agreements, common child-focused goals, parenting practices, schedules, educational or medical decisions, communication expectations and other areas of alignment reflected in the Joint Report.", "Parent Alignment — Based on Joint Report"],
  ["further_attention", "Where the Parents Do Not Agree / Are Not Aligned", "Unresolved issues, differing priorities or positions, parenting-plan disagreements, communication concerns, educational or medical differences and other areas of non-alignment reflected in the Joint Report.", "Parent Alignment — Based on Joint Report"],
  ["partial_alignment", "Partial Alignment / Potential Areas for Agreement", "Areas where the parents share some common ground and further discussion, professional guidance or mediation may help produce agreement.", "Parent Alignment — Based on Joint Report"],
  ["alignment_summary", "Professional Alignment Summary", "Summarize the significant areas of agreement and disagreement, their relationship to the child's needs, and issues that may need further resolution.", "Parent Alignment — Based on Joint Report"],
  ["resources_considered", "Resources / Interventions Considered", "Structures, resources or interventions considered during the process.", "Conflict Management"],
  ["safety_considerations", "Safety considerations (optional)", "Any safety-related process notes in neutral language. Leave blank if none.", "Conflict Management"],
  ["current_status", "Current Status", "Where the matter stands today (assessments, sessions, agreement work).", "Roadmap"],
  ["next_steps", "Recommended next steps for facilitation", "Facilitation steps only — no recommendations about conservatorship or possession.", "Roadmap"],
  ["observations", "Professional Observations", "Neutral observations from the report and any facilitated conversation. Use both parents' own framing where possible.", "Professional Summary"],
];

// Section 12 of the Professional Legal Report: the professional's own statement (role, materials, Co-Parenting Ability Level, alignment, roadmap).
// Stored at joint_reports.professional_statement; frozen into every court submission.
export function StatementFields({ rid, onStageChange }) {
  const [data, setData] = useState(null);
  const [st, setSt] = useState({});
  const [busy, setBusy] = useState(false);
  const load = () => { api.get(`/joint/reports/${rid}/professional-statement`).then((r) => { setData(r.data); setSt(r.data.statement); onStageChange?.(r.data.stage); }).catch(() => {}); };
  useEffect(() => { load(); }, [rid]); // eslint-disable-line react-hooks/exhaustive-deps
  const save = async (status) => {
    setBusy(true);
    try {
      const { data: d } = await api.put(`/joint/reports/${rid}/professional-statement`, { ...st, status });
      setSt(d.statement); setData((x) => ({ ...x, statement: d.statement, stage: d.stage })); onStageChange?.(d.stage);
      toast.success(status === "ready" ? "Professional Statement marked ready" : "Statement draft saved");
    } catch (e) { toast.error(formatApiError(e)); }
    finally { setBusy(false); }
  };
  if (!data) return <p className="text-sm text-muted-foreground" data-testid="statement-loading">Loading statement…</p>;
  const ready = st.status === "ready";
  return (
    <div className="space-y-4" data-testid="professional-statement-section">
      <p className="text-sm text-muted-foreground">Your account of the process, the Co-Parenting Ability Level, parent alignment and the facilitation roadmap. Printed as Section 12 of this report and frozen with every court submission. Visible to you and the court only — never to the parents. The system blocks custody recommendations.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm"><span className="font-medium">Role</span>
          <select value={st.role || ""} onChange={(e) => setSt({ ...st, role: e.target.value })} className="mt-1.5 h-10 w-full rounded-md border border-input bg-white px-3 text-sm" data-testid="statement-role">
            <option value="">Select…</option>{(data.roles || []).map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </label>
        <fieldset className="text-sm" data-testid="statement-materials"><legend className="font-medium">Materials Reviewed</legend>
          <div className="mt-1.5 grid grid-cols-2 gap-1">
            {(data.materials || []).map((m) => (
              <label key={m} className="flex items-center gap-2 text-xs"><input type="checkbox" checked={(st.materials_reviewed || []).includes(m)} onChange={() => setSt({ ...st, materials_reviewed: (st.materials_reviewed || []).includes(m) ? st.materials_reviewed.filter((x) => x !== m) : [...(st.materials_reviewed || []), m] })} data-testid={`statement-material-${m.replace(/\W+/g, "-").toLowerCase()}`} />{m}</label>
            ))}
          </div>
        </fieldset>
      </div>
      {data.findings && (
        <div className="rounded-lg border border-border bg-secondary/30 p-4" data-testid="statement-findings">
          <p className="text-sm font-semibold">Joint Assessment Findings <span className="text-xs font-normal text-muted-foreground">— infused automatically into the report</span></p>
          <div className="mt-2 grid gap-3 sm:grid-cols-3 text-xs">
            {[["alignment", "Areas of alignment"], ["differences", "Differences in perspective"], ["child_focused", "Child-focused considerations"]].map(([k, t]) => (
              <div key={k} data-testid={`statement-findings-${k}`}><p className="font-bold uppercase tracking-widest text-muted-foreground">{t} ({data.findings[k].length})</p>
                <ul className="mt-1 space-y-1">{data.findings[k].slice(0, 6).map((x, i) => <li key={i} className="pl-3 relative before:absolute before:left-0 before:content-['•']">{x}</li>)}{data.findings[k].length === 0 && <li className="italic">None identified.</li>}</ul>
              </div>
            ))}
          </div>
        </div>
      )}
      <FrameworkPanel st={st} setSt={setSt} suggestion={data.suggested_score} tiers={data.tiers} subjectOptions={data.subject_options || []} library={data.library || {}} orgLibrary={data.org_library || {}} organization={data.organization || ""}
        onLibraryChange={(lib) => setData((x) => ({ ...x, library: lib }))} onOrgLibraryChange={(lib) => setData((x) => ({ ...x, org_library: lib }))} lastSubmittedScore={(data.submissions || []).slice(-1)[0]?.level_score} />
      <div className="grid gap-4">
        {STATEMENT_FIELDS.map(([k, label, hint, group], i) => (
          <div key={k}>
            {STATEMENT_FIELDS[i - 1]?.[3] !== group && <p className="mb-2 mt-2 text-xs font-bold uppercase tracking-widest text-brand-purple" data-testid={`statement-group-${group.split(" ")[0].toLowerCase()}`}>{group}{group.startsWith("Parent Alignment") && <span className="block font-normal normal-case tracking-normal text-muted-foreground">Use the Joint Assessment Findings above to identify where the parents are aligned, where they are not, and which unresolved issues may need additional professional support or conflict-management intervention.</span>}</p>}
            <label className="block text-sm">
              <span className="font-medium">{label}</span>
              <span className="block text-xs text-muted-foreground">{hint}</span>
              <Textarea value={st[k] || ""} onChange={(e) => setSt({ ...st, [k]: e.target.value })} className="mt-1.5 min-h-[88px]" data-testid={`statement-${k}`} />
            </label>
          </div>
        ))}
      </div>
      <IndividualSummaries rid={rid} />
      <div className="flex flex-wrap items-center gap-2">
        <Button size="sm" variant="outline" onClick={() => save("draft")} disabled={busy} data-testid="statement-save-draft-btn">Save statement draft</Button>
        <Button size="sm" onClick={() => save("ready")} disabled={busy} data-testid="statement-mark-ready-btn">{ready ? "Update & keep ready" : "Mark statement ready"}</Button>
        {st.version && <Button size="sm" variant="ghost" asChild data-testid="statement-pdf-btn"><a href={`${process.env.REACT_APP_BACKEND_URL}/api/cases/${rid}/professional-report/pdf`} download><Download className="h-4 w-4 mr-1" /> Full report PDF</a></Button>}
        {st.updated_at && <span className="text-xs text-muted-foreground" data-testid="statement-status">{ready ? "Ready" : "Draft"} · v{st.version} · saved {st.updated_at.slice(0, 16).replace("T", " ")}</span>}
      </div>
    </div>
  );
}
