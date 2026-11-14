import { useEffect, useState } from "react";
import { toast } from "sonner";
import { CheckCircle2, ScrollText } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";

let cache = null;
export const fetchCourtNotices = () => (cache ||= api.get("/court-notices").then((r) => r.data).catch(() => { cache = null; return null; }));

// Full text of both court-referred notices (shared by the public /court-ordered page and the parent's acknowledgement box).
export function CourtNoticesText({ notices, compact = false }) {
  if (!notices) return null;
  const pro = notices.professional_notice, priv = notices.privacy_notice;
  const body = compact ? "text-sm" : "text-sm sm:text-base";
  return (
    <div className="space-y-6" data-testid="court-notices-text">
      <section className="rounded-lg border-l-4 border-brand-purple bg-brand-purple/5 p-4 sm:p-5" data-testid="court-notice-professional">
        <h3 className="text-base font-semibold text-[#1F2A44] md:text-lg">{pro.title}</h3>
        {pro.lines.map((l, i) => <p key={i} className={`mt-2 leading-relaxed text-[#1F2A44]/90 ${body}`}>{l}</p>)}
      </section>
      <section className="rounded-lg border-l-4 border-brand-purple bg-brand-purple/5 p-4 sm:p-5" data-testid="court-notice-privacy">
        <p className="text-[11px] font-bold uppercase tracking-widest text-brand-purple">{priv.kicker}</p>
        <h3 className="mt-1 text-base font-semibold text-[#1F2A44] md:text-lg">{priv.title}</h3>
        <p className={`mt-2 leading-relaxed text-[#1F2A44]/90 ${body}`}>{priv.intro}</p>
        {priv.sections.map((s) => (
          <div key={s.heading} className="mt-4">
            <h4 className="font-semibold text-[#1F2A44]">{s.heading}</h4>
            {s.lines.map((l, i) => <p key={i} className={`mt-1.5 leading-relaxed text-[#1F2A44]/90 ${body}`}>{l}</p>)}
            {s.bullets && <ul className={`mt-1.5 list-disc space-y-1 pl-6 text-[#1F2A44]/90 ${body}`}>{s.bullets.map((b) => <li key={b}>{b}</li>)}</ul>}
          </div>
        ))}
        <p className="mt-5 font-semibold text-[#1F2A44]">{priv.closing.map((c, i) => <span key={i} className="block">{c}</span>)}</p>
      </section>
    </div>
  );
}

// Parent's case page: both notices with an "I have read and understand" box. Stored per parent per case (backend court-notice-ack).
export function CourtNoticeGate({ caseId }) {
  const [state, setState] = useState(null);
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => { api.get(`/joint/reports/${caseId}/court-notice`).then((r) => setState(r.data)).catch(() => setState({ required: false })); }, [caseId]);
  if (!state?.required) return null;
  const confirm = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/joint/reports/${caseId}/court-notice-ack`);
      setState((s) => ({ ...s, acknowledged: data.acknowledged })); toast.success("Thank you — your confirmation is recorded");
    } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  if (state.acknowledged) {
    return (
      <div className="no-print mb-6 rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-900" data-testid="court-notice-acknowledged">
        <p className="flex flex-wrap items-center gap-2"><CheckCircle2 className="h-4 w-4" /> You confirmed you read and understood the court-referred notices on {state.acknowledged.at.slice(0, 10)}.
          <button type="button" className="underline" onClick={() => setOpen((v) => !v)} data-testid="court-notice-read-again">{open ? "Hide" : "Read them again"}</button></p>
        {open && <div className="mt-3"><CourtNoticesText notices={state} compact /></div>}
      </div>
    );
  }
  return (
    <div className="no-print mb-8 rounded-lg border-2 border-brand-purple bg-white p-5 sm:p-6" data-testid="court-notice-gate">
      <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-brand-purple"><ScrollText className="h-4 w-4" /> Please read before you begin</p>
      <h2 className="mt-1 text-base font-semibold md:text-lg">Two notices for court-referred parents</h2>
      <p className="mt-1 text-sm text-muted-foreground">These were included in your invitation email. Please confirm below that you have read and understood them.</p>
      <div className="mt-4"><CourtNoticesText notices={state} compact /></div>
      <label className="mt-5 flex cursor-pointer items-start gap-3 rounded-md border border-brand-purple/30 bg-brand-purple/5 p-4 text-sm" htmlFor="court-notice-ack">
        <Checkbox id="court-notice-ack" checked={ok} onCheckedChange={(v) => setOk(v === true)} className="mt-0.5 h-6 w-6 border-brand-purple data-[state=checked]:bg-brand-purple" data-testid="court-notice-ack-checkbox" />
        <span className="font-medium text-[#1F2A44]">{state.ack_statement}</span>
      </label>
      <Button onClick={confirm} disabled={!ok || busy} className="mt-4 h-11 rounded-full bg-brand-purple px-6 text-white hover:bg-brand-purple/90" data-testid="court-notice-ack-btn">{busy ? "Saving…" : "I understand — continue"}</Button>
    </div>
  );
}
