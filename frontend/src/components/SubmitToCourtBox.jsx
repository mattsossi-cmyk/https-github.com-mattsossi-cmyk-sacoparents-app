import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Lock, ShieldCheck } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { CaseProgress } from "@/components/CaseProgress";
import { ScoreTrendChart } from "@/components/ScoreTrendChart";
import { ReassessmentCompare } from "@/components/ReassessmentCompare";
import { SubmissionReceipt } from "@/components/SubmissionReceipt";

// Frozen, hash-sealed submission of the ONE Professional Legal Report (+ Joint / Individual reports, optional Agreement) to the referring court.
export function SubmitToCourtBox({ rid, canSubmit, lensStatus }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [attest, setAttest] = useState(false);
  const [includeSources, setIncludeSources] = useState(false);
  const [agreementId, setAgreementId] = useState("");
  const [packetUrl, setPacketUrl] = useState(null);
  const [previewing, setPreviewing] = useState(false);
  const [mode, setMode] = useState(null);
  const [receipt, setReceipt] = useState(null);
  const load = () => { api.get(`/joint/reports/${rid}/professional-statement`).then((r) => setData(r.data)).catch(() => {}); };
  useEffect(() => { load(); }, [rid, lensStatus]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!data) return null;
  const court = data.court;
  const packetMode = mode || data.packet?.mode || "joint";
  const statementReady = data.statement?.status === "ready";
  const lensFinal = ["final", "submitted_to_court"].includes(data.legal_lens?.status);
  const subs = data.submissions || [];
  const submittable = court?.judge_email && canSubmit && statementReady && lensFinal;
  const body = () => ({ include_research_sources: includeSources, agreement_report_id: agreementId || null, packet_mode: packetMode });
  const previewPacket = async () => {
    setPreviewing(true);
    try {
      const r = await api.post(`/joint/reports/${rid}/court-packet-preview`, body(), { responseType: "blob" });
      if (packetUrl) URL.revokeObjectURL(packetUrl);
      setPacketUrl(URL.createObjectURL(r.data));
      toast.success("Preview built — this is exactly what the court will receive. Nothing has been submitted.");
    } catch (e) { toast.error(formatApiError(e)); } finally { setPreviewing(false); }
  };
  const submit = async () => {
    if (!window.confirm(`Submit the Professional Legal Report and the ${packetMode === "individual" ? "Individual Perspective Reports" : "Joint Report"} to the court? The documents will be locked, timestamped and placed in the Judge Portal.`)) return;
    setBusy(true);
    try {
      const { data: d } = await api.post(`/joint/reports/${rid}/submit-to-court`, { attest, ...body() });
      toast.success(`Submitted to court — version ${d.submission.version} locked`);
      setReceipt(d.submission); setMode(null); setAttest(false); load();
    } catch (e) { toast.error(formatApiError(e)); }
    finally { setBusy(false); }
  };
  if (!court?.judge_email) return <p className="mt-4 text-xs text-muted-foreground" data-testid="submit-not-court-case">This case was not referred by a court. To share the report with a judge, use Court Packets below.</p>;
  return (
    <div className="mt-5 rounded-xl border-2 border-brand-purple/30 bg-brand-purple/5 p-5" data-testid="submit-to-court-box">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <p className="text-sm font-semibold">Submit to {court.court_name || "the court"} <span className="font-normal text-muted-foreground">· Cause No. {court.cause_number} · {court.judge_name}</span></p>
      </div>
      <CaseProgress stage={data.stage} />
      <ul className="mb-3 mt-3 space-y-1 text-sm" data-testid="submit-checklist">
        <li className="flex items-center gap-2" data-testid="submit-check-lens"><span className={`h-2.5 w-2.5 rounded-full ${lensFinal ? "bg-align-green" : "bg-muted-foreground/40"}`} />Professional Legal Report finalized (signed in Section 11){!lensFinal && <Link to={`/cases/${rid}/professional-report`} className="text-xs font-semibold text-brand-purple underline">open report</Link>}</li>
        <li className="flex items-center gap-2" data-testid="submit-check-statement"><span className={`h-2.5 w-2.5 rounded-full ${statementReady ? "bg-align-green" : "bg-muted-foreground/40"}`} />Professional Statement (Section 12) marked ready</li>
        <li className="flex items-center gap-2" data-testid="submit-check-parents"><span className={`h-2.5 w-2.5 rounded-full ${canSubmit ? "bg-align-green" : "bg-muted-foreground/40"}`} />Both parents completed their assessments</li>
      </ul>
      <fieldset className="mb-3 rounded-md border border-border bg-white p-3 text-sm" data-testid="packet-mode">
        <legend className="px-1 text-xs font-bold uppercase tracking-widest text-brand-purple">Packet format</legend>
        <div className="flex flex-wrap gap-4">
          {[["joint", "Joint Report", "One combined report comparing both parents' perspectives."], ["individual", "Individual Perspective Reports", "Two separate per-parent sections in one packet; neither references the other parent."]].map(([v, l, h]) => (
            <label key={v} className={`flex flex-1 cursor-pointer items-start gap-2 rounded-md border p-2 ${packetMode === v ? "border-brand-purple bg-brand-purple/5" : "border-border"} ${v === "joint" && data.packet?.joint_paused ? "opacity-50" : ""}`}>
              <input type="radio" name="packet_mode" value={v} checked={packetMode === v} disabled={!submittable || (v === "joint" && data.packet?.joint_paused)} onChange={() => setMode(v)} className="mt-1" data-testid={`packet-mode-${v}`} />
              <span><span className="font-medium">{l}</span><span className="block text-xs text-muted-foreground">{h}</span></span>
            </label>
          ))}
        </div>
        {data.packet?.joint_paused && <p className="mt-2 text-xs text-muted-foreground" data-testid="packet-mode-paused-note">Joint features are paused for this case, so the Individual format is used. You can switch back after resuming.</p>}
        <p className="mt-2 text-xs text-muted-foreground">The packet always carries the Professional Legal Report first. Changing the format between submissions is recorded in the case log.</p>
      </fieldset>
      {lensFinal && data.legal_lens?.has_research_base && (
        <label className="mb-3 flex items-start gap-2 text-sm cursor-pointer rounded-md border border-teal-200 bg-white p-3" data-testid="submit-include-sources-label">
          <input type="checkbox" checked={includeSources} onChange={(e) => setIncludeSources(e.target.checked)} className="mt-1" disabled={!submittable} data-testid="submit-include-sources" />
          <span>Include <strong>Research Base sources</strong> — the judge sees the citation list (URLs only) from the report's Options &amp; Resources research footer. No findings or recommendations are drawn from them.</span>
        </label>
      )}
      {data.agreement_options?.length > 0 && (
        <label className={`mb-3 flex items-start gap-2 text-sm cursor-pointer rounded-md border bg-white p-3 ${data.agreement_safety?.flagged ? "border-red-300" : "border-border"}`} data-testid="submit-include-agreement-label">
          <input type="checkbox" checked={!!agreementId} onChange={(e) => { if (e.target.checked && data.agreement_safety?.flagged && !window.confirm("Safety indicators exist for these parents. The attached agreement will be the Parallel Parenting variant (written-only communication, neutral exchanges, no direct negotiation). Attach anyway?")) return; setAgreementId(e.target.checked ? data.agreement_options[0].id : ""); }} className="mt-1" disabled={!submittable} data-testid="submit-include-agreement" />
          <span className="flex-1">Also attach the parents' completed <strong>Child-Focused Co-Parenting Agreement</strong>. The judge receives it hash-sealed in the same frozen packet, with a neutral summary card.
            {data.agreement_safety?.flagged && <span className="mt-2 block rounded-md border border-red-200 bg-red-50 p-2 text-xs text-red-800" data-testid="submit-agreement-safety-warning"><strong>Safety Override applies.</strong> {data.agreement_safety.reasons.join(" ")} The agreement will be rendered as a Parallel Parenting structure and the judge's card will show the override.</span>}
            {agreementId && data.agreement_options.length > 1 && (
              <select value={agreementId} onChange={(e) => setAgreementId(e.target.value)} className="mt-2 block h-9 w-full rounded-md border border-input bg-white px-2 text-sm" data-testid="submit-agreement-select">
                {data.agreement_options.map((a) => <option key={a.id} value={a.id}>{a.case_code} · {a.child_name} · {a.date}</option>)}
              </select>
            )}
            {agreementId && data.agreement_options.length === 1 && <span className="block mt-1 text-xs text-muted-foreground" data-testid="submit-agreement-picked">{data.agreement_options[0].case_code} · {data.agreement_options[0].date}</span>}
          </span>
        </label>
      )}
      <label className="flex items-start gap-2 text-sm cursor-pointer" data-testid="submit-attest-label">
        <input type="checkbox" checked={attest} onChange={(e) => setAttest(e.target.checked)} className="mt-1" disabled={!submittable} data-testid="submit-attest" />
        <span>{data.attestation_text}</span>
      </label>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button variant="outline" onClick={previewPacket} disabled={!submittable || busy} className="flex-1 h-11 border-brand-purple/40 text-brand-purple" data-testid="preview-court-packet-btn">{previewing ? "Building preview…" : "Preview exact court packet (PDF)"}</Button>
      </div>
      {packetUrl && <iframe title="Court packet preview" src={packetUrl} className="mt-3 h-[70vh] w-full rounded-lg border border-border" data-testid="court-packet-preview-frame" />}
      <Button onClick={submit} disabled={!submittable || !attest || busy} className="mt-4 w-full h-14 text-base font-bold tracking-wide bg-brand-purple hover:bg-brand-purple/90 text-white" data-testid="submit-to-court-btn">
        <Lock className="h-5 w-5 mr-2" /> {busy ? "Submitting…" : `SUBMIT PROFESSIONAL LEGAL REPORT + ${packetMode === "individual" ? "INDIVIDUAL PERSPECTIVE REPORTS" : "JOINT REPORT"} TO COURT`}
      </Button>
      {!submittable && <p className="mt-2 text-xs text-muted-foreground" data-testid="submit-blocked-reason">{!canSubmit ? "Both parents must complete their assessments first." : !lensFinal ? "Finalize the Professional Legal Report (sign it in Section 11) to enable submission." : !statementReady ? "Mark the Professional Statement (Section 12) ready to enable submission." : ""}</p>}
      <SubmissionReceipt sub={receipt} onClose={() => setReceipt(null)} />
      {subs.length > 0 && <div className="mt-4 space-y-4"><ReassessmentCompare history={data.level_history || []} /><ScoreTrendChart history={data.level_history || []} /></div>}
      {subs.length > 0 && (
        <ul className="mt-4 space-y-1.5 text-sm" data-testid="court-submissions-list">
          {subs.map((s) => <li key={s.version} className="flex flex-wrap items-center gap-2 rounded-md bg-white px-3 py-2 border border-border"><ShieldCheck className="h-4 w-4 text-align-green" /><span className="font-semibold">Version {s.version}</span><span className="rounded-full bg-secondary px-2 py-0.5 text-xs" data-testid={`submission-format-${s.version}`}>{s.packet_label || "Joint Report"}</span><span className="text-muted-foreground">submitted {s.submitted_at?.slice(0, 16).replace("T", " ")} to {s.court_name || "court"}</span>{s.level_score && <span className="rounded-full bg-brand-purple/10 px-2 py-0.5 text-xs font-semibold text-brand-purple" data-testid={`submission-level-${s.version}`}>Level {s.level_score}/10</span>}<button type="button" onClick={() => setReceipt(s)} className="text-xs text-primary hover:underline" data-testid={`submission-receipt-btn-${s.version}`}>Receipt</button><code className="ml-auto text-[11px] text-muted-foreground">SHA-256 {s.sha256?.slice(0, 16)}…</code></li>)}
        </ul>
      )}
    </div>
  );
}
