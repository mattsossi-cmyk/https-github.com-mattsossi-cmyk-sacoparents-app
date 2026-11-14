import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { CheckCircle2, ScrollText } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { BrandLogo } from "@/components/Brand";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NoticeWithCheckbox, ConfirmSend, allTicked, noticeIds } from "@/components/CourtNotices";

// Public page reached from the "Read and acknowledge" button in the invitation email. The private-link token identifies the parent.
export default function Acknowledge() {
  const { token } = useParams();
  const [info, setInfo] = useState(null);
  const [error, setError] = useState(null);
  const [ticked, setTicked] = useState({});
  const [name, setName] = useState("");
  const [attorney, setAttorney] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.get(`/invitations/${token}/notice`).then((r) => setInfo(r.data)).catch((e) => setError(formatApiError(e))); }, [token]);

  const sign = async () => {
    setConfirming(false);
    setBusy(true);
    try {
      const { data } = await api.post(`/invitations/${token}/notice-ack`, { signature_name: name, accepted: noticeIds(info), attorney_email: attorney });
      setInfo((s) => ({ ...s, acknowledged: data.acknowledged })); toast.success(attorney ? "Thank you — your acknowledgment is recorded and a copy is on its way to your attorney" : "Thank you — your acknowledgment is recorded");
    } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };

  return (
    <div className="min-h-screen bg-background px-4 py-8 sm:py-12">
      <div className="mx-auto max-w-3xl">
        <Link to="/" className="inline-flex"><BrandLogo /></Link>
        {error && <p className="mt-8 rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive" data-testid="acknowledge-error">{error}</p>}
        {!error && !info && <p className="mt-8 text-sm text-muted-foreground" data-testid="acknowledge-loading">Loading your notice…</p>}
        {info && !info.required && <p className="mt-8 text-sm text-muted-foreground" data-testid="acknowledge-not-required">This case is not court-referred, so no notice needs to be signed. <a className="underline" href={info.join_link}>Continue to your private link</a>.</p>}
        {info?.required && info.acknowledged && (
          <div className="mt-8 rounded-lg border border-green-200 bg-green-50 p-5 text-green-900" data-testid="acknowledge-done">
            <p className="flex items-center gap-2 font-semibold"><CheckCircle2 className="h-5 w-5" /> Thank you{info.first_name ? `, ${info.first_name}` : ""} — all three Important Notices are signed.</p>
            <p className="mt-1 text-sm">Signed {info.acknowledged.at.slice(0, 10)}{info.acknowledged.signature_name ? ` as "${info.acknowledged.signature_name}"` : ""}. It is recorded with your case, and a signed PDF copy for your attorney has been emailed to you{info.acknowledged.attorney_email ? ` and to ${info.acknowledged.attorney_email}` : ""} — it is also available on your case page once you sign in.</p>
            <Button asChild className="mt-4 h-11 rounded-full bg-brand-purple px-6 text-white hover:bg-brand-purple/90"><a href={info.join_link} data-testid="acknowledge-continue-link">{info.joined ? "Go to your case" : "Continue — create your account with your private link"}</a></Button>
          </div>
        )}
        {info?.required && !info.acknowledged && (
          <div className="mt-8 rounded-lg border-2 border-brand-purple bg-white p-5 sm:p-6" data-testid="acknowledge-form">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-brand-purple"><ScrollText className="h-4 w-4" /> Court-referred case{info.case_code ? ` · ${info.case_code}` : ""}</p>
            <h1 className="mt-1 text-2xl font-semibold text-[#1F2A44] sm:text-3xl">Three Important Notices — please read and acknowledge each</h1>
            <p className="mt-2 text-sm text-muted-foreground">{info.first_name ? `${info.first_name}, ` : ""}{info.professional_name ? `${info.professional_name} has` : "your professional has"} invited you to SA CoParents Align. Before anything in your case can be finalized, please read the three notices, tick the box under each, and type your name to sign. It takes about three minutes.</p>
            <div className="mt-5 space-y-6">
              {noticeIds(info).map((id) => <NoticeWithCheckbox key={id} notices={info} id={id} checked={!!ticked[id]} onChange={(v) => setTicked((t) => ({ ...t, [id]: v }))} testPrefix="acknowledge" />)}
            </div>
            <div className="mt-4 grid gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
              <div>
                <label htmlFor="ack-name" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Type your full name to sign all three</label>
                <Input id="ack-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Your full name" className="mt-1 h-11" autoComplete="name" data-testid="acknowledge-signature-input" />
              </div>
              <Button onClick={() => (attorney.trim() ? setConfirming(true) : sign())} disabled={!allTicked(info, ticked) || name.trim().length < 2 || busy || confirming} className="h-11 rounded-full bg-brand-purple px-6 text-white hover:bg-brand-purple/90" data-testid="acknowledge-sign-btn">{busy ? "Saving…" : "I understand — sign"}</Button>
            </div>
            <div className="mt-3">
              <label htmlFor="ack-attorney" className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Also send a signed copy to my attorney (optional)</label>
              <Input id="ack-attorney" type="email" value={attorney} onChange={(e) => setAttorney(e.target.value)} placeholder="attorney@lawfirm.com" className="mt-1 h-11 sm:max-w-sm" autoComplete="email" data-testid="acknowledge-attorney-input" />
            </div>
            {confirming && <ConfirmSend email={attorney} label="Sign and send a copy of the signed PDF to" onYes={sign} onNo={() => setConfirming(false)} testPrefix="acknowledge-attorney-confirm" />}
            <p className="mt-2 text-xs text-muted-foreground">Only your typed name, the date and the notice version are recorded. No case information is shown on this page. Your attorney receives the signed PDF only — never your private link.</p>
          </div>
        )}
      </div>
    </div>
  );
}
