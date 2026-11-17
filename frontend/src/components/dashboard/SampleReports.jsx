import { FileText } from "lucide-react";
import { CasesTable } from "@/components/CasesTable";

const API = process.env.REACT_APP_BACKEND_URL;
const DOCS = [
  ["sample-legal-lens-pdf", "Sample Legal Lens Report (PDF)", `${API}/api/joint/sample-legal-lens/pdf?inline=1`, "Six pages, fictional E.T. family — the full report with Exhibit A attached"],
  ["sample-exhibit-a-pdf", "Sample Exhibit A (PDF)", `${API}/api/joint/sample-exhibit-a/pdf?inline=1`, "Two pages — Summary of the Parents' Situation, the model attached to every prepared report"],
];

export const SampleReports = ({ cases, onLoadSample, loading, canLoad }) => {
  const samples = (cases || []).filter((j) => j.is_demo && j.is_creator && !j.archived);
  return (
    <section data-testid="sample-reports-section">
      <div className="flex flex-wrap items-baseline justify-between gap-2 mb-3">
        <h2 className="text-2xl font-semibold">Sample Reports</h2>
        <p className="text-xs text-muted-foreground">Fictional two-parent example — kept separate from your client cases.</p>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 mb-4" data-testid="sample-documents">
        {DOCS.map(([id, title, href, note]) => (
          <a key={id} href={href} target="_blank" rel="noopener noreferrer" className="group flex items-start gap-3 rounded-lg border border-border bg-white p-4 transition-colors hover:border-brand-purple" data-testid={id}>
            <span className="mt-0.5 inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-brand-purple/10 text-brand-purple"><FileText className="h-5 w-5" /></span>
            <span className="min-w-0"><span className="block text-sm font-semibold group-hover:text-brand-purple">{title}</span><span className="block text-xs text-muted-foreground">{note}</span></span>
          </a>
        ))}
      </div>
      {samples.length > 0 ? (
        <CasesTable cases={samples} />
      ) : canLoad ? (
        <button type="button" onClick={onLoadSample} disabled={loading} className="inline-flex items-center gap-2 rounded-full border border-dashed border-brand-purple/40 px-4 py-2 text-sm font-medium text-brand-purple hover:bg-brand-purple/5 disabled:opacity-60" data-testid="load-sample-case-btn">
          {loading ? "Loading sample…" : "Load a sample case to explore a complete Joint Alignment Report"}
        </button>
      ) : null}
    </section>
  );
};
