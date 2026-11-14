import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Copy, Link2, Mail } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";

// Both parents' private links for a court-opened case: copy, or email both with one click (professional only).
export function ParentLinks({ refId, onSent }) {
  const [data, setData] = useState(null);
  const [sending, setSending] = useState(false);
  const load = () => api.get(`/professional/court-referrals/${refId}/invites`).then((r) => setData(r.data)).catch(() => setData({ invitations: [] }));
  useEffect(() => { load(); }, [refId]);
  const copy = async (text, what) => { try { await navigator.clipboard.writeText(text); toast.success(`${what} copied`); } catch { toast.error("Could not copy"); } };
  const sendAll = async () => {
    setSending(true);
    try { const { data: d } = await api.post(`/professional/court-referrals/${refId}/send-invites`); toast.success(`Private links emailed to ${d.sent} parent${d.sent === 1 ? "" : "s"}`); await load(); onSent?.(); }
    catch (e) { toast.error(formatApiError(e)); }
    finally { setSending(false); }
  };
  if (!data) return <p className="mt-2 text-xs text-muted-foreground">Loading parent links…</p>;
  return (
    <div className="rounded-md border border-border bg-secondary/30 p-3 text-xs" data-testid={`court-referral-links-${refId}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-semibold text-[#1F2A44]">Parents' private links {data.invites_emailed ? <span className="ml-1 rounded-full bg-align-green/20 px-2 py-0.5 text-[10px] font-semibold text-green-900" data-testid={`court-referral-links-emailed-${refId}`}>emailed {data.invites_emailed_at?.slice(0, 10)} by the {data.invites_emailed_by || "court"}</span> : <span className="ml-1 rounded-full bg-align-yellow/40 px-2 py-0.5 text-[10px] font-semibold text-yellow-950" data-testid={`court-referral-links-pending-${refId}`}>not yet sent</span>}</p>
        <Button size="sm" variant={data.invites_emailed ? "outline" : "default"} onClick={sendAll} disabled={sending} className="h-7 gap-1 text-xs" data-testid={`court-referral-send-invites-${refId}`}><Mail className="h-3.5 w-3.5" /> {sending ? "Sending…" : data.invites_emailed ? "Email both parents again" : "Email both parents"}</Button>
      </div>
      <ul className="mt-2 space-y-1.5">
        {data.invitations.map((i) => (
          <li key={i.id} className="flex flex-wrap items-center justify-between gap-2" data-testid={`court-referral-link-${refId}-${i.role}`}>
            <span className="min-w-0 truncate">Parent {i.role.toUpperCase()} · {i.invitee_name} · {i.invitee_email} · code <span className="font-mono font-semibold">{i.code}</span>{i.status !== "pending" && <span className="ml-1 text-muted-foreground">({i.status})</span>}</span>
            <span className="flex gap-1">
              <button type="button" onClick={() => copy(i.link, "Link")} className="inline-flex items-center gap-1 rounded border border-border bg-white px-2 py-0.5 hover:bg-secondary" data-testid={`court-referral-copy-link-${refId}-${i.role}`}><Link2 className="h-3 w-3" /> Copy link</button>
              <button type="button" onClick={() => copy(i.code, "Code")} className="inline-flex items-center gap-1 rounded border border-border bg-white px-2 py-0.5 hover:bg-secondary" data-testid={`court-referral-copy-code-${refId}-${i.role}`}><Copy className="h-3 w-3" /> Code</button>
            </span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-muted-foreground">Links are personal: give each parent only their own. Once a parent joins, your messages to them live in this order — not in email.</p>
    </div>
  );
}
