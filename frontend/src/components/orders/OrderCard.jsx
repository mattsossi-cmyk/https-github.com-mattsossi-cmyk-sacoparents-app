import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { AlertTriangle, CheckCircle2, ChevronDown, Circle, FileText, Gavel, MessageSquare } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { CourtThread } from "@/components/CourtThread";
import { ParentLinks } from "@/components/ParentLinks";
import { CaseThreads } from "@/components/ParentThread";
import { ParentProgress } from "@/components/orders/ParentProgress";
import { OrderTimeline } from "@/components/orders/OrderTimeline";
import { FileWithCourt } from "@/components/orders/FileWithCourt";
import { ProtectiveOrderBanner } from "@/components/ProtectiveOrderBanner";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/context/AuthContext";

export const STAGE_META = {
  new: { label: "New order", cls: "bg-align-yellow text-yellow-950" },
  in_progress: { label: "In progress", cls: "bg-align-blue/15 text-align-blue" },
  finished: { label: "Finished", cls: "bg-align-green/20 text-green-900" },
  declined: { label: "Declined", cls: "bg-red-50 text-red-700" },
};

const PIPELINE = ["Court order received", "Accepted", "Parent links sent", "Parents complete", "Report in review", "Submitted to court"];

function pipelineIndex(o) {
  if (o.stage === "new" || o.stage === "declined") return 0;
  if (o.stage === "finished") return o.filed_report?.no_parent_participation || (o.case && !o.case.participants?.a?.completed && !o.case.participants?.b?.completed) ? 2 : 5;
  return { links_not_sent: 1, awaiting_parents: 2, parents_complete: 3, report_in_review: 4 }[o.step] ?? 1;
}

