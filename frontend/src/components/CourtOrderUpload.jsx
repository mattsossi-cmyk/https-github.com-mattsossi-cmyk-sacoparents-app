import { useRef, useState } from "react";
import { toast } from "sonner";
import { FileText, Upload } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

const CHUNK = 900 * 1024;
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`);

// Judge: attach the signed court-order PDF (sent in ≤1 MB pieces so large files pass the proxy) and keep the instructions to the professional current.
export function CourtOrderUpload({ referral, onChange }) {
  const [pct, setPct] = useState(null);
  const [note, setNote] = useState(referral.note || "");
  const [saving, setSaving] = useState(false);
  const fileRef = useRef(null);
  const pdf = referral.court_order_pdf;

  const upload = async (file) => {
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) return toast.error("Please choose a PDF file");
    if (file.size > 15 * 1024 * 1024) return toast.error("The PDF must be 15 MB or smaller");
    const total = Math.max(1, Math.ceil(file.size / CHUNK));
    const uploadId = newId();
    setPct(0);
    try {
      for (let i = 0; i < total; i++) {
        const fd = new FormData();
        fd.append("upload_id", uploadId); fd.append("index", String(i)); fd.append("total", String(total)); fd.append("filename", file.name);
        fd.append("chunk", file.slice(i * CHUNK, (i + 1) * CHUNK), `part-${i}`);
        await api.post(`/court-dashboard/referrals/${referral.id}/order-pdf/chunk`, fd, { headers: { "Content-Type": "multipart/form-data" } });
        setPct(Math.round(((i + 1) / total) * 100));
      }
      toast.success("Signed court order attached — the professional can open it now"); onChange?.();
    } catch (e) { toast.error(formatApiError(e)); } finally { setPct(null); if (fileRef.current) fileRef.current.value = ""; }
  };

  const save = async () => {
    setSaving(true);
    try { await api.patch(`/court-dashboard/referrals/${referral.id}/instructions`, { note }); toast.success("Instructions saved"); onChange?.(); }
    catch (e) { toast.error(formatApiError(e)); } finally { setSaving(false); }
  };

  return (
    <div className="space-y-4" data-testid="court-order-upload">
      <div className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-secondary/30 p-3 text-sm" data-testid="court-order-pdf-row">
        <FileText className="h-5 w-5 text-brand-purple" />
        {pdf ? (
          <span className="min-w-0 flex-1" data-testid="court-order-pdf-current">Signed court order: <a className="font-semibold text-brand-purple underline break-all" href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referrals/${referral.id}/order-pdf`} target="_blank" rel="noreferrer" data-testid="court-order-pdf-link">{pdf.filename}</a> <span className="text-xs text-muted-foreground">· {pdf.size < 1024 ? "<1" : (pdf.size / 1024).toFixed(0)} KB · attached {pdf.uploaded_at?.slice(0, 10)}</span></span>
        ) : <span className="flex-1 text-muted-foreground" data-testid="court-order-pdf-none">No signed court order attached yet. The professional sees it in the order detail as soon as you attach it.</span>}
        <input ref={fileRef} type="file" accept="application/pdf,.pdf" className="hidden" onChange={(e) => upload(e.target.files?.[0])} data-testid="court-order-pdf-input" />
        <Button size="sm" variant="outline" onClick={() => fileRef.current?.click()} disabled={pct !== null} data-testid="court-order-pdf-btn"><Upload className="mr-1 h-4 w-4" /> {pct !== null ? `Uploading ${pct}%` : pdf ? "Replace PDF" : "Attach signed order (PDF)"}</Button>
      </div>
      {pct !== null && <div className="h-2 w-full overflow-hidden rounded-full bg-secondary" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} data-testid="court-order-pdf-progress"><div className="h-full rounded-full bg-brand-purple transition-[width]" style={{ width: `${pct}%` }} /></div>}
      <div>
        <label htmlFor="court-order-instructions" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Instructions to the professional</label>
        <Textarea id="court-order-instructions" value={note} onChange={(e) => setNote(e.target.value)} placeholder="Scope, deadlines, what the court needs in the report…" className="mt-1 min-h-[80px]" data-testid="court-order-instructions-input" />
        <div className="mt-2 flex items-center gap-2">
          <Button size="sm" onClick={save} disabled={saving || note === (referral.note || "")} data-testid="court-order-instructions-save">{saving ? "Saving…" : "Save instructions"}</Button>
          {referral.instructions_updated_at && <span className="text-xs text-muted-foreground" data-testid="court-order-instructions-updated">Updated {referral.instructions_updated_at.slice(0, 16).replace("T", " ")} UTC</span>}
        </div>
      </div>
    </div>
  );
}
