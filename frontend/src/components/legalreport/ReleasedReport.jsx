import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, FileText, Scale } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { ExhibitAGuide } from "./ExhibitAGuide";

// Shown to both parties (and the professional) on the case page once the Legal Lens Report is released.
export function ReleasedReport({ rid }) {
  const { user } = useAuth();
  const [d, setD] = useState(null);
  useEffect(() => { api.get(`/joint/reports/${rid}/legal-report/released`).then((r) => setD(r.data)).catch(() => {}); }, [rid]);
  if (!d?.available) return null;
  const pdf = `${process.env.REACT_APP_BACKEND_URL}/api/joint/reports/${rid}/legal-report/released.pdf`;
  return (
    <section className="bg-white border border-border rounded-lg p-6 mb-8" data-testid="released-report-card">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Scale className="h-5 w-5 text-brand-purple" /> Legal Lens Report — released</h2>
      <p className="text-sm text-muted-foreground mt-1">Final, version {d.version} · {d.finalized_at?.slice(0, 10)}. Released to the Court and both parties at the same time. The 4-page report with Exhibit A (2 pages) is one PDF; the detailed record (Parts 1–5) is available here.</p>
      <p className="text-xs text-muted-foreground mt-1">SHA-256 {d.sha256?.slice(0, 16)}…</p>
      <div className="mt-3 flex flex-wrap gap-2">
        <a href={pdf} download className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground" data-testid="released-report-pdf"><Download className="h-4 w-4" /> Download the report (PDF)</a>
        <Link to={`/cases/${rid}/legal-record`} className="inline-flex items-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold" data-testid="released-report-record"><FileText className="h-4 w-4" /> Open the detailed record</Link>
        <ExhibitAGuide autoOpen={user?.role === "parent"} seenKey={`exhibitA_tour:${user?.id || user?.email || "anon"}`} />
      </div>
    </section>
  );
}
