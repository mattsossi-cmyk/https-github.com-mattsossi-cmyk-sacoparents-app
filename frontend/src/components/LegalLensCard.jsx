import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Scale } from "lucide-react";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";
import { LegalLensReadiness } from "@/pages/ProfessionalReportHome";
import { SubmitToCourtBox } from "@/components/SubmitToCourtBox";

const STATUS = { draft: "Draft", under_review: "Under Review", final: "Final", submitted_to_court: "Submitted to Court" };

// The ONE professional report for a case — the Legal Lens Report (Part 1 parental statements · Part 2 comparison · Part 3 professional findings) — with Submit to court.
export function LegalLensCard({ rid, canSubmit }) {
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/cases/${rid}/professional-report/readiness`).then((r) => setD(r.data)).catch(() => {}); }, [rid]);
  return (
    <section className="bg-white border border-border rounded-lg p-6 md:col-span-2" data-testid="legal-lens-card">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Scale className="h-5 w-5 text-brand-purple" /> Legal Lens Report <span className="rounded-full bg-brand-purple/10 px-2 py-0.5 text-[11px] font-bold tracking-widest text-brand-purple" data-testid="legal-lens-badge">PARTS 1 · 2 · 3</span>{d?.status && <span className="ml-auto rounded-full bg-brand-purple/10 px-2 py-0.5 text-[11px] font-semibold text-brand-purple" data-testid="legal-lens-status">{STATUS[d.status]}</span>}</h2>
      <p className="text-sm text-muted-foreground mt-1">One court report that keeps three things apart: <strong>Part 1</strong> what each parent says (from their own answers), <strong>Part 2</strong> where the answers align, partly align or differ (app-drafted, you approve each row), <strong>Part 3</strong> your findings within the scope of the appointment. Sign to finalize; the PDF goes into the court packet. Visible to you and the court only — never to the parents.</p>
      <div className="mt-3">{d ? <LegalLensReadiness readiness={d.readiness} /> : null}</div>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button asChild data-testid="legal-lens-prepare-btn"><Link to={`/cases/${rid}/professional-report`}>Open the Legal Lens Report</Link></Button>
        <Button variant="outline" asChild data-testid="legal-lens-pdf-btn"><a href={`${process.env.REACT_APP_BACKEND_URL}/api/cases/${rid}/legal-report/pdf`} download>Report PDF</a></Button>
      </div>
      {canSubmit !== undefined && <SubmitToCourtBox rid={rid} canSubmit={canSubmit} lensStatus={d?.status} />}
    </section>
  );
}
