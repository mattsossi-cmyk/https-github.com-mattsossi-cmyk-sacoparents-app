import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ExternalLink, History as HistoryIcon, Plus, RotateCcw, Save, ShieldAlert, Trash2 } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const OPT_FIELDS = [["name", "Name (report table)"], ["short", "Short phrase (proposed line)"], ["what", "What it is (one sentence)"], ["fvLine", "Family-violence line (optional)"]];
const RES_FIELDS = [["name", "Name *"], ["forText", "For (what it offers)"], ["contact", "Contact"]];
const ROS_FIELDS = [["name", "Name *"], ["role", "Role (e.g. Parenting Facilitator)"], ["credentials", "Credentials"], ["forText", "For (option it serves)"], ["contact", "Contact"], ["disclosure", "Relationship disclosure *"], ["license_url", "Licence lookup link (https://…)", "url"], ["license_expires", "Licence expires", "date"]];
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 24) || `x${Date.now().toString(36)}`;

function LicenceChip({ item, testId }) {
  const [y, m, d] = item.license_expires.split("-").map(Number);
  const now = new Date();
  const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate())) / 86400000);
  const cls = days < 0 ? "bg-red-50 text-red-800 border-red-200" : days <= 60 ? "bg-amber-50 text-amber-800 border-amber-200" : "bg-emerald-50 text-emerald-800 border-emerald-200";
  const text = days < 0 ? `Licence expired ${-days} day${-days === 1 ? "" : "s"} ago — hidden from reports until renewed` : days <= 60 ? `Licence expires in ${days} day${days === 1 ? "" : "s"}` : `Licence current until ${item.license_expires}`;
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <span className={`rounded-full border px-2 py-0.5 font-semibold ${cls}`} data-testid={`${testId}-licence`}>{text}</span>
      {item.license_url && <a href={item.license_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-brand-purple underline" data-testid={`${testId}-licence-link`}><ExternalLink className="h-3 w-3" /> Check licence</a>}
    </div>
  );
}

function History({ onRestored }) {
  const [rows, setRows] = useState(null);
  const load = () => api.get("/admin/report-menus/history").then((r) => setRows(r.data)).catch((e) => toast.error(formatApiError(e)));
  const restore = async (h) => {
    if (!window.confirm(`Restore the menus saved ${h.saved_at.slice(0, 16).replace("T", " ")} by ${h.saved_by || "admin"}? The current menus stay in the history.`)) return;
    try { const r = await api.post(`/admin/report-menus/restore/${h.id}`); onRestored(r.data); toast.success("Earlier menus restored."); load(); } catch (e) { toast.error(formatApiError(e)); }
  };
  return (
    <details className="rounded-lg border border-border bg-white" onToggle={(e) => e.target.open && !rows && load()} data-testid="rm-history">
      <summary className="cursor-pointer px-4 py-3 text-sm font-semibold flex items-center gap-2"><HistoryIcon className="h-4 w-4" /> Change history</summary>
      <div className="px-4 pb-4">
        {!rows ? <p className="text-sm text-muted-foreground">Loading…</p> : !rows.length ? <p className="text-sm text-muted-foreground" data-testid="rm-history-empty">No changes saved yet.</p> : (
          <ul className="divide-y divide-border text-sm" data-testid="rm-history-list">
            {rows.map((h, i) => (
              <li key={h.id} className="flex flex-wrap items-center justify-between gap-2 py-2" data-testid={`rm-history-${h.id}`}>
                <div>
                  <span className="font-medium">{h.saved_at.slice(0, 16).replace("T", " ")} UTC</span> · {h.saved_by || "admin"} · <span className="text-muted-foreground">{h.kind === "reset" ? "reset to seed" : h.kind === "restore" ? "restored an earlier version" : "saved"}{h.changed.length ? ` — changed: ${h.changed.join(", ")}` : ""}</span>
                  <span className="ml-2 text-xs text-muted-foreground">({h.counts.options} options · {h.counts.resources} resources · {h.counts.roster} roster)</span>
                </div>
                {i === 0 ? <span className="text-xs font-semibold text-emerald-700" data-testid="rm-history-current">Current</span> : <Button size="sm" variant="outline" onClick={() => restore(h)} data-testid={`rm-history-restore-${h.id}`}><RotateCcw className="h-3.5 w-3.5 mr-1" /> Restore</Button>}
              </li>
            ))}
          </ul>
        )}
      </div>
    </details>
  );
}

function Row({ item, fields, onChange, onRemove, testId, locked, verify }) {
  return (
    <div className="rounded-lg border border-border bg-white p-3 space-y-2" data-testid={testId}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-mono text-muted-foreground" data-testid={`${testId}-key`}>{item.key}</span>
        {!locked && <Button size="sm" variant="ghost" onClick={onRemove} aria-label="Remove" data-testid={`${testId}-remove`}><Trash2 className="h-4 w-4" /></Button>}
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        {fields.map(([k, l, type]) => <label key={k} className="text-xs font-medium">{l}<Input type={type || "text"} value={item[k] || ""} onChange={(e) => onChange({ ...item, [k]: e.target.value })} data-testid={`${testId}-${k}`} /></label>)}
      </div>
      {item.license_expires && <LicenceChip item={item} testId={testId} />}
      {verify && (
        <div className="flex flex-wrap items-center gap-4 text-sm">
          <label className="flex items-center gap-1.5"><input type="checkbox" checked={!!item.verified} onChange={(e) => onChange({ ...item, verified: e.target.checked })} data-testid={`${testId}-verified`} />Verified — appears in the builder and reports</label>
          <label className="text-xs font-medium flex items-center gap-2">Verified on<Input type="date" value={item.verified_on || ""} onChange={(e) => onChange({ ...item, verified_on: e.target.value })} className="w-40" data-testid={`${testId}-verified-on`} /></label>
        </div>
      )}
    </div>
  );
}

