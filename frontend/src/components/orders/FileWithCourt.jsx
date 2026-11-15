import { useRef, useState } from "react";
import { toast } from "sonner";
import { FileCheck2, Upload } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

const CHUNK = 900 * 1024;
const newId = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`);

// Professional, on a Received order: upload the final report PDF (chunked) then "File with court" → judge notified, order moves to Orders Processed.
export function FileWithCourt({ order: o, onFiled }) {
  const [pct, setPct] = useState(null);
  const [draft, setDraft] = useState(o.report_draft || null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [noParents, setNoParents] = useState(false);
  const fileRef = useRef(null);
  const nobody = Boolean(o.case) && !o.case.participants?.a?.joined && !o.case.participants?.b?.joined;

  const upload = async (file) => {
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) return toast.error("Please choose a PDF file");
    if (file.size > 15 * 1024 * 1024) return toast.error("The PDF must be 15 MB or smaller");
    const total = Math.max(1, Math.ceil(file.size / CHUNK));
    const uploadId = newId();
    setPct(0);
    try {
      let last = null;
      for (let i = 0; i < total; i++) {
        const fd = new FormData();
        fd.append("upload_id", uploadId); fd.append("index", String(i)); fd.append("total", String(total)); fd.append("filename", file.name);
        fd.append("chunk", file.slice(i * CHUNK, (i + 1) * CHUNK), `part-${i}`);
        last = (await api.post(`/professional/orders/${o.id}/report/chunk`, fd, { headers: { "Content-Type": "multipart/form-data" } })).data;
        setPct(Math.round(((i + 1) / total) * 100));
      }
      setDraft(last?.report_draft || null); toast.success("Report uploaded — review it, then file it with the court");
    } catch (e) { toast.error(formatApiError(e)); } finally { setPct(null); if (fileRef.current) fileRef.current.value = ""; }
  };

  const file = async () => {
    setBusy(true);
    try { const { data } = await api.post(`/professional/orders/${o.id}/file-with-court`, { note, no_parent_participation: noParents }); toast.success(data.filed_report?.receipt ? "Filed with the court — the judge has been notified; your stamped filing receipt is ready and a copy was emailed to you" : "Filed with the court — the judge has been notified in their portal"); setConfirm(false); onFiled?.(); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };

  return (
    <section id={`file-${o.id}`} className="scroll-mt-6 rounded-lg border border-brand-purple/30 bg-brand-purple/5 p-4" data-testid={`file-with-court-${o.id}`}>
      <h3 className="flex items-center gap-2 text-sm font-semibold"><FileCheck2 className="h-4 w-4 text-brand-purple" /> File the report with the court</h3>
      <p className="mt-0.5 text-xs text-muted-foreground">Upload the final report as a PDF, then file it. The referring judge receives it in their portal with a notification; the order moves to Orders Processed, the filing goes on the case history, and you get a stamped filing receipt (PDF) for your records.</p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <input ref={fileRef} type="file" accept="application/pdf,.pdf" className="hidden" onChange={(e) => upload(e.target.files?.[0])} data-testid={`file-report-input-${o.id}`} />
        <Button size="sm" variant="outline" onClick={() => fileRef.current?.click()} disabled={pct !== null || busy} data-testid={`file-report-upload-btn-${o.id}`}><Upload className="mr-1 h-4 w-4" /> {pct !== null ? `Uploading ${pct}%` : draft ? "Replace PDF" : "Upload final report (PDF)"}</Button>
        {draft && <a href={`${process.env.REACT_APP_BACKEND_URL}/api/professional/orders/${o.id}/filed-report`} target="_blank" rel="noreferrer" className="text-xs font-semibold text-brand-purple underline" data-testid={`file-report-draft-${o.id}`}>{draft.filename} · {draft.size < 1024 ? "<1" : (draft.size / 1024).toFixed(0)} KB</a>}
      </div>
      {pct !== null && <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-white" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} data-testid={`file-report-progress-${o.id}`}><div className="h-full rounded-full bg-brand-purple transition-[width]" style={{ width: `${pct}%` }} /></div>}
      {draft && !confirm && <Button size="sm" className="mt-3 bg-brand-purple text-white hover:bg-brand-purple/90" onClick={() => setConfirm(true)} data-testid={`file-with-court-btn-${o.id}`}>File with court</Button>}
      {draft && confirm && (
        <div className="mt-3 rounded-md border border-border bg-white p-3" data-testid={`file-with-court-confirm-${o.id}`}>
          <p className="text-sm font-semibold">File "{draft.filename}" with {o.judge_name || "the court"}?</p>
          <p className="text-xs text-muted-foreground">This closes the order for new work. Both parents must have signed the Important Notices.</p>
          <Textarea value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional note to the court (not the report itself)…" className="mt-2 min-h-[60px]" data-testid={`file-with-court-note-${o.id}`} />
          <div className="mt-2 flex gap-2">
            <Button size="sm" className="bg-brand-purple text-white hover:bg-brand-purple/90" onClick={file} disabled={busy} data-testid={`file-with-court-confirm-btn-${o.id}`}>{busy ? "Filing…" : "Yes, file with court"}</Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirm(false)} disabled={busy} data-testid={`file-with-court-cancel-${o.id}`}>Cancel</Button>
          </div>
          {nobody && (
            <label className="mt-3 flex items-start gap-2 rounded-md border border-amber-300 bg-amber-50 p-2 text-xs text-amber-900" data-testid={`file-with-court-nobody-${o.id}`}>
              <input type="checkbox" className="mt-0.5 h-4 w-4 accent-amber-700" checked={noParents} onChange={(e) => setNoParents(e.target.checked)} data-testid={`file-with-court-nobody-checkbox-${o.id}`} />
              <span>Neither parent has joined this case. I confirm this is a report of non-participation and the court should receive it now.</span>
            </label>
          )}
        </div>
      )}
    </section>
  );
}
