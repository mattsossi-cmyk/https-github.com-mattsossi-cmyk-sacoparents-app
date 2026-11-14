import { useEffect, useState } from "react";
import { Bell, FileCheck2, X } from "lucide-react";
import api from "@/lib/api";

// In-portal notifications for the judge (no email): e.g. "the professional filed the final report".
export function JudgeNotifications({ onOpenCase }) {
  const [data, setData] = useState(null);
  const load = () => api.get("/court-dashboard/notifications").then((r) => setData(r.data)).catch(() => setData({ items: [], unread: 0 }));
  useEffect(() => { load(); }, []);
  const unread = (data?.items || []).filter((i) => !i.read_at);
  if (!data || unread.length === 0) return null;
  const dismiss = async (n) => { await api.post(`/court-dashboard/notifications/${n.id}/read`).catch(() => {}); load(); };
  return (
    <section className="mb-6 rounded-lg border border-brand-purple/30 bg-brand-purple/5 p-4" data-testid="judge-notifications">
      <h2 className="flex items-center gap-2 text-sm font-semibold"><Bell className="h-4 w-4 text-brand-purple" /> New in your portal <span className="rounded-full bg-brand-purple px-2 py-0.5 text-[11px] font-bold text-white" data-testid="judge-notifications-count">{unread.length}</span></h2>
      <ul className="mt-2 space-y-2">
        {unread.map((n) => (
          <li key={n.id} className="flex flex-wrap items-start gap-2 rounded-md bg-white px-3 py-2 text-sm" data-testid={`judge-notification-${n.id}`}>
            <FileCheck2 className="mt-0.5 h-4 w-4 shrink-0 text-brand-purple" />
            <div className="min-w-0 flex-1">
              <p>{n.text}</p>
              <p className="text-[11px] text-muted-foreground">{n.at?.slice(0, 16).replace("T", " ")} UTC</p>
            </div>
            {n.ref_id && <button type="button" onClick={() => { onOpenCase?.(n.ref_id); dismiss(n); }} className="text-xs font-semibold text-brand-purple underline" data-testid={`judge-notification-open-${n.id}`}>Open case</button>}
            <button type="button" onClick={() => dismiss(n)} className="rounded p-1 text-muted-foreground hover:bg-secondary" aria-label="Mark as read" data-testid={`judge-notification-dismiss-${n.id}`}><X className="h-4 w-4" /></button>
          </li>
        ))}
      </ul>
    </section>
  );
}
