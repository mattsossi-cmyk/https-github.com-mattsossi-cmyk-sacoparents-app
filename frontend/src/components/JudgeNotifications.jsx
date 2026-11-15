import { useCallback, useEffect, useRef, useState } from "react";
import { Bell, FileCheck2, X } from "lucide-react";
import api from "@/lib/api";

// Live judge notifications: polled every 30 s and on window focus, shared by the header bell and the dashboard strip.
export function useJudgeNotifications(enabled = true, intervalMs = 30000) {
  const [data, setData] = useState(null);
  const load = useCallback(() => api.get("/court-dashboard/notifications").then((r) => setData(r.data)).catch(() => setData((d) => d || { items: [], unread: 0 })), []);
  useEffect(() => {
    if (!enabled) return undefined;
    load();
    const t = setInterval(load, intervalMs);
    const onFocus = () => { if (document.visibilityState === "visible") load(); };
    window.addEventListener("focus", onFocus);
    document.addEventListener("visibilitychange", onFocus);
    return () => { clearInterval(t); window.removeEventListener("focus", onFocus); document.removeEventListener("visibilitychange", onFocus); };
  }, [enabled, intervalMs, load]);
  const markRead = async (n) => { await api.post(`/court-dashboard/notifications/${n.id}/read`).catch(() => {}); load(); };
  return { data, items: data?.items || [], unread: (data?.items || []).filter((i) => !i.read_at), reload: load, markRead };
}

const when = (iso) => (iso ? `${iso.slice(0, 16).replace("T", " ")} UTC` : "");

// Header bell with a live unread count and a dropdown of recent notifications.
export function JudgeBell({ notifications, onOpenCase }) {
  const { items, unread, markRead } = notifications;
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const onDoc = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDoc); document.removeEventListener("keydown", onKey); };
  }, [open]);
  return (
    <div className="relative" ref={ref} data-testid="judge-bell">
      <button type="button" onClick={() => setOpen((v) => !v)} className="relative inline-flex h-9 w-9 items-center justify-center rounded-full border border-border bg-white text-[#1F2A44] hover:bg-secondary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-purple"
        aria-label={`Notifications${unread.length ? `, ${unread.length} unread` : ""}`} aria-expanded={open} data-testid="judge-bell-btn">
        <Bell className="h-4 w-4" />
        {unread.length > 0 && <span className="absolute -right-1 -top-1 inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-[11px] font-bold text-white" data-testid="judge-bell-count">{unread.length > 9 ? "9+" : unread.length}</span>}
      </button>
      {open && (
        <div className="fixed inset-x-2 top-16 z-40 rounded-lg border border-border bg-white p-2 shadow-xl sm:absolute sm:inset-x-auto sm:right-0 sm:top-auto sm:mt-2 sm:w-[22rem]" data-testid="judge-bell-menu">
          <p className="px-2 py-1 text-xs font-bold uppercase tracking-widest text-brand-purple">Notifications</p>
          {items.length === 0 ? <p className="px-2 py-3 text-sm text-muted-foreground" data-testid="judge-bell-empty">Nothing yet. New filings from your professionals appear here.</p> : (
            <ul className="max-h-80 divide-y divide-border overflow-y-auto">
              {items.slice(0, 20).map((n) => (
                <li key={n.id} className={`flex items-start gap-2 px-2 py-2 text-sm ${n.read_at ? "opacity-70" : ""}`} data-testid={`judge-bell-item-${n.id}`}>
                  <FileCheck2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-purple" />
                  <div className="min-w-0 flex-1">
                    <p className="leading-snug">{n.text}</p>
                    <p className="text-[11px] text-muted-foreground">{when(n.at)}{n.read_at ? " · read" : ""}</p>
                    {n.ref_id ? <button type="button" onClick={() => { onOpenCase?.(n.ref_id); if (!n.read_at) markRead(n); setOpen(false); }} className="mt-1 text-xs font-semibold text-brand-purple underline" data-testid={`judge-bell-open-${n.id}`}>Open case</button>
                      : n.kind === "weekly_digest" && <button type="button" onClick={() => { if (!n.read_at) markRead(n); setOpen(false); setTimeout(() => { const el = document.querySelector('[data-testid="judge-digest"]'); el?.setAttribute("open", ""); el?.scrollIntoView({ behavior: "smooth", block: "start" }); }, 350); }} className="mt-1 text-xs font-semibold text-brand-purple underline" data-testid={`judge-bell-digest-${n.id}`}>View digest</button>}
                  </div>
                  {!n.read_at && <button type="button" onClick={() => markRead(n)} className="rounded p-1 text-muted-foreground hover:bg-secondary" aria-label="Mark as read" data-testid={`judge-bell-read-${n.id}`}><X className="h-3.5 w-3.5" /></button>}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

// Unread filings strip at the top of the dashboard (no email is sent for filings).
export function JudgeNotifications({ notifications, onOpenCase }) {
  const { data, unread, markRead } = notifications;
  if (!data || unread.length === 0) return null;
  return (
    <section className="mb-6 rounded-lg border border-brand-purple/30 bg-brand-purple/5 p-4" data-testid="judge-notifications">
      <h2 className="flex items-center gap-2 text-sm font-semibold"><Bell className="h-4 w-4 text-brand-purple" /> New in your portal <span className="rounded-full bg-brand-purple px-2 py-0.5 text-[11px] font-bold text-white" data-testid="judge-notifications-count">{unread.length}</span></h2>
      <ul className="mt-2 space-y-2">
        {unread.map((n) => (
          <li key={n.id} className="flex flex-wrap items-start gap-2 rounded-md bg-white px-3 py-2 text-sm" data-testid={`judge-notification-${n.id}`}>
            <FileCheck2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-purple" />
            <div className="min-w-0 flex-1">
              <p>{n.text}</p>
              <p className="text-[11px] text-muted-foreground">{when(n.at)}</p>
            </div>
            {n.ref_id ? <button type="button" onClick={() => { onOpenCase?.(n.ref_id); markRead(n); }} className="text-xs font-semibold text-brand-purple underline" data-testid={`judge-notification-open-${n.id}`}>Open case</button>
              : n.kind === "weekly_digest" && <a href="#judge-digest" onClick={() => { markRead(n); document.querySelector('[data-testid="judge-digest"]')?.setAttribute("open", ""); }} className="text-xs font-semibold text-brand-purple underline" data-testid={`judge-notification-digest-${n.id}`}>View digest</a>}
            <button type="button" onClick={() => markRead(n)} className="rounded p-1 text-muted-foreground hover:bg-secondary" aria-label="Mark as read" data-testid={`judge-notification-dismiss-${n.id}`}><X className="h-4 w-4" /></button>
          </li>
        ))}
      </ul>
    </section>
  );
}
