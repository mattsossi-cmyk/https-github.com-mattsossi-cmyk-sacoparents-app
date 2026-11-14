import { useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, FileDown, ScrollText } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";

let cache = null;
export const fetchCourtNotices = () => (cache ||= api.get("/court-notices").then((r) => r.data).catch(() => { cache = null; return null; }));

// Full text of both court-referred Important Notices (shared by the public /court-ordered page, the email-link page and the parent's acknowledgment form).
export function CourtNoticesText({ notices, compact = false, only }) {
  const list = (notices?.notices || []).filter((n) => !only || n.id === only);
  if (!list.length) return null;
  const body = compact ? "text-sm" : "text-sm sm:text-base";
  return (
    <div className="space-y-6" data-testid="court-notices-text">
      {list.map((n) => (
        <section key={n.id} className="rounded-lg border-l-4 border-brand-purple bg-brand-purple/5 p-4 sm:p-5" data-testid={`court-notice-${n.id}`}>
          <p className="text-[11px] font-bold uppercase tracking-widest text-brand-purple">{n.brand} · {n.kicker}</p>
          <h3 className="mt-1 text-base font-semibold text-[#1F2A44] md:text-lg">{n.title}</h3>
          <p className={`mt-2 italic text-[#1F2A44]/80 ${body}`}>{n.tagline}</p>
          <p className={`mt-2 leading-relaxed text-[#1F2A44]/90 ${body}`}>{n.intro}</p>
          {n.sections.map((s) => (
            <div key={s.heading} className="mt-4" data-testid={`court-notice-section-${n.id}-${s.heading[0]}`}>
              <h4 className="font-semibold text-[#1F2A44]">{s.heading}</h4>
              {s.lines.map((l, i) => <p key={i} className={`mt-1.5 leading-relaxed text-[#1F2A44]/90 ${body}`}>{l}</p>)}
              {s.bullets && <ul className={`mt-1.5 list-disc space-y-1 pl-6 text-[#1F2A44]/90 ${body}`}>{s.bullets.map((b) => <li key={b}>{b}</li>)}</ul>}
            </div>
          ))}
          <p className="mt-5 font-semibold text-[#1F2A44]">{n.closing.map((c, i) => <span key={i} className="block">{c}</span>)}</p>
        </section>
      ))}
    </div>
  );
}

// One notice + its "read and understood" box. Used twice (confidentiality/professional relationships, AI materials) by both signing forms.
export function NoticeWithCheckbox({ notices, id, checked, onChange, testPrefix }) {
  const n = (notices?.notices || []).find((x) => x.id === id);
  if (!n) return null;
  return (
    <div data-testid={`${testPrefix}-block-${id}`}>
      <CourtNoticesText notices={notices} compact only={id} />
      <label className="mt-3 flex cursor-pointer items-start gap-3 rounded-md border border-brand-purple/30 bg-brand-purple/5 p-4 text-sm" htmlFor={`${testPrefix}-${id}`}>
        <Checkbox id={`${testPrefix}-${id}`} checked={checked} onCheckedChange={(v) => onChange(v === true)} className="mt-0.5 h-6 w-6 border-brand-purple data-[state=checked]:bg-brand-purple" data-testid={`${testPrefix}-checkbox-${id}`} />
        <span className="font-medium text-[#1F2A44]">{n.ack_statement}</span>
      </label>
    </div>
  );
}

export const allTicked = (notices, ticked) => (notices?.notices || []).every((n) => ticked[n.id]);
export const noticeIds = (notices) => (notices?.notices || []).map((n) => n.id);

// Parent's case page: the three notices, each with an "I have read and understand" box, one typed signature. Stored per parent per case (backend court-notice-ack).
export function CourtNoticeGate({ caseId, onState }) {
  const [state, setState] = useState(null);
  const [ticked, setTicked] = useState({});
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => { api.get(`/joint/reports/${caseId}/court-notice`).then((r) => setState(r.data)).catch(() => setState({ required: false })); }, [caseId]);
  const gateOpen = !!state?.required && !state?.acknowledged;
  useEffect(() => { onState?.(gateOpen); }, [gateOpen, onState]);
  if (!state?.required) return null;
  const confirm = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/joint/reports/${caseId}/court-notice-ack`, { signature_name: name, accepted: noticeIds(state) });
      setState((s) => ({ ...s, acknowledged: data.acknowledged })); toast.success("Thank you — your acknowledgment is recorded");
    } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  const receipt = `${process.env.REACT_APP_BACKEND_URL}/api/joint/reports/${caseId}/court-notice-receipt.pdf`;
  if (state.acknowledged) {
    return (
      <div className="no-print mb-6 rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-900" data-testid="court-notice-acknowledged">
        <p className="flex flex-wrap items-center gap-2"><CheckCircle2 className="h-4 w-4" /> You signed the three Important Notices on {state.acknowledged.at.slice(0, 10)}{state.acknowledged.signature_name ? ` (signed ${state.acknowledged.signature_name})` : ""}.
          <a href={receipt} download className="inline-flex items-center gap-1 rounded-full border border-green-700/40 bg-white px-3 py-1 text-xs font-semibold text-green-900 hover:bg-green-100" data-testid="court-notice-receipt-link"><FileDown className="h-3.5 w-3.5" /> Download your signed acknowledgment (PDF)</a>
          <button type="button" className="underline" onClick={() => setOpen((v) => !v)} data-testid="court-notice-read-again">{open ? "Hide" : "Read them again"}</button></p>
        {open && <div className="mt-3"><CourtNoticesText notices={state} compact /></div>}
      </div>
    );
  }
  return (
    <div className="no-print mb-8 rounded-lg border-2 border-brand-purple bg-white p-5 sm:p-6" data-testid="court-notice-gate">
      <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-brand-purple"><ScrollText className="h-4 w-4" /> Please read before you begin the court-ordered path</p>
      <h2 className="mt-1 text-base font-semibold md:text-lg">Three Important Notices — please read and acknowledge each</h2>
      <p className="mt-1 text-sm text-muted-foreground">All three notices were included in your invitation email. Tick the box under each one to confirm you have read and understood it, then type your name to sign. Nothing in your case can be finalized until this is done. You can then download a signed copy for your attorney.</p>
      <div className="mt-4 space-y-6">
        {noticeIds(state).map((id) => <NoticeWithCheckbox key={id} notices={state} id={id} checked={!!ticked[id]} onChange={(v) => setTicked((t) => ({ ...t, [id]: v }))} testPrefix="court-notice-ack" />)}
      </div>
      <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
        <div>
          <label htmlFor="court-notice-signature" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Type your full name to sign all three</label>
          <Input id="court-notice-signature" value={name} onChange={(e) => setName(e.target.value)} placeholder="Your full name" className="mt-1 h-11" autoComplete="name" data-testid="court-notice-signature-input" />
        </div>
        <Button onClick={confirm} disabled={!allTicked(state, ticked) || name.trim().length < 2 || busy} className="h-11 rounded-full bg-brand-purple px-6 text-white hover:bg-brand-purple/90" data-testid="court-notice-ack-btn">{busy ? "Saving…" : "I understand — sign and continue"}</Button>
      </div>
      <p className="mt-2 text-xs text-muted-foreground">Your typed name, the date and the notice version are recorded with your case. Nothing else is added.</p>
    </div>
  );
}
