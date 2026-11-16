import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Download, Eye } from "lucide-react";
import api from "@/lib/api";
import "@/styles/legal-report.css";
import { REPORT_NAME } from "@/components/legalreport/useLegalReport";
import { FitBar, Preview } from "@/components/legalreport/Preview";
import { SampleEmailForm } from "@/components/SampleEmailForm";

export default function SampleLegalLensReport() {
  const [d, setD] = useState(null);
  useEffect(() => { api.get("/joint/sample-legal-report").then((r) => setD(r.data)).catch(() => {}); }, []);
  const pdf = `${process.env.REACT_APP_BACKEND_URL}/api/joint/sample-legal-report/pdf`;
  if (!d) return <div className="lr" data-testid="sample-lens-loading" />;
  return (
    <div className="lr" data-testid="sample-lens-page">
      <header className="app">
        <div><h1>{REPORT_NAME} · Sample</h1><div className="sub" data-testid="sample-lens-note">Fictional case and people · the released document a court receives: the 4-page report with Exhibit A (2 pages)</div></div>
        <FitBar fits={d.fits} />
        <div className="inline">
          <Link to="/samples" className="hb ghost" data-testid="sample-lens-back"><ArrowLeft size={14} /> Sample Reports</Link>
          <a href={`${pdf}?inline=1`} target="_blank" rel="noopener noreferrer" className="hb ghost" data-testid="sample-lens-viewpdf-btn"><Eye size={14} /> View PDF</a>
          <a href={pdf} download className="hb" data-testid="sample-lens-pdf-btn"><Download size={14} /> Download PDF</a>
        </div>
      </header>
      <div className="preview-wrap">
        <div style={{ maxWidth: "8.5in", margin: "16px auto 0", padding: "0 8px", display: "flex", justifyContent: "flex-end" }} className="no-print"><SampleEmailForm endpoint="/joint/sample-legal-lens/email" label="Sample Legal Lens Report" idPrefix="sample-legal-lens" /></div>
        <Preview pages={d.pages} metas={d.metas} fits={d.fits} css={d.css} />
        <div className="record no-print" style={{ paddingTop: 0 }}>
          <div className="sheet" style={{ textAlign: "center" }} data-testid="sample-lens-cta">
            <p style={{ fontWeight: 600, fontSize: 18, margin: 0 }}>Ready to prepare a real {REPORT_NAME}?</p>
            <p className="hint">Create a professional account and open a case. The Report Builder drafts the comparison from the parents' assessments; you confirm every category, write the findings and choose the options.</p>
            <Link to="/auth?mode=register" className="btn" data-testid="sample-lens-register-btn">Create a Free Professional Account</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
