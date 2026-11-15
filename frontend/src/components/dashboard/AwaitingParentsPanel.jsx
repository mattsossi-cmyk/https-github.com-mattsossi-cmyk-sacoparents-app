import { useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Mail, Plus, Send, X } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";

const STATE = { DRAFT: "Links not sent yet", INVITED: "Waiting for both parents", ONE_COMPLETE: "One parent complete — waiting for the other" };
const who = (p) => (p.completed ? "completed" : p.accepted ? "joined, not finished" : "not joined yet");
const recent = (iso) => iso && Date.now() - new Date(iso).getTime() < 10 * 60 * 1000;

// One-tap "Resend link" for a parent who has not joined yet and still has a pending private link (10-minute throttle mirrors the backend).
function ResendLink({ caseId, role, parent, lastSent, hasInvite, onSent }) {
  const [busy, setBusy] = useState(false);
  if (parent.accepted) return null;
  if (!hasInvite) return <span className="text-[11px] text-muted-foreground" data-testid={`awaiting-nolink-${caseId}-${role}`}>No link on file for {role.toUpperCase()} — open the case to send one</span>;
  const cool = recent(lastSent);
  const send = async () => {
    setBusy(true);
    try { const { data } = await api.post(`/joint/reports/${caseId}/parents/${role}/resend-link`); toast.success(`Private link re-sent to ${parent.name || `Parent ${role.toUpperCase()}`}${data.texted ? " — by email and text" : data.text_skipped && data.text_skipped !== "not a court-referred case" ? ` by email (no text: ${data.text_skipped})` : ""}`); onSent?.(role, data.at); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  return (
    <Button size="sm" variant="outline" onClick={send} disabled={busy || cool} className="h-7 gap-1 text-xs" title={cool ? "Sent in the last 10 minutes" : `Re-send ${parent.name || "this parent"}'s private link`} data-testid={`awaiting-resend-${caseId}-${role}`}>
      <Send className="h-3.5 w-3.5" /> {busy ? "Sending…" : cool ? `Sent to ${role.toUpperCase()}` : `Resend link · ${role.toUpperCase()}`}
    </Button>
  );
}

// The "box" behind the Invite Parents tile: every open case still waiting on a parent, with one-click access to each.
export function AwaitingParentsPanel({ cases, onClose }) {
  const [sent, setSent] = useState({});
  const lastFor = (j, role) => sent[`${j.id}-${role}`] || j.link_resent_at?.[role];
  return (
    <section id="awaiting-parents" className="rounded-2xl border-2 border-brand-teal/50 bg-white p-5 sm:p-6" data-testid="awaiting-parents-panel" aria-label="Cases awaiting parents">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-teal-700"><Mail className="h-4 w-4" /> Invite Parents · {cases.length} awaiting</p>
          <p className="mt-1 text-sm text-muted-foreground">These cases are waiting on at least one parent. Re-send a parent's private link in one tap, open the case, or open a new one.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button size="sm" asChild className="bg-brand-teal text-white hover:bg-brand-teal/90" data-testid="awaiting-parents-new-case"><Link to="/joint/new"><Plus className="mr-1 h-4 w-4" /> Open a new case</Link></Button>
          <button type="button" onClick={onClose} className="rounded-md p-1.5 text-muted-foreground hover:bg-secondary" aria-label="Close" data-testid="awaiting-parents-close"><X className="h-4 w-4" /></button>
        </div>
      </div>
      {cases.length === 0 ? <p className="mt-4 text-sm text-muted-foreground" data-testid="awaiting-parents-empty">No case is waiting on a parent right now.</p> : (
        <ul className="mt-4 divide-y divide-border" data-testid="awaiting-parents-list">
          {cases.map((j) => (
            <li key={j.id} className="flex flex-wrap items-center justify-between gap-3 py-3" data-testid={`awaiting-parents-row-${j.id}`}>
              <div className="min-w-0">
                <p className="text-sm font-semibold">{j.case_code && <span className="mr-2 font-mono text-xs font-normal text-muted-foreground">{j.case_code}</span>}{j.child_name || "Case"} · {j.subject_label}{j.court && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase text-amber-800">court-ordered</span>}</p>
                <p className="mt-0.5 text-xs text-muted-foreground" data-testid={`awaiting-parents-state-${j.id}`}>{STATE[j.case_status] || j.case_status} · {j.participants?.a?.name || "Parent A"}: {who(j.participants?.a || {})} · {j.participants?.b?.name || "Parent B"}: {who(j.participants?.b || {})}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {["a", "b"].map((r) => <ResendLink key={r} caseId={j.id} role={r} parent={j.participants?.[r] || {}} hasInvite={(j.pending_invitations || []).some((i) => i.role === r)} lastSent={lastFor(j, r)} onSent={(role, at) => setSent((s) => ({ ...s, [`${j.id}-${role}`]: at }))} />)}
                {j.court && <Button size="sm" variant="outline" asChild data-testid={`awaiting-parents-orders-${j.id}`}><Link to="/orders">Order & links</Link></Button>}
                <Button size="sm" asChild data-testid={`awaiting-parents-open-${j.id}`}><Link to={`/joint/${j.id}`}>Open case</Link></Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