function FinishOrder({ order: o, onDone }) {
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const finish = async () => {
    setBusy(true);
    try { await api.post(`/professional/orders/${o.id}/finish`, { note }); toast.success("Order marked finished — the court has your closing note"); onDone(); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  if (!open) return <Button variant="ghost" onClick={() => setOpen(true)} data-testid={`order-finish-btn-${o.id}`}>Mark finished…</Button>;
  return (
    <div className="w-full rounded-md border border-border bg-secondary/30 p-3" data-testid={`order-finish-form-${o.id}`}>
      <p className="text-sm font-semibold">Finish this order without a court submission</p>
      <p className="text-xs text-muted-foreground">Your closing note goes to the judge and is kept on the order. The case is archived; nothing else is sent.</p>
      <Textarea value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Parents reached a mediated agreement outside this process; no further assessment is required." className="mt-2 min-h-[64px]" data-testid={`order-finish-note-${o.id}`} />
      <div className="mt-2 flex gap-2">
        <Button size="sm" onClick={finish} disabled={busy || note.trim().length < 5} data-testid={`order-finish-confirm-${o.id}`}>{busy ? "Finishing…" : "Confirm · mark finished"}</Button>
        <Button size="sm" variant="ghost" onClick={() => setOpen(false)} data-testid={`order-finish-cancel-${o.id}`}>Cancel</Button>
      </div>
    </div>
  );
}

export function OrderCard({ order: o, onChange, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen);
  const [ask, setAsk] = useState(false);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const { user } = useAuth();
  const meta = STAGE_META[o.stage];
  const unread = (o.unread?.a || 0) + (o.unread?.b || 0);
  const idx = pipelineIndex(o);
  const pipeline = o.closed ? [...PIPELINE.slice(0, 5), "Finished — closed without court submission"] : PIPELINE;

  const acceptAndSend = async () => {
    setBusy(true);
    try {
      await api.post(`/professional/court-referrals/${o.id}/accept`);
      const { data } = await api.post(`/professional/court-referrals/${o.id}/send-invites`);
      toast.success(`Order accepted — private links emailed to ${data.sent} parent${data.sent === 1 ? "" : "s"}`); setOpen(true); onChange("in_progress");
    } catch (e) { toast.error(formatApiError(e)); onChange(); } finally { setBusy(false); }
  };
  const acceptOnly = async () => {
    setBusy(true);
    try { await api.post(`/professional/court-referrals/${o.id}/accept`); toast.success("Order accepted — send the parents their links when you are ready"); setOpen(true); onChange("in_progress"); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  const decline = async () => {
    const reason = window.prompt(`Decline the court order for Cause No. ${o.cause_number}? Give the court a brief reason:`);
    if (reason === null) return;
    try { await api.post(`/professional/court-referrals/${o.id}/decline`, { reason }); toast.success("Order declined — the court has been notified"); onChange("declined"); }
    catch (e) { toast.error(formatApiError(e)); }
  };

  return (
    <li className="rounded-lg border border-border bg-white" data-testid={`court-referral-${o.id}`}>
      <button type="button" onClick={() => setOpen((v) => !v)} className="flex w-full flex-wrap items-start justify-between gap-3 px-5 py-4 text-left" aria-expanded={open} data-testid={`order-toggle-${o.id}`}>
        <div className="min-w-0">
          <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
            <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider ${meta.cls}`} data-testid={`court-referral-status-${o.id}`}>{meta.label}</span>
            Cause No. {o.cause_number}
            {o.case_code && <span className="font-mono text-xs font-normal text-muted-foreground" data-testid={`court-referral-caseid-${o.id}`}>Case ID {o.case_code}</span>}
            {unread > 0 && <span className="inline-flex items-center gap-1 rounded-full bg-brand-purple px-2 py-0.5 text-[11px] font-bold text-white" data-testid={`order-unread-${o.id}`}><MessageSquare className="h-3 w-3" /> {unread} new</span>}
            {o.protective_order && <span className="inline-flex items-center gap-1 rounded-full bg-red-600 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-white" data-testid={`order-protective-badge-${o.id}`}>Protective order</span>}
          </p>
          {o.court_ordered?.reports?.length > 0 && <p className="mt-1 flex flex-wrap gap-1" data-testid={`order-types-${o.id}`}>{o.court_ordered.reports.map((r) => <span key={r.key} className="rounded-full border border-brand-purple/30 bg-brand-purple/5 px-2 py-0.5 text-[11px] font-semibold text-brand-purple" data-testid={`order-type-${o.id}-${r.key}`}>{r.label}</span>)}</p>}
          <p className="mt-1 text-xs text-muted-foreground">{[o.court_name || "court", o.judge_name, o.child_initials && `Child ${o.child_initials}`, `${o.parent_a_name} & ${o.parent_b_name}`, `ordered ${o.created_at?.slice(0, 10)}`].filter(Boolean).join(" · ")}</p>
          {o.step_label && o.stage === "in_progress" && <p className="mt-1 text-xs font-medium text-brand-purple" data-testid={`order-next-${o.id}`}>Next: {o.step_label}</p>}
          {o.hearing_date && <p className="mt-1 text-xs font-semibold text-[#1F2A44]" data-testid={`court-referral-hearing-${o.id}`}>Hearing {o.hearing_date}</p>}
          {o.hearing_alert && <p className="mt-1.5 inline-flex items-center gap-1.5 rounded-md border border-red-300 bg-red-50 px-2.5 py-1 text-xs font-bold text-red-800" role="alert" data-testid={`order-hearing-alert-${o.id}`}><AlertTriangle className="h-3.5 w-3.5" /> {o.hearing_alert.text}</p>}
        </div>
        <ChevronDown className={`mt-1 h-5 w-5 shrink-0 text-muted-foreground transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div className="border-t border-border px-5 py-5 space-y-5" data-testid={`order-detail-${o.id}`}>
          {o.protective_order && <ProtectiveOrderBanner testId={`order-protective-banner-${o.id}`} />}
          <div className="grid gap-4 md:grid-cols-[1.2fr_1fr]">
            <div className="rounded-md border border-brand-purple/20 bg-brand-purple/5 p-4 md:self-start" data-testid={`order-court-ordered-${o.id}`}>
              <p className="text-[11px] font-bold uppercase tracking-widest text-brand-purple flex items-center gap-1"><Gavel className="h-3.5 w-3.5" /> Court ordered</p>
              <ul className="mt-2 space-y-1 text-sm" data-testid={`court-referral-reports-${o.id}`}>
                {o.court_ordered.reports.map((r) => <li key={r.key} className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-brand-purple" /> {r.label}{r.key === "family_violence" && <span className="text-[10px] font-semibold uppercase text-muted-foreground">runs first</span>}</li>)}
              </ul>
              {o.court_ordered.note && <p className="mt-2 text-xs text-[#1F2A44]" data-testid={`order-instructions-${o.id}`}><span className="font-semibold">Judge's instructions:</span> <span className="whitespace-pre-wrap">{o.court_ordered.note}</span></p>}
              {o.referral_order && !o.referral_order.voided_at && (
                <span className="mt-2 mr-2 inline-flex flex-wrap items-center gap-1.5">
                  <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referral-orders/${o.referral_order.order_id}/document.pdf`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1.5 rounded-full border border-brand-purple/40 bg-white px-3 py-1 text-xs font-semibold text-brand-purple hover:bg-brand-purple/5" data-testid={`order-referral-order-${o.id}`}><FileText className="h-3.5 w-3.5" /> Digital Order of Referral (PDF) · signed {o.referral_order.signed_at?.slice(0, 10)}{o.completion_deadline ? ` · complete by ${o.completion_deadline}` : ""}</a>
                  <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referral-orders/${o.referral_order.order_id}/document`} target="_blank" rel="noreferrer" className="text-[11px] font-semibold text-brand-purple underline" data-testid={`order-referral-order-html-${o.id}`}>view online</a>
                </span>
              )}
              {o.legal_report_ordered && (
                <p className="mt-2 rounded-md border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900" data-testid={`order-legal-report-ordered-${o.id}`}>
                  Court ordered: Professional Legal Report (Legal Lens Review){o.legal_report_due ? ` · due ${o.legal_report_due}` : ""} — with your verification under Section 6C.
                </p>
              )}
              {o.court_order_pdf ? (
                <a href={`${process.env.REACT_APP_BACKEND_URL}/api/professional/court-referrals/${o.id}/order-pdf`} target="_blank" rel="noreferrer" className="mt-2 inline-flex items-center gap-1.5 rounded-full border border-brand-purple/40 bg-white px-3 py-1 text-xs font-semibold text-brand-purple hover:bg-brand-purple/5" data-testid={`order-court-pdf-${o.id}`}><FileText className="h-3.5 w-3.5" /> Signed court order (PDF) · {o.court_order_pdf.filename}</a>
              ) : !o.referral_order && <p className="mt-2 text-xs text-muted-foreground" data-testid={`order-court-pdf-none-${o.id}`}>No signed court order attached by the court yet.</p>}
              {o.decline_reason && <p className="mt-2 text-xs text-red-700">Declined: {o.decline_reason}</p>}
            </div>
            <div className="rounded-md border border-border p-4" data-testid={`order-status-${o.id}`}>
              <p className="text-[11px] font-bold uppercase tracking-widest text-muted-foreground">Status</p>
              <ol className="mt-2 space-y-1.5 text-sm">
                {pipeline.map((s, i) => {
                  const done = (i <= idx || (i === 5 && Boolean(o.filed_report))) && o.stage !== "declined";
                  return (
                  <li key={s} className={`flex items-center gap-2 ${done ? "text-[#1F2A44]" : "text-muted-foreground"}`} data-testid={`order-step-${o.id}-${i}`}>
                    {done ? <CheckCircle2 className="h-4 w-4 text-align-green" /> : <Circle className="h-4 w-4" />}
                    <span className={i === idx && o.stage === "in_progress" ? "font-semibold" : ""}>{s}{i === 5 && o.filed_report?.no_parent_participation && <span className="ml-1 text-[10px] font-semibold uppercase text-amber-700">non-participation report</span>}</span>
                  </li>
                  );
                })}
              </ol>
              {o.closed && <p className="mt-2 text-xs text-[#1F2A44]" data-testid={`order-closing-note-${o.id}`}><span className="font-semibold">Closed {o.closed_at?.slice(0, 10)}:</span> {o.closing_note}</p>}
              {o.case && !o.closed && <p className="mt-2 text-xs text-muted-foreground">Parent A {o.case.participants.a.completed ? "complete" : o.case.participants.a.joined ? "in progress" : "not joined"} · Parent B {o.case.participants.b.completed ? "complete" : o.case.participants.b.joined ? "in progress" : "not joined"}</p>}
            </div>
          </div>

          {o.case && o.stage !== "new" && (
            <div className="grid gap-3 sm:grid-cols-2" data-testid={`order-progress-${o.id}`}>
              {["a", "b"].map((r) => <ParentProgress key={r} orderId={o.id} role={r} participant={o.case.participants[r]} seen={o.parent_seen?.[r]} />)}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-2" data-testid={`order-actions-${o.id}`}>
            {o.stage === "new" && (<>
              <Button onClick={acceptAndSend} disabled={busy} className="bg-brand-purple hover:bg-brand-purple/90 text-white" data-testid={`order-accept-send-${o.id}`}>{busy ? "Working…" : "Accept order & send parent links"}</Button>
              <Button variant="outline" onClick={acceptOnly} disabled={busy} data-testid={`court-referral-accept-${o.id}`}>Accept only</Button>
              <Button variant="outline" onClick={() => setAsk((v) => !v)} disabled={busy} className="border-brand-purple/40 text-brand-purple" data-testid={`order-ask-court-${o.id}`}><MessageSquare className="mr-1 h-4 w-4" /> {ask ? "Hide court thread" : "Ask the court a question"}</Button>
              <Button variant="ghost" onClick={decline} disabled={busy} data-testid={`court-referral-decline-${o.id}`}>Decline</Button>
            </>)}
            {o.case_id && o.stage !== "new" && o.stage !== "declined" && <Button variant="outline" onClick={() => navigate(`/joint/${o.case_id}`)} data-testid={`court-referral-open-case-${o.id}`}>Open case</Button>}
            {o.stage === "in_progress" && !o.case_id && <Button variant="outline" onClick={() => navigate(`/joint/new?referral=${o.id}`)} data-testid={`court-referral-continue-${o.id}`}>Invite parents</Button>}
            {o.stage === "in_progress" && <FinishOrder order={o} onDone={() => onChange("finished")} />}
          </div>

          {o.stage === "in_progress" && <FileWithCourt order={o} onFiled={() => onChange("finished")} />}
          {o.filed_report && (
            <p className="flex flex-wrap items-center gap-2 text-sm" data-testid={`order-filed-report-${o.id}`}><span className="font-semibold">Filed with the court {o.filed_report.filed_at?.slice(0, 10)}:</span> <a href={`${process.env.REACT_APP_BACKEND_URL}/api/professional/orders/${o.id}/filed-report`} target="_blank" rel="noreferrer" className="font-semibold text-brand-purple underline" data-testid={`order-filed-report-link-${o.id}`}>{o.filed_report.filename}</a>
              {o.filed_report.receipt && <a href={`${process.env.REACT_APP_BACKEND_URL}/api/professional/orders/${o.id}/filing-receipt`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 rounded-full border border-align-green/60 bg-align-green/15 px-3 py-0.5 text-xs font-semibold text-green-900 hover:bg-align-green/25" data-testid={`order-filing-receipt-${o.id}`}><FileText className="h-3.5 w-3.5" /> Filing receipt (PDF)</a>}
            </p>
          )}

          {o.case_id && o.stage !== "new" && o.stage !== "declined" && !o.closed && !o.filed_report && <ParentLinks refId={o.id} onSent={onChange} />}

          {o.case_id && o.stage !== "new" && o.stage !== "declined" && (
            <div data-testid={`order-parent-communication-${o.id}`}>
              <h3 className="text-sm font-semibold">Parent communication</h3>
              <p className="mb-3 text-xs text-muted-foreground">Everything with the parents happens here, not by email. Each parent sees only their own thread, and you can see when they open yours.</p>
              <CaseThreads caseId={o.case_id} compact onLoaded={onChange} professionalName={user?.name || ""} />
            </div>
          )}

          {o.stage === "new" && ask && (
            <div data-testid={`order-ask-court-thread-${o.id}`}>
              <p className="mb-2 text-xs text-muted-foreground">Ask the court anything you need to know before deciding — scope, deadlines, the order itself. The judge answers here; the thread stays on the order.</p>
              <CourtThread baseUrl={`/professional/court-referrals/${o.id}`} side="professional" />
            </div>
          )}
          {o.stage !== "new" && o.stage !== "declined" && <CourtThread baseUrl={`/professional/court-referrals/${o.id}`} side="professional" />}

          <OrderTimeline baseUrl={`/professional/orders/${o.id}`} testId={`order-timeline-${o.id}`} refreshKey={`${o.status}|${o.filed_report?.filed_at}|${o.court_order_pdf?.uploaded_at}|${o.court_ordered?.instructions_updated_at}|${o.invites_emailed_at}|${o.unread?.a}|${o.unread?.b}`} />
        </div>
      )}
    </li>
  );
}
