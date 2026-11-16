import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, FileSignature, FileText, Printer, Plus, ShieldCheck } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { CourtDistrictPicker } from "@/components/court/CourtDistrictPicker";

const BASE = "/court-dashboard/referral-orders";
const PAGE = "/court/referral-orders";
const BACKEND = process.env.REACT_APP_BACKEND_URL;
export const documentUrl = (orderId, rev = 0) => `${BACKEND}/api${BASE}/${orderId}/document?v=${rev}`;
export const documentPdfUrl = (orderId) => `${BACKEND}/api${BASE}/${orderId}/document.pdf`;
export const proposedOrderUrl = () => `${BACKEND}/api${BASE}/proposed`;
export const proposedOrderPdfUrl = () => `${BACKEND}/api${BASE}/proposed.pdf`;

const input = "w-full min-h-[44px] rounded-md border border-border bg-white px-3 py-2 text-[15px] outline-none focus:border-brand-purple";
const lbl = "text-sm font-semibold text-[#1F2A44]";
const section = "rounded-lg border border-border bg-white p-5 flex flex-col gap-3";
const STATUS = { draft: "bg-amber-100 text-amber-900", signed: "bg-brand-purple/10 text-brand-purple", filed: "bg-align-green/30 text-green-900", void: "bg-secondary text-muted-foreground" };

