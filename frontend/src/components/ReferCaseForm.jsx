import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Check, CheckCircle2, Lock, Send, Trash2 } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/context/AuthContext";

const EMPTY = { professional_id: "", cause_number: "", court_name: "", child_initials: "", parent_a_name: "", parent_a_email: "", parent_b_name: "", parent_b_email: "", parent_a_phone: "", parent_b_phone: "", parent_a_text_mode: "neutral", parent_b_text_mode: "neutral", note: "", subject: "co_parenting", hearing_date: "", requested_reports: ["family_violence", "co_parenting"], parties_zip: "", email_parents: false };

// Half-filled referrals are kept on the judge's own device (localStorage, per account) so a reload or session timeout never loses them.
const draftKey = (uid) => `align-refer-draft:${uid || "anon"}`;
const readDraft = (key) => { try { const d = JSON.parse(localStorage.getItem(key) || "null"); return d && typeof d === "object" ? d : null; } catch { return null; } };

const MATCH_BADGE = { nearby: ["Nearby", "bg-emerald-100 text-emerald-800"], same_area: ["Same area", "bg-amber-100 text-amber-800"], within_radius: ["Within radius", "bg-sky-100 text-sky-800"] };
const RADII = [[0, "Same area only"], [10, "Within 10 mi"], [25, "Within 25 mi"], [50, "Within 50 mi"], [100, "Within 100 mi"]];

