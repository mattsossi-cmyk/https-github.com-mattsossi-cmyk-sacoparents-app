import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Copy, Pencil, PlayCircle, Zap } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export const PARENT_VIDEO_URL = `${window.location.origin}/court-ordered`;
let cache = null; // one fetch per page load; shared by every thread on the page
const fetchTemplates = () => (cache ||= api.get("/me/reply-templates").then((r) => r.data.templates).catch(() => { cache = null; return []; }));
const fill = (text, vars) => text.replace(/\{parent\}/g, vars.parent || "there").replace(/\{professional\}/g, vars.professional || "your professional").replace(/\{video\}/g, PARENT_VIDEO_URL);

// Three one-tap replies for the professional. Tap = fills the message box (still editable before sending); Edit = save your own wording.
// {parent}, {professional} and {video} (link to the parents' court-order video) are filled in on tap.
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
        <button type="button" onClick={() => onPick(`Hello ${parentName || "there"}, this short video (4 min 20 s) explains the Six Step Path - what happens next on a court-ordered case: ${PARENT_VIDEO_URL}`)} className="inline-flex items-center gap-1 rounded-full border border-accent/40 bg-accent/5 px-3 py-1 text-xs font-medium text-accent hover:bg-accent/10" data-testid={`reply-template-${thread}-video`}><PlayCircle className="h-3 w-3" /> Video link</button>
        <button type="button" onClick={() => navigator.clipboard?.writeText(PARENT_VIDEO_URL).then(() => toast.success("Video link copied")).catch(() => toast.error("Could not copy — the link is " + PARENT_VIDEO_URL))} className="inline-flex items-center gap-1 text-[11px] text-muted-foreground hover:text-foreground" aria-label="Copy the parent video link" data-testid={`reply-video-copy-${thread}`}><Copy className="h-3 w-3" /> Copy link</button>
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
