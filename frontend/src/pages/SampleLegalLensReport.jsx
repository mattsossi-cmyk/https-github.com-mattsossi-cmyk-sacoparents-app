import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Download, Eye } from "lucide-react";
import api from "@/lib/api";
import "@/styles/legal-report.css";
import { REPORT_NAME } from "@/components/legalreport/useLegalReport";
import { ReportSheet } from "@/components/legalreport/ReportSheet";
import { SampleEmailForm } from "@/components/SampleEmailForm";

export default function SampleLegalLensReport() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/joint/sample-legal-report").then((r) => setD(r.data)).catch(() => {}); }, []);
  const pdf = `${process.env.REACT_APP_BACKEND_URL}/api/joint/sample-legal-report/pdf`;
  if (!d) return <div className="lr" data-testid="sample-lens-loading" />;
  return (
    <div className="lr" data-testid="sample-lens-page">
      <div className="toolbar no-print">
        <div className="toolbar-inner">
          <div className="toolbar-title">SA CoParents Align • {REPORT_NAME} · Sample</div>
          <div className="toolbar-actions">
            <Link to="/samples" className="btn btn-ghost btn-small" data-testid="sample-lens-back"><ArrowLeft size={14} /> Sample Reports</Link>
            <a href={`${pdf}?inline=1`} target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-small" data-testid="sample-lens-viewpdf-btn"><Eye size={14} /> View PDF</a>
            <a href={pdf} download className="btn btn-primary btn-small" data-testid="sample-lens-pdf-btn"><Download size={14} /> Download PDF</a>
          </div>
          <div className="status-line" data-testid="sample-lens-note">Sample · fictional data · Final, version 1. This is the report a court receives: Part 1 what each parent says, Part 2 how the answers compare, Part 3 the professional's findings.</div>
        </div>
      </div>
      <div className="doc">
        <div style={{ width: "100%", maxWidth: "8.5in", display: "flex", justifyContent: "flex-end" }} className="no-print"><SampleEmailForm endpoint="/joint/sample-legal-lens/email" label="Sample Legal Lens Report" idPrefix="sample-lens-page" /></div>
        <ReportSheet view={d} editable={false} isPro={false} />
        <section className="sheet no-print" style={{ textAlign: "center" }} data-testid="sample-lens-cta">
          <p style={{ fontWeight: 600, fontSize: 18 }}>Ready to prepare a real {REPORT_NAME}?</p>
          <p className="small muted">Create a professional account, open a case, and Parts 1 and 2 are drafted from the parents' assessments for your review. Part 3 is yours alone.</p>
          <div style={{ marginTop: 12 }}><Link to="/auth?mode=register" className="btn btn-navy" data-testid="sample-lens-register-btn">Create a Free Professional Account</Link></div>
        </section>
      </div>
    </div>
  );
}
