import { useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { Eye, EyeOff, Mail, MessageSquare, PauseCircle, Plus, RefreshCw, Send, X } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";

const STATE = { DRAFT: "Links not sent yet", INVITED: "Waiting for both parents", ONE_COMPLETE: "One parent complete — waiting for the other" };
const who = (p) => (p.completed ? "completed" : p.accepted ? "joined, not finished" : "not joined yet");
const recent = (iso) => iso && Date.now() - new Date(iso).getTime() < 10 * 60 * 1000;
const when = (iso) => new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });

// "Last link: email + text · Nov 14, 6:32 PM" plus whether the parent has opened it — channel/time only, from the communications log and the link itself.
function LinkStatus({ caseId, role, delivery, invite }) {
  const { email_at: e, text_at: t } = delivery || {};
  const opened = invite?.last_opened_at;
  const openedChip = invite && (opened
    ? <span className="ml-1 inline-flex items-center gap-0.5 font-semibold text-green-800" title={`Opened ${invite.opens} time${invite.opens === 1 ? "" : "s"} · first ${when(invite.first_opened_at)}`} data-testid={`awaiting-linkopened-${caseId}-${role}`}><Eye className="h-3 w-3" /> opened {when(opened)}</span>
    : <span className="ml-1 inline-flex items-center gap-0.5 font-semibold text-amber-800" data-testid={`awaiting-linkopened-${caseId}-${role}`}><EyeOff className="h-3 w-3" /> not opened yet</span>);
  if (!e && !t) return <span className="inline-flex flex-wrap items-center gap-1 text-[11px] text-muted-foreground" data-testid={`awaiting-linkstatus-${caseId}-${role}`}>{role.toUpperCase()}: no link sent yet{opened && openedChip}</span>;
  const both = e && t && Math.abs(new Date(e) - new Date(t)) < 10 * 60 * 1000;
  const channel = both ? "email + text" : e && (!t || e > t) ? "email" : "text";
  const at = e && (!t || e > t) ? e : t;
  return (
    <span className="inline-flex flex-wrap items-center gap-1 rounded-full bg-secondary px-2 py-0.5 text-[11px] text-[#1F2A44]" title={`${e ? `Email ${when(e)}` : "No email"} · ${t ? `Text ${when(t)}` : "No text"}`} data-testid={`awaiting-linkstatus-${caseId}-${role}`}>
      {channel.includes("email") && <Mail className="h-3 w-3" />}{channel.includes("text") && <MessageSquare className="h-3 w-3" />}
      {role.toUpperCase()}: last link by {channel} · {when(at)}
      {openedChip}
    </span>
  );
}

// One-tap "Resend link" for a parent who has not joined yet and still has a pending private link (10-minute throttle mirrors the backend).
function ResendLink({ caseId, role, parent, lastSent, hasInvite, onSent }) {
  const [busy, setBusy] = useState(false);
  if (parent.accepted) return null;
  if (!hasInvite) return <span className="text-[11px] text-muted-foreground" data-testid={`awaiting-nolink-${caseId}-${role}`}>No link on file for {role.toUpperCase()} — open the case to send one</span>;
  const cool = recent(lastSent);
  const send = async () => {
    setBusy(true);
    try { const { data } = await api.post(`/joint/reports/${caseId}/parents/${role}/resend-link`); toast.success(`Private link re-sent to ${parent.name || `Parent ${role.toUpperCase()}`}${data.texted ? " — by email and text" : data.text_skipped && data.text_skipped !== "not a court-referred case" ? ` by email (no text: ${data.text_skipped})` : ""}`); onSent?.(role, data.at, data.texted); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  return (
    <Button size="sm" variant="outline" onClick={send} disabled={busy || cool} className="h-7 gap-1 text-xs" title={cool ? "Sent in the last 10 minutes" : `Re-send ${parent.name || "this parent"}'s private link`} data-testid={`awaiting-resend-${caseId}-${role}`}>
      <Send className="h-3.5 w-3.5" /> {busy ? "Sending…" : cool ? `Sent to ${role.toUpperCase()}` : `Resend link · ${role.toUpperCase()}`}
    </Button>
  );
}

// Per-parent switch for the automatic 3-day unopened-link re-send.
function AutoResendToggle({ caseId, role, paused, onChange }) {
  const [busy, setBusy] = useState(false);
  const flip = async () => {
    setBusy(true);
    try { const { data } = await api.patch(`/joint/reports/${caseId}/parents/${role}/auto-resend`, { enabled: paused }); onChange(role, !data.auto_resend); toast.success(data.auto_resend ? `Automatic re-sends resumed for Parent ${role.toUpperCase()}` : `Automatic re-sends paused for Parent ${role.toUpperCase()} — the link will not go out again unless you send it`); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  return (
    <button type="button" onClick={flip} disabled={busy} title={paused ? "Automatic 3-day re-sends are off for this parent" : "Automatic 3-day re-sends are on: an unopened link is re-sent up to twice"}
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${paused ? "border-amber-300 bg-amber-50 text-amber-900" : "border-border bg-white text-muted-foreground hover:bg-secondary"}`} data-testid={`awaiting-autoresend-${caseId}-${role}`} aria-pressed={!paused}>
      {paused ? <PauseCircle className="h-3 w-3" /> : <RefreshCw className="h-3 w-3" />} Auto re-send {role.toUpperCase()}: {paused ? "off" : "on"}
    </button>
  );
}

// The "box" behind the Invite Parents tile: every open case still waiting on a parent, with one-click access to each.
export function AwaitingParentsPanel({ cases, onClose }) {
  const [sent, setSent] = useState({});
  const [delivered, setDelivered] = useState({});
  const [paused, setPaused] = useState({});
  const lastFor = (j, role) => sent[`${j.id}-${role}`] || j.link_resent_at?.[role];
  const deliveryFor = (j, role) => delivered[`${j.id}-${role}`] || j.link_delivery?.[role];
  const pausedFor = (j, role) => paused[`${j.id}-${role}`] ?? Boolean(j.auto_resend_paused?.[role]);
  const onSent = (j) => (role, at, texted) => { setSent((s) => ({ ...s, [`${j.id}-${role}`]: at })); setDelivered((d) => ({ ...d, [`${j.id}-${role}`]: { email_at: at, text_at: texted ? at : deliveryFor(j, role)?.text_at || null } })); };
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
                <p className="mt-1 flex flex-wrap gap-1.5">{["a", "b"].filter((r) => !j.participants?.[r]?.accepted).map((r) => <LinkStatus key={r} caseId={j.id} role={r} delivery={deliveryFor(j, r)} invite={(j.pending_invitations || []).find((i) => i.role === r)} />)}</p>
                <p className="mt-1 flex flex-wrap gap-1.5">{["a", "b"].filter((r) => !j.participants?.[r]?.accepted && (j.pending_invitations || []).some((i) => i.role === r)).map((r) => <AutoResendToggle key={r} caseId={j.id} role={r} paused={pausedFor(j, r)} onChange={(role, p) => setPaused((s) => ({ ...s, [`${j.id}-${role}`]: p }))} />)}</p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                {["a", "b"].map((r) => <ResendLink key={r} caseId={j.id} role={r} parent={j.participants?.[r] || {}} hasInvite={(j.pending_invitations || []).some((i) => i.role === r)} lastSent={lastFor(j, r)} onSent={onSent(j)} />)}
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