function Group({ title, hint, items, fields, setItems, prefix, add, lockedKeys = [], verify, rekey }) {
  // New rows take their key from the name as it is typed; saved rows keep their key.
  const upd = (i, v) => setItems(items.map((x, j) => (j === i ? (v._fresh && v.name ? { ...v, key: rekey(v.name, [x]) } : v) : x)));
  return (
    <section className="space-y-2" data-testid={`${prefix}-group`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2"><h3 className="font-semibold">{title}</h3><p className="text-xs text-muted-foreground">{hint}</p></div>
      {items.map((it, i) => <Row key={it.key} item={it} fields={fields} onChange={(v) => upd(i, v)} onRemove={() => setItems(items.filter((_, j) => j !== i))} testId={`${prefix}-${it.key}`} locked={lockedKeys.includes(it.key)} verify={verify} />)}
      <Button size="sm" variant="outline" onClick={() => setItems([...items, add()])} data-testid={`${prefix}-add`}><Plus className="h-4 w-4 mr-1" /> Add</Button>
    </section>
  );
}

// Admin: the menus every new Legal Lens Report draws from. Finalized reports keep the menus they were signed with.
export function AdminReportMenus() {
  const [m, setM] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = () => api.get("/admin/report-menus").then((r) => setM(r.data)).catch((e) => toast.error(formatApiError(e)));
  useEffect(() => { load(); }, []);
  if (!m) return <p className="text-sm text-muted-foreground" data-testid="report-menus-loading">Loading…</p>;
  const save = async () => {
    setBusy(true);
    try { const r = await api.put("/admin/report-menus", { options: m.options, resources: m.resources, roster: m.roster }); setM(r.data); toast.success("Report menus saved — new and draft reports use them now."); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  const reset = async () => {
    if (!window.confirm("Reset every menu to the package seed? Finalized reports are not affected.")) return;
    setBusy(true);
    try { const r = await api.post("/admin/report-menus/reset"); setM(r.data); toast.success("Menus reset to the package seed."); } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  const newKey = (name, exclude = []) => { let k = slug(name); const all = [...m.options, ...m.resources, ...m.roster].filter((x) => !exclude.includes(x)).map((x) => x.key); while (all.includes(k)) k = `${k}2`; return k; };
  return (
    <div className="space-y-6" data-testid="admin-report-menus">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-muted-foreground" data-testid="report-menus-status">{m.customized ? `Customized · last saved ${String(m.updated_at || "").slice(0, 10)} by ${m.updated_by || "admin"}` : "Package seed in use"}. Draft and new reports pick up changes immediately; signed reports keep the menus they were released with.</p>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={reset} disabled={busy} data-testid="rm-reset-btn"><RotateCcw className="h-4 w-4 mr-1" /> Reset to seed</Button>
          <Button size="sm" onClick={save} disabled={busy} data-testid="rm-save-btn"><Save className="h-4 w-4 mr-1" /> Save menus</Button>
        </div>
      </div>
      {(m.credential_alerts || []).length > 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm" role="alert" data-testid="rm-credential-alerts">
          <p className="font-semibold flex items-center gap-2"><ShieldAlert className="h-4 w-4" /> Roster licences to check</p>
          <ul className="mt-1 space-y-0.5">{m.credential_alerts.map((a) => <li key={a.key} data-testid={`rm-alert-${a.key}`}>{a.name}: {a.status === "expired" ? `expired ${a.license_expires} — hidden from reports` : `expires ${a.license_expires} (${a.days} days)`}{a.license_url && <> · <a href={a.license_url} target="_blank" rel="noopener noreferrer" className="underline">check licence</a></>}</li>)}</ul>
        </div>
      )}
      <Group title="Options for the parties and the Court" hint="Report page 2. The seven seeded options can be edited, not removed." items={m.options} fields={OPT_FIELDS} setItems={(v) => setM({ ...m, options: v })} prefix="rm-opt" lockedKeys={m.seeded_option_keys} rekey={newKey} add={() => ({ key: newKey(`option-${m.options.length + 1}`), name: "", short: "", what: "", _fresh: true })} />
      <Group title="Resource Directory" hint="Report page 3. Only verified entries with a verification date can be listed." items={m.resources} fields={RES_FIELDS} setItems={(v) => setM({ ...m, resources: v })} prefix="rm-res" verify rekey={newKey} add={() => ({ key: newKey(`resource-${m.resources.length + 1}`), name: "", forText: "", contact: "", verified: false, verified_on: "", _fresh: true })} />
      <Group title="Professional Roster" hint="Printed as 'Name · Role, credentials' with 'Relationship: disclosure'. Verified entries need a role and a disclosure." items={m.roster} fields={ROS_FIELDS} setItems={(v) => setM({ ...m, roster: v })} prefix="rm-ros" verify rekey={newKey} add={() => ({ key: newKey(`pro-${m.roster.length + 1}`), name: "", role: "", credentials: "", forText: "", contact: "", disclosure: "", license_url: "", license_expires: "", verified: false, verified_on: "", _fresh: true })} />
      <p className="text-xs text-muted-foreground">SA CoParents platform resources ({(m.platform || []).map((p) => p.name).join(", ")}) are fixed: free, optional, never required.</p>
      <History onRestored={setM} />
    </div>
  );
}
