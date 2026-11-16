import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Download, FileText } from "lucide-react";
import "@/styles/legal-report.css";
import { REPORT_NAME, useLegalReport } from "@/components/legalreport/useLegalReport";
import { FitBar, Preview } from "@/components/legalreport/Preview";
import { Comparison, InfoSec, SafetySec, Section, Sources, SummarySec } from "@/components/legalreport/BuilderA";
import { ChildSec, FindingsSec, IssuesSec, OptionsSec, ResourcesSec } from "@/components/legalreport/BuilderB";
import { FinalizePanel } from "@/components/legalreport/Finalize";
import { PacketPreview } from "@/components/legalreport/PacketPreview";
import { CorrectionsSec } from "@/components/legalreport/Corrections";

const STATUS = { draft: "Draft", final: "Final", submitted_to_court: "Final · submitted to court" };

function Legacy({ view, send, pdfBase }) {
  return (
    <div className="lr" data-testid="lr-legacy-wrap">
      <header className="app"><div><h1>SA CoParents Align · {REPORT_NAME}</h1><div className="sub">Finalized in an earlier format on {view.finalized_at?.slice(0, 10)} · locked exactly as filed</div></div>
        <div className="inline"><a href={`${pdfBase}/legacy.pdf`} download className="hb ghost" data-testid="lr-legacy-pdf"><Download size={14} /> Download version {view.version}</a>
          <button type="button" className="hb" onClick={() => { if (window.confirm("Start a new version in the Report Builder? The finalized earlier version is archived, stays on record and remains downloadable.")) send({ action: "new_version" }, "New version started."); }} data-testid="lr-legacy-new-version">Start a new version in the Report Builder</button></div>
      </header>
      <div className="record"><div className="sheet"><p className="hint" data-testid="lr-legacy-note">New reports use the Report Builder: a 4-page Legal Lens Report with Exhibit A. The earlier version stays available above.</p></div></div>
    </div>
  );
}

export default function LegalReport() {
  const { id } = useParams();
  const { view, err, ui, send, busy } = useLegalReport(id);
  const pdfBase = `${process.env.REACT_APP_BACKEND_URL}/api/cases/${id}/legal-report`;
  if (err) return <div className="lr"><div className="record"><div className="sheet"><div className="flash" data-testid="lr-error">{err}</div><Link to="/dashboard" className="btn ghost" style={{ marginTop: 10 }}>Back to dashboard</Link></div></div></div>;
  if (!view) return <div className="lr" data-testid="lr-loading" />;
  if (view.legacy) return <Legacy view={view} send={send} pdfBase={pdfBase} />;
  const final = ["final", "submitted_to_court"].includes(view.status);
  const opened = view.opened || [], S = view.selections, c = view.counts;
  const confirmed = view.rows.filter((r) => S.sources[r.src]).filter((r) => r.confirmed).length, total = view.rows.filter((r) => S.sources[r.src]).length;
  const openFixes = (view.corrections || []).filter((c) => c.status === "open").length;
  const secs = [
    ["sources", "Sources", `${Object.values(S.sources).filter(Boolean).length} selected`, true, <Sources view={view} send={send} />],
    ["fixes", "Parent correction requests", openFixes ? `${openFixes} open` : `${(view.corrections || []).length} answered`, openFixes === 0, <CorrectionsSec view={view} send={send} />],
    ["safety", "Safety First", S.safety.screening === "incomplete" ? "screening incomplete" : "screening complete", S.safety.screening !== "incomplete" || !!view.screening_override, <SafetySec view={view} send={send} />],
    ["info", "Case and professional", view.info?.scope ? "scope entered" : "scope missing", !!view.info?.scope, <InfoSec view={view} send={send} />],
    ["comparison", "Comparison (confirm every category)", `${confirmed} of ${total} confirmed`, total > 0 && confirmed === total, <Comparison view={view} send={send} />],
    ["summary", "Agreements and conflicts (Exhibit A)", `${c.agree} agree · ${c.conflicts} conflict · box ${c.box}/${view.limits.box}`, !!S.safetyStatement && c.box <= view.limits.box, <SummarySec view={view} send={send} />],
    ["findings", "Professional findings", `${c.findings}/${view.limits.findings} words`, !!S.findings?.obs && !!S.findings?.con && c.findings <= view.limits.findings, <FindingsSec view={view} send={send} />],
    ["options", "Options and communication methods", `${view.menus.options.filter((o) => S.options[o.key]?.view === "proposed").length} proposed`, true, <OptionsSec view={view} send={send} />],
    ["resources", "Professionals and resources", `${Object.values(S.resources || {}).filter(Boolean).length + Object.values(S.platform || {}).filter(Boolean).length} listed`, true, <ResourcesSec view={view} send={send} />],
    ["child", "The child and the briefs", `${c.child}/${view.limits.child} · ${c.briefA}/${c.briefB}/${c.briefChild}`, !!S.child, <ChildSec view={view} send={send} />],
    ["issues", "Open issues, interviews and records", `${c.issues} issues · ${(view.records || []).length} records`, true, <IssuesSec view={view} send={send} />],
  ];
  return (
    <div className="lr" data-testid="legal-report-page">
      <header className="app">
        <div><h1>{REPORT_NAME} Builder</h1><div className="sub" data-testid="lr-status-line">{view.caseData.name} · {STATUS[view.status] || view.status}, version {view.version}{view.case?.case_code ? ` · ${view.case.case_code}` : ""} · the preview on the right is the released document</div></div>
        <FitBar fits={view.fits} />
        <div className="inline">
          <Link to={`/joint/${id}`} className="hb ghost" data-testid="lr-back-to-case"><ArrowLeft size={14} /> Case</Link>
          <Link to={`/cases/${id}/legal-record`} className="hb ghost" data-testid="lr-record-link"><FileText size={14} /> Detailed record</Link>
          {view.case?.court_referred !== false && <PacketPreview rid={id} final={final} />}
          <a href={`${pdfBase}/pdf`} download className="hb" data-testid="lr-pdf-btn"><Download size={14} /> {final ? "Filed PDF" : "Draft PDF"}</a>
        </div>
      </header>
      <div className="wrap">
        <aside className="controls" data-testid="lr-controls">
          {ui.flash && <div className="flash" role="alert" data-testid="lr-flash" style={{ marginBottom: 8 }}>{ui.flash}</div>}
          {ui.ok && <div className="ok" role="status" data-testid="lr-ok" style={{ marginBottom: 8 }}>{ui.ok}</div>}
          <FinalizePanel view={view} send={send} busy={busy} pdfUrl={`${pdfBase}/pdf`} />
          {final ? <p className="hint" data-testid="lr-locked-note">This version is locked. Start a new version to change anything; the new version re-opens every section and category for confirmation.</p>
            : secs.map(([k, t, st, done, body]) => <Section key={k} id={k} title={t} status={st} done={done} opened={opened} send={send}>{body}</Section>)}
        </aside>
        <main className="preview-wrap" style={{ flex: "999 1 560px", minWidth: 0 }}>
          <Preview pages={view.pages} metas={view.metas} fits={view.fits} css={view.css} />
        </main>
      </div>
    </div>
  );
}