// The safety screen is always first and cannot be removed; the rest are the court's choice.
const REPORT_TYPES = [
  ["family_violence", "Family Violence / Safety Assessment", true], ["foundation", "Foundation Statement"], ["agreement", "Co-Parenting Agreement"],
  ["co_parenting", "Co-Parenting Assessment"], ["medical", "Medical Assessment"], ["psychological", "Mental Health Assessment"], ["education", "Educational Assessment"],
];
const NO_SUBJECT = ["agreement", "foundation", "family_violence"]; // orders without their own assessment questionnaire
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const Step = ({ n, title, hint, children, testId }) => (
  <section className="mt-5" data-testid={testId}>
    <h3 className="flex items-center gap-2 text-sm font-semibold text-[#1F2A44]"><span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-brand-purple text-xs font-bold text-white">{n}</span>{title}</h3>
    {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
    <div className="mt-2">{children}</div>
  </section>
);

export function ReferCaseForm({ defaultCourt, onCreated, initialSent = null }) {
  const { user } = useAuth();
  const key = draftKey(user?.id);
  const blank = { ...EMPTY, court_name: defaultCourt || "" };
  const [pros, setPros] = useState([]);
  const [form, setForm] = useState(() => { const d = readDraft(key); return d ? { ...blank, ...d, requested_reports: ["family_violence", ...(d.requested_reports || []).filter((k) => k !== "family_violence")] } : blank; });
  const [restored, setRestored] = useState(() => Boolean(readDraft(key)));
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(initialSent);
  const [q, setQ] = useState("");
  const dirty = JSON.stringify(form) !== JSON.stringify(blank);
  useEffect(() => {
    if (dirty) localStorage.setItem(key, JSON.stringify(form));
    else localStorage.removeItem(key);
  }, [form, dirty, key]);
  const clearDraft = () => { localStorage.removeItem(key); setForm(blank); setRestored(false); };

  const [radius, setRadius] = useState(0);
  const zip = form.parties_zip.trim();
  useEffect(() => {
    const t = setTimeout(() => api.get("/court-dashboard/professionals", { params: { zip, radius } }).then((r) => setPros(r.data)).catch(() => {}), zip ? 250 : 0);
    return () => clearTimeout(t);
  }, [zip, radius]);

  const send = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/court-dashboard/referrals", form);
      toast.success(`Referred Cause No. ${data.cause_number} to ${data.professional_name}`);
      localStorage.removeItem(key); setRestored(false);
      const info = { ...data, email_parents: form.email_parents };
      setSent(info);
      setForm(blank); onCreated?.(info);
    } catch (e) { toast.error(formatApiError(e)); }
    finally { setBusy(false); }
  };

  const shown = pros.filter((p) => !q || `${p.name} ${p.pro_role} ${p.organization} ${p.city}`.toLowerCase().includes(q.toLowerCase()));
  const chosen = pros.find((p) => p.id === form.professional_id);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const toggleReport = (k) => setForm((f) => {
    if (k === "family_violence") return f;
    const rest = f.requested_reports.includes(k) ? f.requested_reports.filter((x) => x !== k) : [...f.requested_reports, k];
    const next = ["family_violence", ...rest.filter((x) => x !== "family_violence")];
    const first = next.find((x) => !NO_SUBJECT.includes(x)) || "safety";
    return { ...f, requested_reports: next, subject: first };
  });
  const parentsOk = form.parent_a_name.trim() && form.parent_b_name.trim() && EMAIL_RE.test(form.parent_a_email.trim()) && EMAIL_RE.test(form.parent_b_email.trim()) && form.parent_a_email.trim().toLowerCase() !== form.parent_b_email.trim().toLowerCase();
  const ready = form.professional_id && form.cause_number.trim() && form.requested_reports.length > 0 && parentsOk;

  if (sent) {
    return (
      <section className="bg-white border-2 border-align-green/60 rounded-xl p-6" data-testid="refer-case-sent">
        <h2 className="text-lg font-semibold flex items-center gap-2 text-green-900"><CheckCircle2 className="h-5 w-5" /> Case sent</h2>
        <p className="mt-1 text-sm text-muted-foreground">Cause No. <strong>{sent.cause_number}</strong> was referred to <strong>{sent.professional_name}</strong>{sent.case_code ? <> · Case ID <span className="font-mono">{sent.case_code}</span></> : null}.</p>
        <ol className="mt-4 space-y-1.5 text-sm list-decimal pl-5" data-testid="refer-case-sent-next">
          <li>{sent.professional_name} has been notified and will accept or decline in their dashboard; you are emailed either way.</li>
          <li>Both parents' private links are already prepared. {sent.email_parents ? "Align emailed each parent their own link in the court's name." : `${sent.professional_name} sends each parent their own link after accepting.`}</li>
          <li>Each parent completes a private safety check-in first, then their assessment. Raw answers are never shown to the court or the other parent.</li>
          <li>The Joint Report and Professional Statement return to this portal; track status under Court cases.</li>
        </ol>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button size="sm" onClick={() => setSent(null)} data-testid="refer-another-btn">Refer another case</Button>
        </div>
      </section>
    );
  }

  return (
    <section className="bg-white border-2 border-brand-purple/30 rounded-xl p-6" data-testid="refer-case-form">
      <h2 className="text-lg font-semibold flex items-center gap-2"><Send className="h-4 w-4 text-brand-purple" /> Refer Case to Professional</h2>
      <p className="text-sm text-muted-foreground mt-1">Choose the professional, describe the case, pick the assessments, add both parents, then submit. The professional guides the process and submits the Joint Report with a Professional Statement back to you.</p>
      {(dirty || restored) && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-md border border-align-yellow/60 bg-align-yellow/10 px-3 py-2 text-xs" data-testid="refer-draft-hint">
          <span>{restored ? "Draft restored from this device — your earlier entries are back." : "Draft saved on this device as you type; it survives a reload or session timeout."}</span>
          <button type="button" onClick={clearDraft} className="inline-flex items-center gap-1 font-medium text-brand-purple hover:underline" data-testid="refer-draft-clear-btn"><Trash2 className="h-3.5 w-3.5" /> Clear draft</button>
        </div>
      )}

      <Step n={1} title="Professional" hint="Approved professionals only. Enter the parties' ZIP to sort by proximity; you may still choose anyone." testId="refer-step-professional">
        <div className="flex flex-wrap items-center gap-2">
          <Input placeholder="Parties' ZIP" value={form.parties_zip} onChange={set("parties_zip")} inputMode="numeric" maxLength={10} className="h-8 w-[120px] text-xs" data-testid="refer-parties-zip" />
          {zip && <select value={radius} onChange={(e) => setRadius(Number(e.target.value))} className="h-8 rounded-md border border-input bg-white px-2 text-xs" data-testid="refer-radius-select">{RADII.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>}
          <Input placeholder="Search name, role, city…" value={q} onChange={(e) => setQ(e.target.value)} className="h-8 max-w-[220px] text-xs" data-testid="refer-pro-search" />
        </div>
        {zip && <p className="mt-1 text-xs text-muted-foreground" data-testid="refer-zip-hint">Sorted by proximity to ZIP {zip}: exact match first, then the same 3-digit area{radius ? `, then anyone within ${radius} miles (straight-line)` : ""}.</p>}
        <ul className="mt-2 max-h-56 overflow-y-auto divide-y divide-border rounded-md border border-border" data-testid="refer-pro-list">
          {shown.length === 0 && <li className="px-3 py-3 text-sm text-muted-foreground">No approved professionals match.</li>}
          {shown.map((p) => (
            <li key={p.id}>
              <button type="button" onClick={() => setForm({ ...form, professional_id: p.id })} className={`w-full text-left px-3 py-2 text-sm flex items-center justify-between gap-2 ${form.professional_id === p.id ? "bg-brand-purple/10" : "hover:bg-secondary/60"}`} data-testid={`refer-pro-option-${p.id}`}>
                <span><span className="font-medium">{p.name}</span> <span className="text-muted-foreground">{[p.pro_role, p.organization, [[p.city, p.state].filter(Boolean).join(", "), p.zip].filter(Boolean).join(" "), zip && !p.zip && !p.city ? "Location not listed" : ""].filter(Boolean).map((s) => `· ${s}`).join(" ")}</span></span>
                <span className="flex items-center gap-1.5 shrink-0">
                  {MATCH_BADGE[p.match] && <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${MATCH_BADGE[p.match][1]}`} data-testid={`refer-pro-match-${p.id}`}>{MATCH_BADGE[p.match][0]}{p.match !== "nearby" && p.distance_miles != null ? ` · ${p.distance_miles} mi` : ""}</span>}
                  {p.credentials_verified && <span className="text-[10px] font-semibold text-accent">VERIFIED</span>}
                </span>
              </button>
            </li>
          ))}
        </ul>
        {chosen && <p className="mt-1.5 text-xs text-brand-purple font-medium" data-testid="refer-pro-chosen">Selected: {chosen.name}{chosen.organization ? ` · ${chosen.organization}` : ""}</p>}
      </Step>

      <Step n={2} title="Case" testId="refer-step-case">
        <div className="grid sm:grid-cols-2 gap-3">
          <Input placeholder="Cause number *" value={form.cause_number} onChange={set("cause_number")} data-testid="refer-cause-number" />
          <Input placeholder="Court" value={form.court_name} onChange={set("court_name")} data-testid="refer-court-name" />
          <Input placeholder="Child initials (e.g. E.T.)" value={form.child_initials} onChange={set("child_initials")} data-testid="refer-child-initials" />
          <label className="flex items-center gap-2 text-sm text-muted-foreground"><span className="shrink-0">Hearing date</span><Input type="date" value={form.hearing_date} onChange={set("hearing_date")} className="h-10" data-testid="refer-hearing-date" /></label>
        </div>
        <p className="mt-1 text-xs text-muted-foreground">Hearing date is optional — reminders go to you and the professional one week before if nothing has been submitted.</p>
      </Step>

      <Step n={3} title="Order types" hint="The Family Violence / Safety screen is always first and cannot be removed. Tick every order type the court is making." testId="refer-step-assessments">
        <fieldset className="rounded-md border border-input bg-white p-3" data-testid="refer-report-types">
          <div className="grid gap-3 sm:grid-cols-2">
            {REPORT_TYPES.map(([k, l, locked]) => {
              const on = form.requested_reports.includes(k);
              return (
                <label key={k} className={`group relative flex min-h-[64px] cursor-pointer items-center gap-4 rounded-lg border-2 px-4 py-3 text-base transition-colors ${locked ? "cursor-default border-brand-purple bg-brand-purple/5 font-semibold text-brand-purple" : on ? "border-brand-purple bg-brand-purple/5 font-medium text-[#1F2A44]" : "border-input bg-white text-[#1F2A44] hover:border-brand-purple/60 hover:bg-brand-purple/5"}`} data-testid={`refer-report-tile-${k}`}>
                  <input type="checkbox" className="peer h-7 w-7 shrink-0 cursor-pointer appearance-none rounded-md border-2 border-input bg-white checked:border-brand-purple checked:bg-brand-purple disabled:cursor-default disabled:opacity-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-purple/40 focus-visible:ring-offset-2" checked={on} onChange={() => toggleReport(k)} disabled={locked} data-testid={`refer-report-${k}`} />
                  <Check className="pointer-events-none absolute left-[22px] top-1/2 h-5 w-5 -translate-y-1/2 text-white opacity-0 peer-checked:opacity-100" aria-hidden="true" strokeWidth={3} />
                  <span className="flex flex-1 flex-wrap items-center gap-x-2 gap-y-1 leading-snug">
                    {l}
                    {locked && <span className="inline-flex items-center gap-1 rounded-full bg-brand-purple/10 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider" data-testid="refer-report-safety-locked"><Lock className="h-3 w-3" /> Always first</span>}
                  </span>
                </label>
              );
            })}
          </div>
          <p className="mt-3 text-xs text-muted-foreground">Tap anywhere on a tile to add or remove it. Each parent starts with a private safety check-in. The professional then runs the assessments you selected and returns each Joint Report with a Professional Statement.</p>
        </fieldset>
      </Step>

      <Step n={4} title="Parents" hint="Both parents are required — each receives their own private link and code. Nothing one parent enters is shown to the other." testId="refer-step-parents">
        <div className="grid sm:grid-cols-2 gap-3">
          <Input placeholder="Parent A name *" value={form.parent_a_name} onChange={set("parent_a_name")} data-testid="refer-parent-a-name" />
          <Input placeholder="Parent A email *" type="email" value={form.parent_a_email} onChange={set("parent_a_email")} data-testid="refer-parent-a-email" />
          <Input placeholder="Parent B name *" value={form.parent_b_name} onChange={set("parent_b_name")} data-testid="refer-parent-b-name" />
          <Input placeholder="Parent B email *" type="email" value={form.parent_b_email} onChange={set("parent_b_email")} data-testid="refer-parent-b-email" />
        </div>
        {form.parent_a_email && form.parent_b_email && form.parent_a_email.trim().toLowerCase() === form.parent_b_email.trim().toLowerCase() && <p className="mt-1 text-xs text-red-700" data-testid="refer-parents-same-email">Each parent needs a different email address.</p>}
        <div className="mt-3 grid gap-3 sm:grid-cols-2" data-testid="refer-parent-phones">
          {["a", "b"].map((r) => (
            <div key={r} className="rounded-md border border-border bg-secondary/30 p-3" data-testid={`refer-parent-${r}-text-box`}>
              <Input placeholder={`Parent ${r.toUpperCase()} mobile (optional)`} type="tel" value={form[`parent_${r}_phone`]} onChange={set(`parent_${r}_phone`)} data-testid={`refer-parent-${r}-phone`} />
              <p className="mt-2 text-xs font-medium text-[#1F2A44]">If a mobile number is given, the professional's text to this parent:</p>
              <div className="mt-1.5 space-y-1.5 text-xs">
                {[["neutral", "Neutral — no link; points to the email (safest)"], ["link", "Include their private link"], ["none", "Do not text this parent"]].map(([v, label]) => (
                  <label key={v} className="flex cursor-pointer items-center gap-2" data-testid={`refer-parent-${r}-text-${v}`}>
                    <input type="radio" name={`text_mode_${r}`} className="h-5 w-5 accent-brand-purple" checked={form[`parent_${r}_text_mode`] === v} onChange={() => setForm({ ...form, [`parent_${r}_text_mode`]: v })} /> {label}
                  </label>
                ))}
              </div>
            </div>
          ))}
        </div>
        <Textarea placeholder="Instructions to the professional (scope, deadlines, what the court needs)…" value={form.note} onChange={set("note")} className="mt-3 min-h-[70px]" data-testid="refer-note" />
        <p className="mt-1 text-xs text-muted-foreground">You can attach the signed court-order PDF and refine these instructions from the case page after you submit.</p>
        <label className="mt-3 flex items-start gap-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm" data-testid="refer-protective-order-row">
          <input type="checkbox" className="mt-0.5 h-6 w-6 shrink-0 cursor-pointer accent-red-600" checked={Boolean(form.protective_order)} onChange={(e) => setForm({ ...form, protective_order: e.target.checked })} data-testid="refer-protective-order-checkbox" />
          <span><span className="font-semibold text-red-800">Protective order in place: parents must never be contacted or scheduled together.</span> <span className="text-red-900/80">The order carries a visible warning, and Align blocks any joint appointment or shared message. Each parent keeps their own private link and thread.</span></span>
        </label>
        <label className="mt-3 flex items-start gap-3 rounded-md border border-border bg-secondary/40 p-3 text-sm" data-testid="refer-email-parents-row">
          <input type="checkbox" className="mt-0.5 h-6 w-6 shrink-0 cursor-pointer accent-brand-purple" checked={form.email_parents} onChange={(e) => setForm({ ...form, email_parents: e.target.checked })} data-testid="refer-email-parents-checkbox" />
          <span><span className="font-medium">Email both parents their private links now, from the court.</span> <span className="text-muted-foreground">Off: the professional sends the links after accepting (the court never contacts parents). On: Align emails each parent today, naming the court and the professional; replies go to the professional.</span></span>
        </label>
      </Step>

      <Button onClick={send} disabled={busy || !ready} className="mt-5 bg-brand-purple hover:bg-brand-purple/90 text-white" data-testid="refer-submit-btn">{busy ? "Sending…" : "Submit to professional"}</Button>
      {!ready && <p className="mt-1.5 text-xs text-muted-foreground" data-testid="refer-ready-hint">Needed: {[!form.professional_id && "a professional", !form.cause_number.trim() && "cause number", !parentsOk && "both parents' names and different emails"].filter(Boolean).join(", ")}.</p>}
    </section>
  );
}
