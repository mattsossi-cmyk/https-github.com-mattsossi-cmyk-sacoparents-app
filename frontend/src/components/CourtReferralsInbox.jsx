import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Copy, Gavel, Link2, Mail } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { CourtThread } from "@/components/CourtThread";

// Both parents' private links for a court-opened case: copy, or email both with one click.
function ParentLinks({ refId, onSent }) {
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
    <div className="mt-2 rounded-md border border-border bg-secondary/30 p-3 text-xs" data-testid={`court-referral-links-${refId}`}>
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
      <p className="mt-2 text-muted-foreground">Links are personal: give each parent only their own. The court requested the Family Violence / Safety Assessment — start it from the case page with one click once both parents have joined.</p>
    </div>
  );
}

export function CourtReferralsInbox({ refs: external, onChange, alwaysShow = false }) {
  const [internal, setInternal] = useState(null);
  const [openThread, setOpenThread] = useState(null);
  const [openLinks, setOpenLinks] = useState(null);
  const refs = external !== undefined ? external : internal;
  const navigate = useNavigate();
  const load = () => {
    if (onChange) return onChange();
    api.get("/professional/court-referrals").then((r) => setInternal(r.data)).catch(() => setInternal([]));
  };
  useEffect(() => { if (external === undefined) load(); }, []);

  const accept = async (x) => {
    try { const { data } = await api.post(`/professional/court-referrals/${x.id}/accept`); toast.success(x.case_id ? "Referral accepted — the case is open; send each parent their private link" : "Referral accepted — invite both parents to open the case"); load(); if (x.case_id) setOpenLinks(x.id); else navigate(data.next); }
    catch (e) { toast.error(formatApiError(e)); }
  };
  const decline = async (x) => {
    const reason = window.prompt(`Decline the referral for Cause No. ${x.cause_number}? Give the court a brief reason:`);
    if (reason === null) return;
    try { await api.post(`/professional/court-referrals/${x.id}/decline`, { reason }); toast.success("Referral declined — the court has been notified"); load(); }
    catch (e) { toast.error(formatApiError(e)); }
  };

  const pending = (refs || []).filter((x) => x.status === "pending");
  if (!alwaysShow && (!refs || refs.length === 0)) return null;
  return (
    <section id="court-referrals" className="bg-white border border-border rounded-lg p-6 mb-6 scroll-mt-6" data-testid="court-referrals-inbox">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Gavel className="h-4 w-4" /> Court-Referred Cases {pending.length > 0 && <span className="rounded-full bg-align-yellow px-2 py-0.5 text-xs font-bold text-yellow-950" data-testid="court-referrals-pending-count">{pending.length} new</span>}</h2>
      <p className="text-sm text-muted-foreground mt-1">Court Refers Case (both parents' private links are prepared) → You Accept → Links go to the parents → Parents Complete Assessments → Joint Report → Your Review → Professional Statement → You Send Reports to Court.</p>
      {(!refs || refs.length === 0) && <p className="mt-4 text-sm text-muted-foreground" data-testid="court-referrals-empty">No court referrals yet. When a judge refers a matter to you, it appears here for you to accept.</p>}
      <ul className="mt-4 divide-y divide-border" data-testid="court-referrals-list">
        {(refs || []).map((x) => (
          <li key={x.id} className="py-3 flex flex-wrap items-start justify-between gap-3" data-testid={`court-referral-${x.id}`}>
            <div className="min-w-0 text-sm">
              <p className="font-semibold">Cause No. {x.cause_number} <span className="ml-1 font-normal text-muted-foreground">· {x.court_name || "court"} · {x.judge_name}</span></p>
              <p className="text-xs text-muted-foreground mt-0.5">{[x.child_initials && `Child ${x.child_initials}`, x.parent_a_name, x.parent_b_name, `referred ${x.created_at?.slice(0, 10)}`].filter(Boolean).join(" · ")}</p>
              {x.hearing_date && <p className={`mt-0.5 text-xs font-semibold ${x.overdue ? "text-red-700" : "text-brand-purple"}`} data-testid={`court-referral-hearing-${x.id}`}>{x.overdue ? "⚠ OVERDUE · " : ""}Hearing {x.hearing_date}{x.overdue ? " — within 7 days and nothing submitted" : x.status !== "submitted" ? " · reminder one week before if not yet submitted" : ""}</p>}
              {(x.requested_reports || []).length > 0 && (
                <div className="mt-1.5 flex flex-wrap items-center gap-1" data-testid={`court-referral-reports-${x.id}`}>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">Court requests:</span>
                  {x.requested_reports.map((r) => <span key={r.key} className="rounded-full bg-secondary px-2 py-0.5 text-xs font-semibold text-brand-purple">{r.label}</span>)}
                </div>
              )}
              {x.note && <p className="mt-1 text-xs italic text-muted-foreground">"{x.note}"</p>}
              {x.case_code && <p className="mt-1 text-[11px] font-mono text-muted-foreground" data-testid={`court-referral-caseid-${x.id}`}>Case ID {x.case_code}</p>}
              {x.status !== "pending" && x.status !== "declined" && (
                <button type="button" onClick={() => setOpenThread((t) => (t === x.id ? null : x.id))} className="mt-2 text-xs font-medium text-primary hover:underline" data-testid={`court-referral-thread-toggle-${x.id}`}>{openThread === x.id ? "Hide court communication" : "Court communication"}</button>
              )}
              {openThread === x.id && <div className="mt-2"><CourtThread baseUrl={`/professional/court-referrals/${x.id}`} side="professional" /></div>}
              {x.case_id && x.status === "accepted" && (
                <button type="button" onClick={() => setOpenLinks((t) => (t === x.id ? null : x.id))} className="mt-2 ml-3 text-xs font-medium text-primary hover:underline" data-testid={`court-referral-links-toggle-${x.id}`}>{openLinks === x.id ? "Hide parent links" : x.invites_emailed ? "Parent links (sent)" : "Parent links — not yet sent"}</button>
              )}
              {x.case_id && x.status === "pending" && <p className="mt-2 ml-3 text-xs text-muted-foreground" data-testid={`court-referral-links-after-accept-${x.id}`}>Both parents' private links are ready — accept the referral to view and send them.</p>}
              {openLinks === x.id && <ParentLinks refId={x.id} onSent={load} />}
            </div>
            <div className="flex items-center gap-2">
              {x.status === "pending" ? (<>
                <Button size="sm" onClick={() => accept(x)} data-testid={`court-referral-accept-${x.id}`}>Accept</Button>
                <Button size="sm" variant="outline" onClick={() => decline(x)} data-testid={`court-referral-decline-${x.id}`}>Decline</Button>
              </>) : x.status === "accepted" && !x.case_id ? (
                <Button size="sm" variant="outline" onClick={() => navigate(`/joint/new?referral=${x.id}`)} data-testid={`court-referral-continue-${x.id}`}>Invite parents</Button>
              ) : x.status === "accepted" && x.case_id ? (
                <Button size="sm" variant="outline" onClick={() => navigate(`/joint/${x.case_id}`)} data-testid={`court-referral-open-case-${x.id}`}>Open case</Button>
              ) : (
                <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${x.status === "declined" ? "bg-red-50 text-red-700" : x.status === "submitted" ? "bg-brand-purple/10 text-brand-purple" : "bg-align-green/15 text-green-900"}`} data-testid={`court-referral-status-${x.id}`}>{x.status === "submitted" ? "Submitted to court" : x.status}</span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