const F = ({ id, label, children, hint }) => (
  <div className="flex flex-col gap-1.5">
    <label htmlFor={id} className={lbl}>{label}</label>
    {children}
    {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
  </div>
);
const Check = ({ checked, onChange, children, testId }) => (
  <label className="flex items-start gap-2.5 text-[15px] leading-snug">
    <input type="checkbox" className="mt-0.5 h-5 w-5 flex-none accent-[#5B2A86]" checked={!!checked} onChange={(e) => onChange(e.target.checked)} data-testid={testId} />
    <span>{children}</span>
  </label>
);

// ======================================================================= list
export function ReferralOrdersList() {
  const nav = useNavigate();
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const district = user?.profile?.judicial_district;
  useEffect(() => {
    if (!district) { setData(null); return; }
    api.get(BASE).then((r) => setData(r.data)).catch((e) => setError(formatApiError(e)));
  }, [district]);
  const create = async () => {
    setBusy(true);
    try { const { data: o } = await api.post(BASE, {}); nav(`${PAGE}/${o.id}`); } catch (e) { setError(formatApiError(e)); setBusy(false); }
  };
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8" data-testid="referral-orders-list">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Link to="/court-dashboard" className="inline-flex items-center gap-1 text-sm font-semibold text-brand-purple" data-testid="referral-orders-back"><ArrowLeft className="h-4 w-4" /> Judicial Portal</Link>
          <h1 className="text-3xl font-bold text-[#1F2A44]">Orders of Referral</h1>
          <p className="text-muted-foreground">Bexar County family district courts{district ? ` · ${district} Judicial District` : ""} · SA CoParents Align</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" asChild><a href={proposedOrderUrl()} target="_blank" rel="noreferrer" data-testid="referral-orders-proposed"><FileText className="mr-1.5 h-4 w-4" /> View proposed order</a></Button>
          {district && <Button onClick={create} disabled={busy} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="referral-orders-new"><Plus className="mr-1.5 h-4 w-4" /> New Order of Referral</Button>}
        </div>
      </div>
      {!district && (
        <div className="rounded-lg border border-brand-purple/30 bg-white p-5" data-testid="referral-orders-gate">
          <p className="mb-3 text-sm">Orders of Referral are available to the Bexar County family district courts. Choose your court to continue.</p>
          <CourtDistrictPicker />
        </div>
      )}
      {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800" data-testid="referral-orders-error">{error}</p>}
      {data && (
        <div className="flex flex-col gap-3">
          {data.orders.length === 0 && <p className="rounded-lg border border-dashed border-border bg-white p-6 text-sm text-muted-foreground" data-testid="referral-orders-empty">No orders yet. Start one here, or open a case in the Judicial Portal and choose “Start Order of Referral”.</p>}
          {data.orders.map((o) => (
            <Link key={o.id} to={`${PAGE}/${o.id}`} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border bg-white p-4 hover:border-brand-purple" data-testid={`referral-order-row-${o.id}`}>
              <div>
                <div className="font-bold">{o.fields.cause_number || "No cause number yet"}</div>
                <div className="text-sm text-muted-foreground">In the interest of {o.fields.child_names || "—"} · {o.fields.judicial_district} District Court · {o.fields.appointed_professional || "no professional yet"}</div>
              </div>
              <span className={`rounded-full px-3 py-1 text-sm font-semibold capitalize ${STATUS[o.status]}`} data-testid={`referral-order-status-${o.id}`}>{o.status}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

// ======================================================================= one order
export default function ReferralOrderPage() {
  const { orderId } = useParams();
  const [order, setOrder] = useState(null);
  const [meta, setMeta] = useState(null);
  const [f, setF] = useState(null);
  const [check, setCheck] = useState({ errors: [], warnings: [] });
  const [saveState, setSaveState] = useState("");
  const [error, setError] = useState("");
  const [rev, setRev] = useState(0);
  const [signOpen, setSignOpen] = useState(false);
  const timer = useRef(null);

  const dirty = useRef(false); // local edits pending → a late GET must not overwrite them
  const load = useCallback(() => Promise.all([api.get(`${BASE}/${orderId}`), api.get(`${BASE}/meta`)]).then(([o, m]) => {
    setOrder(o.data); setCheck({ errors: o.data.errors, warnings: o.data.warnings }); setMeta(m.data); setRev((v) => v + 1);
    if (!dirty.current) setF(o.data.fields);
  }), [orderId]);
  useEffect(() => {
    let alive = true;
    load().catch((e) => { if (alive) setError(formatApiError(e)); });
    return () => { alive = false; clearTimeout(timer.current); };
  }, [load]);

  const editable = order?.status === "draft";
  const set = (patch) => {
    if (!editable) return;
    const next = { ...f, ...patch };
    dirty.current = true;
    setF(next); setSaveState("Saving…");
    clearTimeout(timer.current);
    timer.current = setTimeout(async () => {
      try { const { data: r } = await api.put(`${BASE}/${orderId}`, next); dirty.current = false; setCheck({ errors: r.errors, warnings: r.warnings }); setSaveState("Draft saved"); setRev((v) => v + 1); }
      catch (e) { setSaveState(""); setError(formatApiError(e)); }
    }, 700);
  };
  const setPercent = (which, value) => {
    const n = parseFloat(value);
    const other = !isNaN(n) && n >= 0 && n <= 100 ? String(Math.round((100 - n) * 100) / 100) : "";
    set(which === "petitioner" ? { cost_option: "alternative", petitioner_percent: value, respondent_percent: other } : { cost_option: "alternative", respondent_percent: value, petitioner_percent: other });
  };
  const Days = ({ id, label, field }) => (
    <F id={id} label={label}><input id={id} inputMode="numeric" className={`${input} max-w-[120px]`} value={f[field] || ""} onChange={(e) => set({ [field]: e.target.value.replace(/\D/g, "") })} placeholder="days" data-testid={`ro-${field.replace(/_/g, "-")}`} /></F>
  );
  const choosePro = (id) => { const p = meta.professionals.find((x) => x.id === id); set({ professional_id: id || null, appointed_professional: p ? `${p.name}${p.pro_role ? `, ${p.pro_role}` : ""}` : f.appointed_professional }); };

  if (error && !order) return (
    <div className="m-8 flex flex-col items-start gap-3">
      <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-800" data-testid="referral-order-error">{error}</p>
      <Link to="/" className="inline-flex items-center gap-1 text-sm font-semibold text-brand-purple" data-testid="referral-order-error-home"><ArrowLeft className="h-4 w-4" /> Back to your dashboard</Link>
    </div>
  );
  if (!order || !f || !meta) return <p className="m-8 text-muted-foreground" data-testid="referral-order-loading">Loading order…</p>;

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6 px-4 py-6" data-testid={`referral-order-page-${order.id}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to={PAGE} className="inline-flex items-center gap-1 text-sm font-semibold text-brand-purple" data-testid="referral-order-back"><ArrowLeft className="h-4 w-4" /> All orders</Link>
          <h1 className="text-2xl font-bold text-[#1F2A44]">Order of Referral to SA CoParents Align</h1>
          <p className="text-sm text-muted-foreground">Bexar County · {f.judicial_district || "—"} Judicial District · <span className={`rounded-full px-2 py-0.5 font-semibold capitalize ${STATUS[order.status]}`} data-testid="referral-order-status">{order.status}</span>
            {editable && <span className="ml-2" data-testid="referral-order-savestate">{saveState}</span>}{order.case_id && <span className="ml-2">· linked to case</span>}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" asChild><a href={documentPdfUrl(orderId)} target="_blank" rel="noreferrer" data-testid="referral-order-print"><Printer className="mr-1.5 h-4 w-4" /> {editable ? "Draft PDF" : "Signed order PDF"}</a></Button>
          {editable && order.can_sign && <Button onClick={() => setSignOpen(true)} disabled={check.errors.length > 0} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="referral-order-sign-open"><FileSignature className="mr-1.5 h-4 w-4" /> Review &amp; sign</Button>}
          {editable && !order.can_sign && <span className="self-center text-xs text-muted-foreground" data-testid="referral-order-staff-note">Only the judge can sign</span>}
        </div>
      </div>

      {editable && check.errors.length > 0 && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900" data-testid="referral-order-errors">
          <div className="mb-1 font-bold">Before this order can be signed:</div>
          <ul className="list-disc pl-5">{check.errors.map((e) => <li key={e}>{e}</li>)}</ul>
        </div>
      )}
      {editable && check.warnings.length > 0 && <div className="rounded-lg border border-border bg-secondary/40 p-4 text-sm" data-testid="referral-order-warnings"><ul className="list-disc pl-5">{check.warnings.map((w) => <li key={w}>{w}</li>)}</ul></div>}
      {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
      {order.notify_failed && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800" data-testid="referral-order-notify-failed">The order is signed, but the case could not be opened automatically. Please refer the case from the Judicial Portal and attach this order.</p>}

      <div className="flex flex-col gap-6 xl:flex-row">
        {editable ? (
          <form className="flex min-w-0 flex-col gap-4 xl:w-[540px] xl:flex-none" onSubmit={(e) => e.preventDefault()} data-testid="referral-order-form">
            <fieldset className={section}>
              <legend className="px-1 font-bold">Caption</legend>
              <F id="cause" label="Cause No."><input id="cause" className={input} placeholder="e.g. 2026-CI-01234" value={f.cause_number} onChange={(e) => set({ cause_number: e.target.value })} data-testid="ro-cause" /></F>
              <F id="child" label="In the interest of (child's full name or names)"><input id="child" className={input} value={f.child_names} onChange={(e) => set({ child_names: e.target.value })} data-testid="ro-child" /></F>
              <div className="flex gap-4 text-[15px]">
                <label className="flex items-center gap-2"><input type="radio" name="mc" className="h-5 w-5 accent-[#5B2A86]" checked={f.minor_child_label === "child"} onChange={() => set({ minor_child_label: "child" })} data-testid="ro-one-child" />A minor child</label>
                <label className="flex items-center gap-2"><input type="radio" name="mc" className="h-5 w-5 accent-[#5B2A86]" checked={f.minor_child_label === "children"} onChange={() => set({ minor_child_label: "children" })} data-testid="ro-children" />Minor children</label>
              </div>
              <F id="district" label="Judicial district (Bexar County)" hint="Set from your court in the Judicial Portal."><input id="district" className={`${input} bg-secondary/40`} value={f.judicial_district ? `${f.judicial_district} Judicial District` : ""} readOnly data-testid="ro-district" /></F>
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">1 · Appointment &amp; deadlines</legend>
              <F id="pro" label="Appointed SA CoParents Align professional">
                <select id="pro" className={input} value={f.professional_id || ""} onChange={(e) => choosePro(e.target.value)} data-testid="ro-professional">
                  <option value="">Choose from the roster…</option>
                  {meta.professionals.map((p) => <option key={p.id} value={p.id}>{p.name}{p.pro_role ? ` — ${p.pro_role}` : ""}</option>)}
                </select>
              </F>
              <F id="pro-name" label="Name & credentials as printed on the order"><input id="pro-name" className={input} value={f.appointed_professional} onChange={(e) => set({ appointed_professional: e.target.value })} data-testid="ro-pro-name" /></F>
              <div className="grid gap-3 sm:grid-cols-2">
                <F id="rd" label="Referral date"><input id="rd" type="date" className={input} value={f.referral_date || ""} onChange={(e) => set({ referral_date: e.target.value })} data-testid="ro-referral-date" /></F>
                <F id="cd" label="Completion deadline"><input id="cd" type="date" className={input} value={f.completion_deadline || ""} onChange={(e) => set({ completion_deadline: e.target.value })} data-testid="ro-deadline" /></F>
                <Days id="invd" label="Invitation links sent within (days of this order)" field="invite_days" />
                <Days id="regd" label="Parents register within (days of the link)" field="register_days" />
              </div>
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">2 · Court-selected assessments &amp; documents</legend>
              <Check checked={f.assess_coparenting} onChange={(v) => set({ assess_coparenting: v })} testId="ro-assess-coparenting"><b>Co-Parenting Assessment</b></Check>
              <Check checked={f.assess_foundation} onChange={(v) => set({ assess_foundation: v })} testId="ro-assess-foundation"><b>Foundation Statement</b></Check>
              <Check checked={f.assess_agreement} onChange={(v) => set(v ? { assess_agreement: true, assess_foundation: true } : { assess_agreement: false })} testId="ro-assess-agreement"><b>Co-Parenting Agreement</b> <span className="text-muted-foreground">(adds Foundation Statement, per Section 5A)</span></Check>
              <Check checked={f.assess_legal_report} onChange={(v) => set({ assess_legal_report: v })} testId="ro-assess-legal-report"><b>Professional Legal Report</b> <span className="text-muted-foreground">(Legal Lens Review — ordered under Sections 2, 7 and 10; due the Section 7 report days after the completion deadline)</span></Check>
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">3 · Family violence / IPV <span className="font-normal text-muted-foreground">(check all that apply)</span></legend>
              <Check checked={f.fv_alleged} onChange={(v) => set({ fv_alleged: v })} testId="ro-fv-alleged">One or both parties have alleged family violence or IPV.</Check>
              <Check checked={f.fv_no_evidence} onChange={(v) => set({ fv_no_evidence: v })} testId="ro-fv-none">No evidence of family violence or IPV has been presented at the time of this referral.</Check>
              <Check checked={f.fv_not_determined} onChange={(v) => set({ fv_not_determined: v })} testId="ro-fv-undetermined">The Court has not determined whether family violence or IPV has occurred.</Check>
              <Check checked={f.protective_order} onChange={(v) => set({ protective_order: v })} testId="ro-protective-order">A protective order is in effect between the parties. <span className="text-muted-foreground">(The case is flagged so the parents are never contacted or scheduled together.)</span></Check>
              {f.protective_order && (
                <div className="grid gap-3 pl-7 sm:grid-cols-2">
                  <F id="pocn" label="Protective order cause no."><input id="pocn" className={input} value={f.po_cause_number} onChange={(e) => set({ po_cause_number: e.target.value })} data-testid="ro-po-cause" /></F>
                  <F id="poex" label="Expires (optional)"><input id="poex" type="date" className={input} value={f.po_expires || ""} onChange={(e) => set({ po_expires: e.target.value || null })} data-testid="ro-po-expires" /></F>
                </div>
              )}
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">7 · Report to the Court</legend>
              <div className="grid gap-3 sm:grid-cols-2">
                <Days id="repd" label="Report due within (days after the deadline)" field="report_days" />
                <Days id="incd" label="Incomplete-participation report within (days)" field="incomplete_days" />
              </div>
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">8 · Allocation of costs</legend>
              <label className="flex items-center gap-2.5 text-[15px]"><input type="radio" name="cost" className="h-5 w-5 accent-[#5B2A86]" checked={f.cost_option === "equal"} onChange={() => set({ cost_option: "equal", petitioner_percent: null, respondent_percent: null })} data-testid="ro-cost-equal" />A. Equal allocation (Petitioner 50% / Respondent 50%)</label>
              <label className="flex items-center gap-2.5 text-[15px]"><input type="radio" name="cost" className="h-5 w-5 accent-[#5B2A86]" checked={f.cost_option === "alternative"} onChange={() => set({ cost_option: "alternative" })} data-testid="ro-cost-alt" />B. Alternative allocation</label>
              {f.cost_option === "alternative" && (
                <div className="grid grid-cols-2 gap-3 pl-7">
                  <F id="pp" label="Petitioner %"><input id="pp" inputMode="decimal" className={input} value={f.petitioner_percent || ""} onChange={(e) => setPercent("petitioner", e.target.value)} data-testid="ro-petitioner-pct" /></F>
                  <F id="rp" label="Respondent %"><input id="rp" inputMode="decimal" className={input} value={f.respondent_percent || ""} onChange={(e) => setPercent("respondent", e.target.value)} data-testid="ro-respondent-pct" /></F>
                </div>
              )}
              <Check checked={f.cost_waiver} onChange={(v) => set({ cost_waiver: v })} testId="ro-cost-waiver"><b>C. Reduced or waived costs</b> based on a party's inability to pay</Check>
              {f.cost_waiver && (
                <div className="grid gap-3 pl-7 sm:grid-cols-2">
                  <F id="wp" label="For"><select id="wp" className={input} value={f.waiver_party} onChange={(e) => set({ waiver_party: e.target.value })} data-testid="ro-waiver-party"><option value="">Choose…</option><option>Petitioner</option><option>Respondent</option><option>Petitioner and Respondent</option></select></F>
                  <F id="wt" label="Reduction or waiver terms"><input id="wt" className={input} value={f.waiver_terms} onChange={(e) => set({ waiver_terms: e.target.value })} data-testid="ro-waiver-terms" /></F>
                </div>
              )}
              <div className="mt-1 text-sm font-semibold text-[#1F2A44]">D. Retainer, payment and additional expenses <span className="font-normal text-muted-foreground">(if applicable)</span></div>
              <Check checked={f.retainer} onChange={(v) => set({ retainer: v })} testId="ro-retainer"><b>Retainer</b> paid to the professional in the proportions above</Check>
              {f.retainer && (
                <div className="grid grid-cols-2 gap-3 pl-7">
                  <F id="ra" label="Total retainer ($)"><input id="ra" inputMode="decimal" className={input} value={f.retainer_amount} onChange={(e) => set({ retainer_amount: e.target.value })} data-testid="ro-retainer-amount" /></F>
                  <Days id="rdays" label="Due within (days of this order)" field="retainer_days" />
                </div>
              )}
              <Check checked={f.pay_deadline} onChange={(v) => set({ pay_deadline: v })} testId="ro-pay-deadline"><b>Payment deadline</b> for each invoice</Check>
              {f.pay_deadline && <div className="pl-7"><Days id="invoiced" label="Each invoice paid within (days of receipt)" field="invoice_days" /></div>}
              <Check checked={f.addl_expenses} onChange={(v) => set({ addl_expenses: v })} testId="ro-addl-expenses"><b>Additional expenses</b> (interviews, supplemental reports, testimony) allocated in the same proportions</Check>
            </fieldset>

            <fieldset className={`${section} border-brand-purple/40`} data-testid="ro-parents">
              <legend className="px-1 font-bold">Parent contacts for the invitation links <span className="font-normal text-muted-foreground">(not printed on the order)</span></legend>
              <p className="text-xs text-muted-foreground">{order.case_id ? "Taken from the linked case." : "When the judge signs, the case opens for the appointed professional, who then sends each parent their private link (Section 1)."}</p>
              <div className="grid gap-3 sm:grid-cols-2">
                <F id="pan" label="Parent A name"><input id="pan" className={input} value={f.parent_a_name} onChange={(e) => set({ parent_a_name: e.target.value })} disabled={!!order.case_id} data-testid="ro-parent-a-name" /></F>
                <F id="pae" label="Parent A email"><input id="pae" type="email" className={input} value={f.parent_a_email} onChange={(e) => set({ parent_a_email: e.target.value })} disabled={!!order.case_id} data-testid="ro-parent-a-email" /></F>
                <F id="pbn" label="Parent B name"><input id="pbn" className={input} value={f.parent_b_name} onChange={(e) => set({ parent_b_name: e.target.value })} disabled={!!order.case_id} data-testid="ro-parent-b-name" /></F>
                <F id="pbe" label="Parent B email"><input id="pbe" type="email" className={input} value={f.parent_b_email} onChange={(e) => set({ parent_b_email: e.target.value })} disabled={!!order.case_id} data-testid="ro-parent-b-email" /></F>
              </div>
            </fieldset>

            <fieldset className={section}>
              <legend className="px-1 font-bold">Signature block</legend>
              <F id="jn" label="Judge's printed name (optional)"><input id="jn" className={input} value={f.judge_name} onChange={(e) => set({ judge_name: e.target.value })} data-testid="ro-judge-name" /></F>
              <div className="grid gap-3 sm:grid-cols-2">
                <F id="pn" label="Petitioner / attorney (printed name)"><input id="pn" className={input} value={f.petitioner_name} onChange={(e) => set({ petitioner_name: e.target.value })} /></F>
                <F id="pt" label="Petitioner TBN"><input id="pt" className={input} value={f.petitioner_tbn} onChange={(e) => set({ petitioner_tbn: e.target.value })} /></F>
                <F id="rn" label="Respondent / attorney (printed name)"><input id="rn" className={input} value={f.respondent_name} onChange={(e) => set({ respondent_name: e.target.value })} /></F>
                <F id="rt" label="Respondent TBN"><input id="rt" className={input} value={f.respondent_tbn} onChange={(e) => set({ respondent_tbn: e.target.value })} /></F>
              </div>
            </fieldset>
          </form>
        ) : (
          <SignedPanel order={order} orderId={orderId} onChange={load} canSign={order.can_sign} />
        )}

        <div className="min-w-0 flex-1 overflow-hidden rounded-lg border border-border bg-secondary/40" data-testid="referral-order-preview">
          <div className="border-b border-border bg-white px-4 py-2 text-sm font-semibold" data-testid="referral-order-preview-title">{editable ? "Live preview — this is the order that will be signed" : order.status === "void" ? "Voided order (kept for the record — no longer in effect)" : "Signed order (document of record)"}</div>
          <iframe title="Order of Referral preview" src={documentUrl(orderId, rev)} className="h-[1100px] w-full bg-white" data-testid="referral-order-iframe" />
        </div>
      </div>

      {signOpen && <SignDialog orderId={orderId} defaultName={f.judge_name} onClose={() => setSignOpen(false)} onSigned={() => { setSignOpen(false); load(); }} />}
    </div>
  );
}

// ======================================================================= sign
function SignDialog({ orderId, defaultName, onClose, onSigned }) {
  const [name, setName] = useState(defaultName || "");
  const [attest, setAttest] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const sign = async () => {
    setBusy(true); setError("");
    try { await api.post(`${BASE}/${orderId}/sign`, { typed_name: name, attest }); toast.success("Order signed — the appointed professional has been notified"); onSigned(); }
    catch (e) { setError(formatApiError(e)); setBusy(false); }
  };
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#1F2A44]/60 p-4" role="dialog" aria-modal="true" aria-labelledby="sign-title" data-testid="referral-order-sign-dialog">
      <div className="flex w-full max-w-lg flex-col gap-4 rounded-xl bg-white p-6 shadow-2xl">
        <h2 id="sign-title" className="flex items-center gap-2 text-xl font-bold"><ShieldCheck className="h-5 w-5 text-brand-purple" /> Sign the Order of Referral</h2>
        <p className="text-sm text-muted-foreground">Once signed, the order is locked and cannot be edited; its SHA-256 fingerprint is recorded. To change it later, void it and start a new order. The appointed professional is notified and the case opens for the parents' links.</p>
        <F id="sig-name" label="Type your full name as your electronic signature"><input id="sig-name" className={input} value={name} onChange={(e) => setName(e.target.value)} autoFocus data-testid="referral-order-sign-name" /></F>
        <Check checked={attest} onChange={setAttest} testId="referral-order-sign-attest">I am the presiding judge, I have reviewed this order, and I intend this typed name to be my electronic signature on it.</Check>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800" data-testid="referral-order-sign-error">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button variant="outline" onClick={onClose} data-testid="referral-order-sign-cancel">Cancel</Button>
          <Button onClick={sign} disabled={busy || !attest || name.trim().length < 3} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="referral-order-sign-submit">{busy ? "Signing…" : "Sign order"}</Button>
        </div>
      </div>
    </div>
  );
}

// ======================================================================= after signing
function SignedPanel({ order, orderId, onChange, canSign }) {
  const [filedDate, setFiledDate] = useState(order.filed_date || "");
  const [file, setFile] = useState(null);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const markFiled = async (e) => {
    e.preventDefault(); setBusy(true);
    const fd = new FormData(); fd.append("filed_date", filedDate); if (file) fd.append("file", file);
    try { await api.post(`${BASE}/${orderId}/filed`, fd); toast.success("Clerk filing recorded"); onChange(); } catch (err) { toast.error(formatApiError(err)); } finally { setBusy(false); }
  };
  const voidOrder = async () => {
    if (!window.confirm("Void this signed order? It stays in the audit log; you will start a new order to replace it.")) return;
    try { await api.post(`${BASE}/${orderId}/void`, { reason }); toast.success("Order voided"); onChange(); } catch (err) { toast.error(formatApiError(err)); }
  };
  return (
    <div className="flex min-w-0 flex-col gap-4 xl:w-[420px] xl:flex-none" data-testid="referral-order-signed-panel">
      <div className={section}>
        <h2 className="font-bold">Signature</h2>
        {order.signature ? (
          <div className="text-[15px]" data-testid="referral-order-signature">Signed by <b>{order.signature.name}</b><br />{order.signature.signed_at_display}
            <div className="mt-2 break-all text-xs text-muted-foreground" data-testid="referral-order-sha">SHA-256: {order.sha256}</div>
            <a href={documentPdfUrl(orderId)} target="_blank" rel="noreferrer" className="mt-3 inline-flex items-center gap-1.5 rounded-md bg-brand-purple px-3 py-2 text-sm font-semibold text-white hover:bg-brand-purple/90" data-testid="referral-order-pdf"><FileText className="h-4 w-4" /> Download signed order (PDF)</a>
            <p className="mt-1 text-[11px] text-muted-foreground">The PDF prints the SHA-256 fingerprint in the footer of every page.</p>
            <a href={`${BACKEND}/api${BASE}/${orderId}/document?download=1`} className="mt-1 inline-block text-xs font-semibold text-brand-purple underline" data-testid="referral-order-download">Download the hashed source document (the exact file this fingerprint was taken from)</a>
          </div>
        ) : <p className="text-muted-foreground">—</p>}
        {order.status === "void" && <p className="rounded-md bg-secondary p-2 text-sm" data-testid="referral-order-void-reason">Voided: {order.void_reason}</p>}
        {order.case_id && <Link to={`/court/case/${order.case_id}`} className="text-sm font-semibold text-brand-purple underline" data-testid="referral-order-open-case">Open the case in the Judicial Portal →</Link>}
      </div>
      {order.status !== "void" && (
        <form onSubmit={markFiled} className={section} data-testid="referral-order-filing-form">
          <h2 className="font-bold">Clerk filing</h2>
          {order.filed_date && <p className="text-sm" data-testid="referral-order-filed-date">Filed with the District Clerk on <b>{order.filed_date}</b>{order.filed_copy && <> · <a href={`${BACKEND}/api${BASE}/${orderId}/filed-copy`} target="_blank" rel="noreferrer" className="font-semibold text-brand-purple underline" data-testid="referral-order-filed-copy">file-stamped copy</a></>}</p>}
          <F id="fd" label="Date filed with the District Clerk"><input id="fd" type="date" required className={input} value={filedDate} onChange={(e) => setFiledDate(e.target.value)} data-testid="referral-order-filed-input" /></F>
          <F id="ff" label="File-stamped copy (PDF, optional)"><input id="ff" type="file" accept="application/pdf" onChange={(e) => setFile(e.target.files[0] || null)} data-testid="referral-order-filed-file" /></F>
          <Button type="submit" disabled={busy || !filedDate} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="referral-order-filed-submit">{order.status === "filed" ? "Update filing" : "Record filing"}</Button>
        </form>
      )}
      {canSign && order.status !== "void" && (
        <div className={section}>
          <h2 className="font-bold">Void this order</h2>
          <p className="text-sm text-muted-foreground">Use only if the signed order must be replaced. The original stays in the audit log.</p>
          <input aria-label="Reason for voiding" className={input} placeholder="Reason" value={reason} onChange={(e) => setReason(e.target.value)} data-testid="referral-order-void-reason-input" />
          <Button variant="outline" onClick={voidOrder} disabled={reason.trim().length < 3} className="border-red-300 text-red-800" data-testid="referral-order-void-submit">Void order</Button>
        </div>
      )}
    </div>
  );
}
