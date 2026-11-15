import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Copy, Eye, EyeOff, Link2, Mail, MessageSquareText, Pencil } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const MODES = [["neutral", "Neutral text (no link)"], ["link", "Text with private link"], ["none", "Do not text"]];

// Mobile number + text rule for one parent (professional can add/correct what the judge entered).
function ParentContact({ refId, role, phone, mode, onSaved }) {
  const [editing, setEditing] = useState(false);
  const [p, setP] = useState(phone || "");
  const [m, setM] = useState(mode || "neutral");
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try { await api.patch(`/professional/court-referrals/${refId}/parent-contact`, { role, phone: p, text_mode: m }); toast.success("Parent contact saved"); setEditing(false); onSaved?.(); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  if (!editing) {
    return (
      <span className="inline-flex items-center gap-1 text-muted-foreground" data-testid={`court-referral-phone-${refId}-${role}`}>
        {phone ? <>{phone} · {MODES.find(([v]) => v === mode)?.[1] || "Neutral text (no link)"}</> : "no mobile number"}
        <button type="button" onClick={() => setEditing(true)} className="inline-flex items-center gap-0.5 rounded border border-border bg-white px-1.5 py-0.5 hover:bg-secondary" data-testid={`court-referral-phone-edit-${refId}-${role}`}><Pencil className="h-3 w-3" /> {phone ? "Edit" : "Add mobile"}</button>
      </span>
    );
  }
  return (
    <span className="flex flex-wrap items-center gap-1" data-testid={`court-referral-phone-form-${refId}-${role}`}>
      <Input type="tel" value={p} onChange={(e) => setP(e.target.value)} placeholder="Mobile number" className="h-7 w-40 text-xs" data-testid={`court-referral-phone-input-${refId}-${role}`} />
      <select value={m} onChange={(e) => setM(e.target.value)} className="h-7 rounded-md border border-border bg-white px-1 text-xs" data-testid={`court-referral-text-mode-${refId}-${role}`}>{MODES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      <Button size="sm" onClick={save} disabled={busy} className="h-7 text-xs" data-testid={`court-referral-phone-save-${refId}-${role}`}>{busy ? "Saving…" : "Save"}</Button>
      <Button size="sm" variant="ghost" onClick={() => setEditing(false)} className="h-7 text-xs">Cancel</Button>
    </span>
  );
}

// Both parents' private links for a court-opened case: copy, email both, or text both (professional only).
export function ParentLinks({ refId, onSent }) {
  const [data, setData] = useState(null);
  const [sending, setSending] = useState(false);
  const [texting, setTexting] = useState(false);
  const load = () => api.get(`/professional/court-referrals/${refId}/invites`).then((r) => setData(r.data)).catch(() => setData({ invitations: [] }));
  useEffect(() => { load(); }, [refId]);
  const copy = async (text, what) => { try { await navigator.clipboard.writeText(text); toast.success(`${what} copied`); } catch { toast.error("Could not copy"); } };
  const describeTexts = (t) => {
    if (!t) return;
    if (t.sent) toast.success(`Text sent to ${t.sent} parent${t.sent === 1 ? "" : "s"}`);
    const why = (t.skipped || []).map((s) => `Parent ${s.role.toUpperCase()}: ${s.reason}`).join(" · ");
    if (why) toast.message(t.sent ? "Some texts skipped" : "No texts sent", { description: why });
  };
  const sendAll = async () => {
    setSending(true);
    try { const { data: d } = await api.post(`/professional/court-referrals/${refId}/send-invites`); toast.success(`Private links emailed to ${d.sent} parent${d.sent === 1 ? "" : "s"}`); describeTexts(d.texts); await load(); onSent?.(); }
    catch (e) { toast.error(formatApiError(e)); }
    finally { setSending(false); }
  };
  const textAll = async () => {
    setTexting(true);
    try { const { data: d } = await api.post(`/professional/court-referrals/${refId}/text-parents`); describeTexts(d); await load(); }
    catch (e) { toast.error(formatApiError(e)); }
    finally { setTexting(false); }
  };
  if (!data) return <p className="mt-2 text-xs text-muted-foreground">Loading parent links…</p>;
  const anyPhone = ["a", "b"].some((r) => data[`parent_${r}_phone`]);
  return (
    <div className="rounded-md border border-border bg-secondary/30 p-3 text-xs" data-testid={`court-referral-links-${refId}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold text-[#1F2A44]">Parents' private links {data.invites_emailed ? <span className="ml-1 rounded-full bg-align-green/20 px-2 py-0.5 text-[10px] font-semibold text-green-900" data-testid={`court-referral-links-emailed-${refId}`}>emailed {data.invites_emailed_at?.slice(0, 10)} by the {data.invites_emailed_by || "court"}</span> : <span className="ml-1 rounded-full bg-align-yellow/40 px-2 py-0.5 text-[10px] font-semibold text-yellow-950" data-testid={`court-referral-links-pending-${refId}`}>not yet sent</span>}
          {data.texts_sent_at && <span className="ml-1 rounded-full bg-align-green/20 px-2 py-0.5 text-[10px] font-semibold text-green-900" data-testid={`court-referral-texted-${refId}`}>texted {data.texts_sent_at.slice(0, 10)}</span>}</p>
        <span className="flex flex-wrap gap-1">
          <Button size="sm" variant={data.invites_emailed ? "outline" : "default"} onClick={sendAll} disabled={sending} className="h-7 gap-1 text-xs" data-testid={`court-referral-send-invites-${refId}`}><Mail className="h-3.5 w-3.5" /> {sending ? "Sending…" : data.invites_emailed ? "Email both parents again" : "Email both parents"}</Button>
          {data.invites_emailed && <Button size="sm" variant="outline" onClick={textAll} disabled={texting || !anyPhone} title={anyPhone ? "" : "Add a mobile number first"} className="h-7 gap-1 text-xs" data-testid={`court-referral-text-parents-${refId}`}><MessageSquareText className="h-3.5 w-3.5" /> {texting ? "Texting…" : data.texts_sent_at ? "Text parents again" : "Text parents"}</Button>}
        </span>
      </div>
      <ul className="mt-2 space-y-1.5">
        {data.invitations.map((i) => (
          <li key={i.id} className="flex flex-wrap items-center justify-between gap-2" data-testid={`court-referral-link-${refId}-${i.role}`}>
            <span className="min-w-0 truncate">Parent {i.role.toUpperCase()} · {i.invitee_name} · {i.invitee_email} · code <span className="font-mono font-semibold">{i.code}</span>{i.status !== "pending" && <span className="ml-1 text-muted-foreground">({i.status})</span>}
              {i.status === "pending" && (i.last_opened_at
                ? <span className="ml-1 inline-flex items-center gap-0.5 rounded-full bg-green-50 px-1.5 py-0.5 text-[10px] font-semibold text-green-800" title={`Opened ${i.opens} time${i.opens === 1 ? "" : "s"}`} data-testid={`court-referral-link-opened-${refId}-${i.role}`}><Eye className="h-3 w-3" /> opened {new Date(i.last_opened_at).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" })}</span>
                : <span className="ml-1 inline-flex items-center gap-0.5 rounded-full bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900" data-testid={`court-referral-link-opened-${refId}-${i.role}`}><EyeOff className="h-3 w-3" /> not opened yet</span>)}
              <span className="ml-2"><ParentContact refId={refId} role={i.role} phone={data[`parent_${i.role}_phone`]} mode={data[`parent_${i.role}_text_mode`]} onSaved={load} /></span></span>
            <span className="flex gap-1">
              <button type="button" onClick={() => copy(i.link, "Link")} className="inline-flex items-center gap-1 rounded border border-border bg-white px-2 py-0.5 hover:bg-secondary" data-testid={`court-referral-copy-link-${refId}-${i.role}`}><Link2 className="h-3 w-3" /> Copy link</button>
              <button type="button" onClick={() => copy(i.code, "Code")} className="inline-flex items-center gap-1 rounded border border-border bg-white px-2 py-0.5 hover:bg-secondary" data-testid={`court-referral-copy-code-${refId}-${i.role}`}><Copy className="h-3 w-3" /> Code</button>
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-muted-foreground">Links are personal: give each parent only their own. Texts follow the rule the judge chose per parent (neutral = no link). Once a parent joins, your messages to them live in this order — not in email.</p>
    </div>
  );
}
