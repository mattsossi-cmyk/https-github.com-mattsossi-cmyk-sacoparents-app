import { useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, MessageSquareWarning, Send } from "lucide-react";
import api, { formatApiError } from "@/lib/api";

const STATUS = { open: ["Waiting for the professional", "bg-amber-50 text-amber-800 border-amber-200"], applied: ["Applied", "bg-emerald-50 text-emerald-800 border-emerald-200"], declined: ["Declined", "bg-slate-100 text-slate-700 border-slate-200"] };

function Chip({ status }) {
  const [label, cls] = STATUS[status] || STATUS.open;
  return <span className={`inline-block rounded-full border px-2 py-0.5 text-[11px] font-semibold ${cls}`} data-testid={`sr-chip-${status}`}>{label}</span>;
}

function Item({ it, correction, canRequest, onSent, rid }) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try { const r = await api.post(`/joint/reports/${rid}/my-statement/correction`, { key: it.key, note }); onSent(r.data.corrections); setOpen(false); setNote(""); toast.success("Correction request sent to the professional."); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  return (
    <li className="rounded-lg border border-border bg-white p-3" data-testid={`sr-item-${it.key}`}>
      <p className="text-xs font-semibold text-muted-foreground">{it.question}</p>
      <p className="mt-1 text-sm" data-testid={`sr-answer-${it.key}`}>{it.answer || <em className="text-muted-foreground">{it.missing === "not_included" ? "Not included" : "No answer recorded"}</em>}</p>
      {correction && (
        <div className="mt-2 rounded-md bg-secondary/60 p-2 text-xs" data-testid={`sr-correction-${it.key}`}>
          <div className="flex items-center justify-between gap-2"><span className="font-semibold">Your request</span><Chip status={correction.status} /></div>
          <p className="mt-1">{correction.note}</p>
          {correction.resolution_note && <p className="mt-1 text-muted-foreground"><span className="font-semibold">Professional:</span> {correction.resolution_note}</p>}
        </div>
      )}
      {canRequest && !(correction && correction.status === "open") && !open && <button type="button" onClick={() => setOpen(true)} className="mt-2 text-xs font-semibold text-brand-purple underline" data-testid={`sr-request-${it.key}`}>Request a correction</button>}
      {open && (
        <div className="mt-2 space-y-2">
          <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1500} placeholder="What should read differently, and why? The professional sees this with your name." className="w-full rounded-md border border-border p-2 text-sm" data-testid={`sr-note-${it.key}`} />
          <div className="flex gap-2">
            <button type="button" onClick={send} disabled={busy || note.trim().split(/\s+/).length < 3} className="inline-flex items-center gap-1 rounded-md bg-primary px-3 py-1.5 text-xs font-semibold text-primary-foreground disabled:opacity-40" data-testid={`sr-send-${it.key}`}><Send className="h-3.5 w-3.5" /> Send request</button>
            <button type="button" onClick={() => setOpen(false)} className="rounded-md border border-border px-3 py-1.5 text-xs font-semibold" data-testid={`sr-cancel-${it.key}`}>Cancel</button>
          </div>
        </div>
      )}
    </li>
  );
}

// A parent reads their own Part 1 statement before the professional signs and can ask for a correction. Never shows the other parent's answers.
export function StatementReview({ rid }) {
  const [d, setD] = useState(null);
  const [show, setShow] = useState(false);
  useEffect(() => { api.get(`/joint/reports/${rid}/my-statement`).then((r) => setD(r.data)).catch(() => setD({ available: false })); }, [rid]);
  if (!d?.available) return null;
  const byKey = Object.fromEntries((d.corrections || []).map((c) => [c.key, c]));
  const openN = (d.corrections || []).filter((c) => c.status === "open").length;
  return (
    <section className="no-print rounded-lg border border-border bg-white p-5 mb-8" data-testid="statement-review">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-xs uppercase tracking-widest text-accent font-semibold">Legal Lens Report · Part 1</p>
          <h2 className="text-base md:text-lg font-semibold mt-1">Your statement, as it will appear ({d.label})</h2>
          <p className="text-sm text-muted-foreground mt-1" data-testid="statement-review-note">
            {d.can_request ? "Read each item before the professional signs. If something should read differently, request a correction; the professional must answer every request before the report can be finalized." : "The report has been signed. Corrections now need a new version — contact the professional."}
            {openN > 0 && <span className="ml-1 font-semibold text-amber-800" data-testid="statement-review-open">{openN} request{openN > 1 ? "s" : ""} waiting.</span>}
          </p>
        </div>
        <button type="button" onClick={() => setShow(!show)} className="inline-flex items-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="statement-review-toggle">
          {openN ? <MessageSquareWarning className="h-4 w-4 text-amber-700" /> : <CheckCircle2 className="h-4 w-4" />} {show ? "Hide my statement" : "Review my statement"}
        </button>
      </div>
      {show && <ul className="mt-4 space-y-2" data-testid="statement-review-items">{d.items.map((it) => <Item key={it.key} it={it} correction={byKey[it.key]} canRequest={d.can_request} rid={rid} onSent={(c) => setD({ ...d, corrections: c })} />)}</ul>}
    </section>
  );
}
