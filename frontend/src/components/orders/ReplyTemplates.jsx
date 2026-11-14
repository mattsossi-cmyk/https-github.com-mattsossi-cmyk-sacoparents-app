import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Pencil, Zap } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

let cache = null; // one fetch per page load; shared by every thread on the page
const fetchTemplates = () => (cache ||= api.get("/me/reply-templates").then((r) => r.data.templates).catch(() => { cache = null; return []; }));
const fill = (text, vars) => text.replace(/\{parent\}/g, vars.parent || "there").replace(/\{professional\}/g, vars.professional || "your professional");

// Three one-tap replies for the professional. Tap = fills the message box (still editable before sending); Edit = save your own wording.
export function ReplyTemplates({ parentName, professionalName, onPick, thread }) {
  const [templates, setTemplates] = useState(null);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState({});
  const [saving, setSaving] = useState(false);
  useEffect(() => { fetchTemplates().then(setTemplates); }, []);
  if (!templates) return null;
  const save = async () => {
    setSaving(true);
    try {
      const body = Object.fromEntries(templates.map((t) => [t.key, draft[t.key] ?? t.text]));
      const { data } = await api.put("/me/reply-templates", body);
      cache = Promise.resolve(data.templates); setTemplates(data.templates); setEditing(false); toast.success("Saved replies updated");
    } catch (e) { toast.error(formatApiError(e)); } finally { setSaving(false); }
  };
  return (
    <div className="mb-2" data-testid={`reply-templates-${thread}`}>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground"><Zap className="h-3 w-3" /> One tap</span>
        {templates.map((t) => (
          <button key={t.key} type="button" onClick={() => onPick(fill(t.text, { parent: parentName, professional: professionalName }))} className="rounded-full border border-brand-purple/30 bg-brand-purple/5 px-3 py-1 text-xs font-medium text-brand-purple hover:bg-brand-purple/10" data-testid={`reply-template-${thread}-${t.key}`}>{t.label}</button>
        ))}
        <button type="button" onClick={() => { setDraft(Object.fromEntries(templates.map((t) => [t.key, t.text]))); setEditing((v) => !v); }} className="ml-auto inline-flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground" data-testid={`reply-templates-edit-${thread}`}><Pencil className="h-3 w-3" /> {editing ? "Close" : "Edit replies"}</button>
      </div>
      {editing && (
        <div className="mt-2 space-y-2 rounded-md border border-border bg-secondary/30 p-3" data-testid={`reply-templates-editor-${thread}`}>
          <p className="text-[11px] text-muted-foreground">Use {"{parent}"} and {"{professional}"} — they are filled in when you tap. Leave a reply blank to restore the default.</p>
          {templates.map((t) => (
            <label key={t.key} className="block text-xs font-semibold">{t.label}
              <Textarea value={draft[t.key] ?? ""} onChange={(e) => setDraft((d) => ({ ...d, [t.key]: e.target.value }))} className="mt-1 min-h-[64px] text-sm font-normal" data-testid={`reply-template-input-${thread}-${t.key}`} />
            </label>
          ))}
          <Button size="sm" onClick={save} disabled={saving} data-testid={`reply-templates-save-${thread}`}>{saving ? "Saving…" : "Save replies"}</Button>
        </div>
      )}
    </div>
  );
}
