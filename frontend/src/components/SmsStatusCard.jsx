import { useEffect, useState } from "react";
import { toast } from "sonner";
import { MessageSquareText, RefreshCw, ShieldAlert } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";

const TONE = {
  delivered: "bg-align-green/25 text-green-900", accepted: "bg-secondary text-[#1F2A44]", filtered: "bg-red-600 text-white",
  undelivered: "bg-amber-100 text-amber-900", failed: "bg-red-100 text-red-800", skipped: "bg-secondary text-muted-foreground",
};
const LABEL = { delivered: "Delivered", accepted: "Accepted by Twilio", filtered: "Filtered by carrier", undelivered: "Undelivered", failed: "Rejected by Twilio", skipped: "Not sent" };
const when = (iso) => (iso ? new Date(iso).toLocaleString(undefined, { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }) : "—");

// Admin: what Twilio did with every text in the last 30 days. No message bodies — kind, role, case and outcome only.
export const SmsStatusCard = () => {
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => api.get("/admin/sms-status").then((r) => setD(r.data)).catch(() => setD({ configured: false, counts: {}, rows: [] }));
  useEffect(() => { load(); }, []);
  const refresh = async () => {
    setBusy(true);
    try { const { data } = await api.post("/admin/sms-status/refresh"); if (data.ok) { toast.success(`Checked ${data.checked} text${data.checked === 1 ? "" : "s"} with Twilio`); load(); } else toast.error(data.reason); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  if (!d) return null;
  const c = d.counts || {};
  const blocked = (c.filtered || 0) + (c.undelivered || 0) + (c.failed || 0);
  return (
    <section className="rounded-lg border border-border bg-white p-5" data-testid="sms-status-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand-purple"><MessageSquareText className="h-4 w-4" /> Texting health · last {d.window_days} days</p>
          <p className="mt-1 text-sm text-muted-foreground">Whether Twilio accepted, delivered, or a carrier filtered each parent text. Message contents are never stored.</p>
        </div>
        <Button size="sm" variant="outline" onClick={refresh} disabled={busy || !d.configured} className="gap-1.5" data-testid="sms-status-refresh"><RefreshCw className={`h-4 w-4 ${busy ? "animate-spin" : ""}`} /> Check delivery with Twilio</Button>
      </div>
      <div className="mt-3 flex flex-wrap gap-2 text-xs" data-testid="sms-status-summary">
        <span className={`rounded-full px-2.5 py-1 font-semibold ${d.configured ? "bg-align-green/25 text-green-900" : "bg-red-100 text-red-800"}`} data-testid="sms-status-configured">{d.configured ? "Twilio configured" : "Twilio NOT configured — no texts can go out"}</span>
        <span className="rounded-full bg-secondary px-2.5 py-1 font-semibold" data-testid="sms-status-stop">"Reply STOP" wording: included</span>
        {["delivered", "accepted", "filtered", "undelivered", "failed", "skipped"].map((k) => <span key={k} className={`rounded-full px-2.5 py-1 font-semibold ${TONE[k]}`} data-testid={`sms-status-count-${k}`}>{c[k] || 0} {LABEL[k].toLowerCase()}</span>)}
      </div>
      {blocked > 0 && <p className="mt-3 flex items-start gap-2 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900" role="alert" data-testid="sms-status-blocked"><ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" /> {blocked} text{blocked === 1 ? " was" : "s were"} not delivered. Carrier filtering (code 30007) or an unregistered sender (30034) usually means A2P 10DLC registration is missing or incomplete in the Twilio console.</p>}
      {d.unchecked > 0 && <p className="mt-2 text-xs text-muted-foreground" data-testid="sms-status-unchecked">{d.unchecked} accepted text{d.unchecked === 1 ? "" : "s"} not yet confirmed as delivered — use "Check delivery with Twilio". Last check: {when(d.last_check)}.</p>}
      {d.rows.length === 0 ? <p className="mt-4 text-sm text-muted-foreground" data-testid="sms-status-empty">No texts sent in this window.</p> : (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-sm" data-testid="sms-status-table">
            <thead className="bg-secondary/60 text-xs uppercase tracking-wider text-muted-foreground"><tr><th className="px-3 py-2 text-left font-semibold">When</th><th className="px-3 py-2 text-left font-semibold">Case</th><th className="px-3 py-2 text-left font-semibold">To</th><th className="px-3 py-2 text-left font-semibold">Type</th><th className="px-3 py-2 text-left font-semibold">Outcome</th><th className="px-3 py-2 text-left font-semibold">Detail</th></tr></thead>
            <tbody>
              {d.rows.map((r, i) => (
                <tr key={r.id || i} className="border-t border-border" data-testid={`sms-status-row-${i}`}>
                  <td className="whitespace-nowrap px-3 py-2 text-xs">{when(r.at)}</td>
                  <td className="px-3 py-2 font-mono text-xs">{r.case_code || "—"}</td>
                  <td className="px-3 py-2 text-xs">{r.to_role || "—"}</td>
                  <td className="px-3 py-2 text-xs">{(r.kind || "").replace(/_/g, " ")}</td>
                  <td className="px-3 py-2"><span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${TONE[r.outcome] || TONE.skipped}`} data-testid={`sms-status-outcome-${i}`}>{LABEL[r.outcome] || r.outcome}</span></td>
                  <td className="px-3 py-2 text-xs text-muted-foreground">{r.error_code ? `Code ${r.error_code} — ${r.help || r.error}` : r.error || r.twilio_status || ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
};
