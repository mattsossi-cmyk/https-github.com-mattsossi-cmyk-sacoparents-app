import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Eye, EyeOff, MessageSquare, Send, ShieldAlert } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ReplyTemplates } from "@/components/orders/ReplyTemplates";

const when = (iso) => (iso ? iso.slice(0, 16).replace("T", " ") : "");
const URL_RE = /(https?:\/\/[^\s<>"']+)/g;
const linkify = (text) => (text || "").split(URL_RE).map((part, i) => (URL_RE.test(part) ? <a key={i} href={part} target="_blank" rel="noopener noreferrer" className="text-brand-purple underline break-all" data-testid="parent-msg-link">{part}</a> : part));

// One private thread: a parent and the assigned professional. `side` is who is looking ("professional" | "parent").
export function ParentThread({ caseId, thread, side, title, hint, messages, joined = true, disabled = false, onPosted, compact = false, parentName = "", professionalName = "", seen = null }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try {
      const { data } = await api.post(`/joint/reports/${caseId}/threads/${thread}/messages`, { text });
      setText(""); toast.success("Message sent"); onPosted?.(data);
    } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  const mine = side;
  return (
    <section className={`rounded-lg border border-border bg-white ${compact ? "p-4" : "p-5"}`} data-testid={`parent-thread-${thread}`}>
      <h3 className="text-sm font-semibold flex items-center gap-2"><MessageSquare className="h-4 w-4" /> {title}</h3>
      {hint && <p className="text-xs text-muted-foreground mt-0.5">{hint}</p>}
      {!joined && side === "professional" && <p className="mt-2 rounded-md bg-align-yellow/30 px-3 py-2 text-xs text-yellow-950" data-testid={`parent-thread-not-joined-${thread}`}>This parent has not opened their private link yet. Anything you write here is waiting for them the moment they join.</p>}
      {side === "professional" && joined && seen && seen.sent > 0 && (
        <p className="mt-2 text-xs" data-testid={`parent-thread-seen-${thread}`}>
          {seen.last_seen_at ? <span className="text-green-800"><Eye className="inline h-3.5 w-3.5 mr-1" />Parent opened your messages · {when(seen.last_seen_at)}{seen.unseen > 0 ? ` · ${seen.unseen} not yet seen` : ""}</span> : <span className="text-yellow-900"><EyeOff className="inline h-3.5 w-3.5 mr-1" />Parent has not opened your messages yet</span>}
        </p>
      )}
      <ul className={`mt-3 space-y-2 overflow-y-auto ${compact ? "max-h-56" : "max-h-80"}`} data-testid={`parent-thread-list-${thread}`}>
        {!messages ? <li className="text-sm text-muted-foreground">Loading…</li> : messages.length === 0 ? <li className="text-sm text-muted-foreground" data-testid={`parent-thread-empty-${thread}`}>No messages yet.</li> : messages.map((m) => (
          <li key={m.id} className={`rounded-md px-3 py-2 text-sm ${m.triage?.category === "urgent_safety" ? "border-l-4 border-red-600 " : ""}${m.new ? "ring-2 ring-brand-purple/40 " : ""}${m.from === mine ? "bg-brand-purple/10 ml-8" : "bg-muted/50 mr-8"}`} data-testid={`parent-msg-${m.id}`}>
            <p className="text-[11px] text-muted-foreground">
              <span className="font-semibold text-foreground">{m.from === "professional" ? "Professional" : "Parent"} · {m.from_name}</span> · {when(m.at)}
              {m.from === mine && <span className="ml-2" data-testid={`parent-msg-read-${m.id}`}>{m.read_at ? (side === "professional" ? "· seen by parent" : "· read by professional") : "· not yet seen"}</span>}
              {m.new && <span className="ml-2 inline-flex items-center rounded-full bg-brand-purple px-2 py-0.5 text-[10px] font-bold uppercase text-white" data-testid={`parent-msg-new-${m.id}`}>New</span>}
              {side === "professional" && m.triage?.category === "urgent_safety" && <span className="ml-2 inline-flex items-center gap-1 rounded-full bg-red-600 px-2 py-0.5 text-[10px] font-bold uppercase text-white" data-testid={`parent-msg-flag-${m.id}`}><ShieldAlert className="h-3 w-3" /> Safety wording · review</span>}
            </p>
            <p className="mt-0.5 whitespace-pre-wrap leading-relaxed">{linkify(m.text)}</p>
          </li>
        ))}
      </ul>
      {!disabled && (
        <div className="mt-3">
          {side === "professional" && <ReplyTemplates thread={thread} parentName={parentName} professionalName={professionalName} onPick={setText} />}
          <div className="flex items-end gap-2">
            <Textarea value={text} onChange={(e) => setText(e.target.value)} placeholder={side === "parent" ? "Write to your professional…" : "Write to this parent only…"} className="min-h-[56px]" data-testid={`parent-thread-input-${thread}`} />
            <Button onClick={send} disabled={busy || !text.trim()} className="bg-brand-purple hover:bg-brand-purple/90 text-white" data-testid={`parent-thread-send-${thread}`}><Send className="h-4 w-4 mr-1" /> Send</Button>
          </div>
        </div>
      )}
    </section>
  );
}

// Loads /threads for a case and renders the right view for the signed-in side.
export function CaseThreads({ caseId, compact = false, onLoaded, pollMs = 20000, professionalName = "" }) {
  const [data, setData] = useState(null);
  const load = () => api.get(`/joint/reports/${caseId}/threads`).then((r) => { setData(r.data); onLoaded?.(r.data); }).catch(() => setData({ side: "none" }));
  useEffect(() => {
    load();
    if (!pollMs) return undefined;
    const t = setInterval(() => { if (document.visibilityState === "visible") load(); }, pollMs);
    return () => clearInterval(t);
  }, [caseId]);
  if (!data) return <p className="text-sm text-muted-foreground" data-testid="case-threads-loading">Loading messages…</p>;
  if (data.side === "parent") {
    return (
      <ParentThread caseId={caseId} thread={data.thread} side="parent" title={`Messages with ${data.professional_name}`} compact={compact}
        hint="Private between you and your professional. The other parent never sees this thread, and nothing here is shared with the court." messages={data.messages}
        onPosted={(m) => setData((d) => ({ ...d, messages: [...d.messages, m] }))} />
    );
  }
  if (data.side !== "professional") return null;
  return (
    <div className="grid gap-4 lg:grid-cols-2" data-testid="case-threads">
      {["a", "b"].map((t) => {
        const th = data.threads[t];
        return (
          <ParentThread key={t} caseId={caseId} thread={t} side="professional" compact={compact} title={`Parent ${t.toUpperCase()}${th.parent_name ? ` · ${th.parent_name}` : ""}`}
            parentName={(th.parent_name || "").split(" ")[0]} professionalName={professionalName} seen={{ last_seen_at: th.last_seen_at, unseen: th.unseen, sent: th.messages.filter((m) => m.from === "professional").length }}
            hint="Private: only this parent and you. Safety wording is flagged for you, never shown to either parent." messages={th.messages} joined={th.joined}
            onPosted={(m) => setData((d) => ({ ...d, threads: { ...d.threads, [t]: { ...d.threads[t], unseen: (d.threads[t].unseen || 0) + 1, messages: [...d.threads[t].messages, m] } } }))} />
        );
      })}
    </div>
  );
}
