import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { KeyRound, Mail } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const COURT_ROLES = ["Judge", "Associate judge", "Court coordinator", "Staff attorney / briefing attorney", "Other court staff"];

// Judges and court staff sign in with a 6-digit code emailed to their court address (no password needed).
export function CourtCodeSignIn({ initialEmail = "", onUsePassword }) {
  const { refresh } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(initialEmail);
  const [step, setStep] = useState("email");
  const [info, setInfo] = useState(null);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [organization, setOrganization] = useState("");
  const [proRole, setProRole] = useState("Judge");
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [cooldown, setCooldown] = useState(0);
  useEffect(() => { if (cooldown <= 0) return undefined; const t = setTimeout(() => setCooldown((c) => c - 1), 1000); return () => clearTimeout(t); }, [cooldown]);

  const request = async (e) => {
    e?.preventDefault();
    setBusy(true); setError("");
    try {
      const { data } = await api.post("/auth/court/code/request", { email });
      setInfo(data); setStep("code"); setCooldown(60);
      if (data.court_name && !organization) setOrganization(data.court_name);
      toast.success("Check your court inbox — your 6-digit code is on its way (valid for 10 minutes).");
    } catch (err) { const m = formatApiError(err); setError(m); if (err?.response?.status === 429) setCooldown(60); }
    finally { setBusy(false); }
  };
  const verify = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await api.post("/auth/court/code/verify", { email, code, name, organization, pro_role: proRole, agreements_accepted: agreed });
      await refresh();
      navigate("/court-dashboard");
    } catch (err) { setError(formatApiError(err)); }
    finally { setBusy(false); }
  };

  return (
    <form onSubmit={step === "email" ? request : verify} className="space-y-5" data-testid="court-code-form">
      <div className="rounded-md border border-brand-purple/30 bg-brand-purple/5 p-3 text-sm" data-testid="court-code-intro">
        <p className="font-semibold text-brand-purple flex items-center gap-2"><KeyRound className="h-4 w-4" /> Court sign-in by email code</p>
        <p className="text-muted-foreground mt-1 text-xs">Enter your court email. We send a one-time 6-digit code — no password to remember. Approved court domains and invited addresses are activated immediately.</p>
      </div>
      <div className="space-y-2">
        <Label htmlFor="court-email">Court email</Label>
        <Input id="court-email" type="email" className="h-12" value={email} onChange={(e) => setEmail(e.target.value)} required disabled={step === "code"} data-testid="court-code-email-input" />
      </div>
      {step === "code" && (
        <>
          <div className="space-y-2">
            <Label htmlFor="court-code">6-digit code</Label>
            <Input id="court-code" inputMode="numeric" autoComplete="one-time-code" className="h-12 tracking-[0.4em] text-center text-lg" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))} required maxLength={6} placeholder="••••••" data-testid="court-code-input" />
            <p className="text-xs text-muted-foreground">
              Sent to <strong>{email}</strong>. Check spam if it is not there within a minute.{" "}
              {cooldown > 0 ? <span data-testid="court-code-resend-countdown">Resend in {cooldown}s</span> : <button type="button" onClick={request} className="text-primary underline" data-testid="court-code-resend-btn">Resend code</button>}
            </p>
          </div>
          {info?.new_account && (
            <div className="space-y-4 rounded-md border border-border p-3" data-testid="court-code-new-account">
              <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">First sign-in — tell us who you are</p>
              <div className="space-y-2"><Label htmlFor="court-name">Full name</Label><Input id="court-name" className="h-11" value={name} onChange={(e) => setName(e.target.value)} required data-testid="court-code-name-input" /></div>
              <div className="space-y-2"><Label htmlFor="court-org">Court (e.g. 285th District Court, Bexar County)</Label><Input id="court-org" className="h-11" value={organization} onChange={(e) => setOrganization(e.target.value)} data-testid="court-code-org-input" /></div>
              <div className="space-y-2"><Label htmlFor="court-role">Court role</Label>
                <select id="court-role" value={proRole} onChange={(e) => setProRole(e.target.value)} className="h-11 w-full rounded-md border border-input bg-white px-3 text-sm" data-testid="court-code-role-select">{COURT_ROLES.map((x) => <option key={x}>{x}</option>)}</select></div>
              <label className="flex items-start gap-2.5 text-sm text-muted-foreground" data-testid="court-code-agreements-row">
                <input type="checkbox" className="mt-1" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} data-testid="court-code-agreements-checkbox" />
                <span>I accept the <Link to="/legal/professional-use" className="text-primary hover:underline">Judicial Portal terms</Link>, confidentiality acknowledgment and <Link to="/privacy-policy" className="text-primary hover:underline">Privacy Policy</Link>. Court packets are read-only and every opening is logged.</span>
              </label>
            </div>
          )}
        </>
      )}
      {error && <div role="alert" className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700" data-testid="court-code-error">{error}</div>}
      <Button type="submit" className="w-full h-12 gap-2" disabled={busy || (step === "code" && (code.length !== 6 || (info?.new_account && (!name.trim() || !agreed))))} data-testid="court-code-submit-btn">
        <Mail className="h-4 w-4" /> {busy ? "Please wait…" : step === "email" ? "Email me a sign-in code" : "Sign in"}
      </Button>
      <button type="button" onClick={onUsePassword} className="w-full text-center text-sm text-muted-foreground hover:text-foreground" data-testid="court-code-use-password-btn">Use a password instead</button>
    </form>
  );
}
