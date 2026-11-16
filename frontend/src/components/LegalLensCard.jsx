import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Scale } from "lucide-react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { LegalLensReadiness } from "@/pages/ProfessionalReportHome";
import { SubmitToCourtBox } from "@/components/SubmitToCourtBox";

// The ONE professional report for a case — the Legal Lens Report (4 pages + Exhibit A), built in the Report Builder — with Submit to court.
export function LegalLensCard({ rid, canSubmit }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/cases/${rid}/professional-report/readiness`).then((r) => setD(r.data)).catch(() => {}); }, [rid]);
  return (
    <section className="bg-white border border-border rounded-lg p-6 md:col-span-2" data-testid="legal-lens-card">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Scale className="h-5 w-5 text-brand-purple" /> Legal Lens Report <span className="rounded-full bg-brand-purple/10 px-2 py-0.5 text-[11px] font-bold tracking-widest text-brand-purple">REPORT BUILDER</span></h2>
      <p className="text-sm text-muted-foreground mt-1">The released court document: a <strong>4-page Legal Lens Report</strong> (Safety First, what was reviewed, your findings, options, resources, open issues) with <strong>Exhibit A</strong>, the 2-page Summary of the Parents' Situation. You pick the options on the left; the live preview on the right is the exact PDF. On finalize it is hashed and released to the Court and both parties at the same time.</p>
      <div className="mt-3">{d ? <LegalLensReadiness readiness={d.readiness} /> : null}</div>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button asChild data-testid="legal-lens-prepare-btn"><Link to={`/cases/${rid}/professional-report`}>Open the Report Builder</Link></Button>
        <Button variant="outline" asChild data-testid="legal-lens-record-btn"><Link to={`/cases/${rid}/legal-record`}>Detailed record (Parts 1–5)</Link></Button>
        <Button variant="outline" asChild data-testid="legal-lens-pdf-btn"><a href={`${process.env.REACT_APP_BACKEND_URL}/api/cases/${rid}/legal-report/pdf`} download>Report PDF</a></Button>
        <Button variant="outline" asChild data-testid="legal-lens-sample-exhibit-a-btn"><a href={`${process.env.REACT_APP_BACKEND_URL}/api/joint/sample-exhibit-a/pdf?inline=1`} target="_blank" rel="noopener noreferrer">Sample Exhibit A (model)</a></Button>
      </div>
      <p className="text-xs text-muted-foreground mt-2" data-testid="legal-lens-exhibit-a-note">Exhibit A — Summary of the Parents' Situation (2 pages) is attached to every prepared report: where the parents agree, where they ultimately conflict, each parent and child in brief, and the color-coded comparison. The sample shows the model with a fictional family.</p>
      {canSubmit !== undefined && <SubmitToCourtBox rid={rid} canSubmit={canSubmit} lensStatus={d?.status} />}
    </section>
  );
}
