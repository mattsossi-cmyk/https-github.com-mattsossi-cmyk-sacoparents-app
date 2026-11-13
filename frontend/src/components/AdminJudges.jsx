import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Gavel } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function AdminJudges() {
  const [judges, setJudges] = useState([]);
  const [invites, setInvites] = useState([]);
  const [domains, setDomains] = useState([]);
  const [dom, setDom] = useState({ domain: "", note: "" });
  const [inv, setInv] = useState({ name: "", email: "", court_name: "" });
  const [sending, setSending] = useState(false);
  const load = () => {
    api.get("/admin/judges").then((r) => setJudges(r.data)).catch(() => {});
    api.get("/admin/judges/invites").then((r) => setInvites(r.data)).catch(() => {});
    api.get("/admin/court-domains").then((r) => setDomains(r.data)).catch(() => {});
  };
  useEffect(() => { load(); }, []);

  const addDomain = async () => {
    try { await api.post("/admin/court-domains", dom); toast.success(`${dom.domain.trim().toLowerCase()} approved — court staff on that domain can sign in with an emailed code`); setDom({ domain: "", note: "" }); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };
  const removeDomain = async (d) => {
    if (!window.confirm(`Remove ${d.domain}? Existing court accounts keep working; new addresses on this domain will need an invitation.`)) return;
    try { await api.delete(`/admin/court-domains/${encodeURIComponent(d.domain)}`); toast.success("Domain removed"); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };

  const invite = async () => {
    setSending(true);
    try { await api.post("/admin/judges/invite", inv); toast.success(`Invitation sent to ${inv.email}`); setInv({ name: "", email: "", court_name: "" }); load(); }
    catch (e) { toast.error(formatApiError(e)); }
    finally { setSending(false); }
  };

  const approve = async (j) => {
    try { await api.post(`/admin/judges/${j.id}/approve`); toast.success(`${j.name} approved — court account active`); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };
  const decline = async (j) => {
    const reason = window.prompt(`Decline the court account for ${j.name}? Enter a brief reason:`);
    if (reason === null) return;
    if (!reason.trim()) { toast.error("A brief reason is required"); return; }
    try { await api.post(`/admin/judges/${j.id}/decline`, { reason }); toast.success("Court account declined"); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };
  const welcome = async (j) => {
    try { await api.post(`/admin/judges/${j.id}/welcome`); toast.success(`Welcome email sent to ${j.name} — portal link, walkthrough video and sign-in options`); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };

  const pending = judges.filter((j) => !j.approved);
  const approved = judges.filter((j) => j.approved);
  return (
    <section className="bg-white border border-border rounded-lg p-6 mb-6" data-testid="admin-judges-section">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Gavel className="h-4 w-4" /> Court Accounts <span className="text-sm text-muted-foreground font-normal">({pending.length} pending · {approved.length} approved)</span></h2>
      <p className="text-sm text-muted-foreground mt-1">Judges and court staff who registered. Approve only after confirming the court email and role. Approved accounts see every Court Packet addressed to their email.</p>
      <div className="mt-4 rounded-md border border-align-green/50 bg-align-green/10 p-4" data-testid="admin-court-domains-box">
        <p className="text-sm font-medium">Approved court email domains</p>
        <p className="text-xs text-muted-foreground">Anyone with an address on these domains can sign in to the Judicial Portal with a 6-digit emailed code — no password, no manual approval. Use the court's own domain (e.g. bexar.org), never a public mail provider.</p>
        <div className="mt-2 grid sm:grid-cols-[1fr_1.5fr_auto] gap-2">
          <Input placeholder="bexar.org" value={dom.domain} onChange={(e) => setDom({ ...dom, domain: e.target.value })} className="h-9" data-testid="court-domain-input" />
          <Input placeholder="Court / note (e.g. Bexar County District Courts)" value={dom.note} onChange={(e) => setDom({ ...dom, note: e.target.value })} className="h-9" data-testid="court-domain-note-input" />
          <Button size="sm" onClick={addDomain} disabled={!dom.domain.trim()} data-testid="court-domain-add-btn">Approve domain</Button>
        </div>
        {domains.length === 0 ? <p className="mt-2 text-xs text-muted-foreground" data-testid="court-domains-empty">No approved domains yet — judges need an invitation or manual approval.</p> : (
          <ul className="mt-3 space-y-1 text-xs" data-testid="court-domains-list">
            {domains.map((d) => (
              <li key={d.domain} className="flex items-center justify-between gap-2" data-testid={`court-domain-${d.domain}`}>
                <span><span className="font-mono font-semibold">@{d.domain}</span>{d.note ? ` · ${d.note}` : ""} <span className="text-muted-foreground">· added {d.added_at?.slice(0, 10)}{d.added_by_name ? ` by ${d.added_by_name}` : ""}</span></span>
                <button type="button" onClick={() => removeDomain(d)} className="text-red-700 hover:underline" data-testid={`court-domain-remove-${d.domain}`}>Remove</button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="mt-4 rounded-md border border-brand-purple/30 bg-brand-purple/5 p-4" data-testid="admin-judge-invite-box">
        <p className="text-sm font-medium">Invite a judge or court coordinator</p>
        <p className="text-xs text-muted-foreground">They receive an email link; registering with that address activates the account immediately.</p>
        <div className="mt-2 grid sm:grid-cols-3 gap-2">
          <Input placeholder="Name" value={inv.name} onChange={(e) => setInv({ ...inv, name: e.target.value })} className="h-9" data-testid="judge-invite-name" />
          <Input placeholder="Court email" type="email" value={inv.email} onChange={(e) => setInv({ ...inv, email: e.target.value })} className="h-9" data-testid="judge-invite-email" />
          <Input placeholder="Court (e.g. 285th District Court)" value={inv.court_name} onChange={(e) => setInv({ ...inv, court_name: e.target.value })} className="h-9" data-testid="judge-invite-court" />
        </div>
        <Button size="sm" className="mt-2" onClick={invite} disabled={sending || !inv.name || !inv.email} data-testid="judge-invite-send-btn">{sending ? "Sending…" : "Send court invitation"}</Button>
        {invites.length > 0 && (
          <ul className="mt-3 space-y-1 text-xs" data-testid="admin-judge-invites-list">
            {invites.map((x) => <li key={x.id} className="flex justify-between gap-2" data-testid={`judge-invite-${x.id}`}><span>{x.name} · {x.email}{x.court_name ? ` · ${x.court_name}` : ""}</span><span className={`font-semibold ${x.status === "registered" ? "text-green-800" : "text-muted-foreground"}`}>{x.status === "registered" ? "Registered & active" : `Invited ${x.created_at?.slice(0, 10)}`}</span></li>)}
          </ul>
        )}
      </div>
      {judges.length === 0 && <p className="mt-3 text-sm text-muted-foreground" data-testid="admin-judges-empty">No court accounts yet.</p>}
      <ul className="mt-3 space-y-2" data-testid="admin-judges-list">
        {[...pending, ...approved].map((j) => (
          <li key={j.id} className="flex items-start justify-between gap-3 border border-border rounded-md px-4 py-3" data-testid={`admin-judge-${j.id}`}>
            <div className="min-w-0">
              <p className="text-sm font-medium">{j.name} {j.approved ? <span className="ml-1 rounded-full bg-align-green/15 px-2 py-0.5 text-[11px] font-semibold text-green-900">Approved</span> : <span className="ml-1 rounded-full bg-align-yellow/30 px-2 py-0.5 text-[11px] font-semibold text-yellow-900">Pending</span>}</p>
              <p className="text-xs text-muted-foreground">{j.email}</p>
              <p className="text-xs text-muted-foreground mt-1">{[j.profile?.pro_role, j.profile?.organization, [j.profile?.city, j.profile?.state].filter(Boolean).join(", ")].filter(Boolean).join(" · ") || "No court details provided"}</p>
              {j.approved && <p className="text-[11px] text-muted-foreground mt-1" data-testid={`judge-welcome-status-${j.id}`}>{j.welcome_email_sent_at ? `Welcome email sent ${j.welcome_email_sent_at.slice(0, 10)}` : "Welcome email not sent yet"}</p>}
            </div>
            <div className="flex flex-col sm:flex-row gap-2 shrink-0">
              {!j.approved && <Button size="sm" onClick={() => approve(j)} data-testid={`approve-judge-btn-${j.id}`}>Approve</Button>}
              {j.approved && <Button size="sm" variant="outline" onClick={() => welcome(j)} data-testid={`welcome-judge-btn-${j.id}`}>{j.welcome_email_sent_at ? "Resend welcome" : "Send welcome"}</Button>}
              <Button size="sm" variant={j.approved ? "destructive" : "outline"} onClick={() => decline(j)} data-testid={`decline-judge-btn-${j.id}`}>{j.approved ? "Revoke" : "Decline"}</Button>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
