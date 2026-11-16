import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Download, Printer } from "lucide-react";
import "@/styles/legal-report.css";
import { REPORT_NAME, useLegalReport } from "@/components/legalreport/useLegalReport";
import { Messages, ReportSheet, ToolsSheet } from "@/components/legalreport/ReportSheet";
import LegalLensReport from "@/pages/LegalLensReport";

const STATUS = { draft: "Draft for professional review", final: "Final", submitted_to_court: "Final · submitted to court" };

export default function LegalReport() {
  const { id } = useParams();
  const { view, err, ui, setUi, send } = useLegalReport(id);
  if (err) return <div className="lr"><div className="doc"><section className="sheet"><div className="flash" data-testid="lr-error">{err}</div><Link to="/dashboard" className="btn btn-ghost">Back to dashboard</Link></section></div></div>;
  if (!view) return <div className="lr" data-testid="lr-loading" />;
  if (view.legacy) {
    return (
      <div data-testid="lr-legacy-wrap">
        <div className="lr" style={{ minHeight: 0, paddingBottom: 0 }}>
          <div className="toolbar"><div className="toolbar-inner"><div className="toolbar-title">SA CoParents Align • {REPORT_NAME}</div>
            <div className="toolbar-actions"><button type="button" className="btn btn-primary" onClick={() => { if (window.confirm("Start version 2 in the Legal Lens Report format? The finalized version 1 is archived, stays on record and remains downloadable from the versions list.")) send({ action: "new_version" }, "New version started."); }} data-testid="lr-legacy-new-version">Start a new version in the Legal Lens Report format</button></div>
            <div className="status-line" data-testid="lr-legacy-note">This report was finalized in the earlier format on {view.finalized_at?.slice(0, 10)}. It stays locked exactly as filed. New reports use the Legal Lens Report (Parts 1 · 2 · 3).</div>
          </div></div>
          <div className="doc" style={{ paddingBottom: 12 }}><Messages ui={ui} /></div>
        </div>
        <LegalLensReport />
      </div>
    );
  }
  const pdf = `${process.env.REACT_APP_BACKEND_URL}/api/cases/${id}/legal-report/pdf`;
  return (
    <div className="lr" data-testid="legal-report-page">
      <div className="toolbar no-print">
        <div className="toolbar-inner">
          <div className="toolbar-title">SA CoParents Align • {REPORT_NAME}</div>
          <div className="toolbar-actions">
            <Link to={`/joint/${id}`} className="btn btn-ghost btn-small" data-testid="lr-back-to-case"><ArrowLeft size={14} /> Back to case</Link>
            <button type="button" className="btn btn-ghost btn-small" onClick={() => window.print()} data-testid="lr-print-btn"><Printer size={14} /> Print</button>
            <a href={pdf} download className="btn btn-primary btn-small" data-testid="lr-pdf-btn"><Download size={14} /> Download PDF</a>
          </div>
          <div className="status-line" data-testid="lr-status-line">Viewing as Professional · {STATUS[view.status] || view.status} · Version {view.version}{view.case?.case_code ? ` · ${view.case.case_code}` : ""}</div>
        </div>
      </div>
      <div className="doc" id="doc">
        <ToolsSheet view={view} ui={ui} send={send} legacyPdf={`${process.env.REACT_APP_BACKEND_URL}/api/cases/${id}/legal-report/legacy.pdf`} />
        <ReportSheet view={view} editable={view.status === "draft"} send={send} isPro onFlash={(m) => setUi({ flash: m, ok: "" })} />
      </div>
    </div>
  );
}
