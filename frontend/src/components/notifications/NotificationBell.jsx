import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Bell } from "lucide-react";

import { Popover, PopoverContent, PopoverTrigger } from "../ui/popover";
import { api } from "../../lib/api";

const POLL_MS = 60000;

// In-app notifications only (no email or push): the parent's own updates, e.g. about the Co-Parenting Agreement.
export function NotificationBell() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(false);
  const load = useCallback(() => api.get("/notifications/me").then(({ data: d }) => setData(d)).catch(() => setData(null)), []);
  useEffect(() => {
    load();
    const t = setInterval(load, POLL_MS);
    return () => clearInterval(t);
  }, [load]);
  if (!data) return null;

  const onOpenChange = (o) => {
    setOpen(o);
    if (o && data.unread) api.post("/notifications/me/read").then(() => setData((d) => ({ ...d, unread: 0 }))).catch(() => {});
  };
  const go = (link) => {
    setOpen(false);
    if (link) navigate(link);
  };
  return (
    <Popover open={open} onOpenChange={onOpenChange}>
      <PopoverTrigger asChild>
        <button
          type="button"
          aria-label={data.unread ? `Notifications, ${data.unread} new` : "Notifications"}
          data-testid="notifications-bell"
          className="relative inline-flex h-9 w-9 items-center justify-center rounded-full border border-purple-200 bg-white text-[#3D1A78] transition-colors hover:bg-purple-50"
        >
          <Bell size={17} aria-hidden="true" />
          {data.unread > 0 && (
            <span data-testid="notifications-unread" className="absolute -right-1 -top-1 min-w-[18px] rounded-full bg-rose-600 px-1 text-center text-[11px] font-bold leading-[18px] text-white">
              {data.unread}
            </span>
          )}
        </button>
      </PopoverTrigger>
      <PopoverContent align="end" className="w-80 p-0" data-testid="notifications-panel">
        <p className="border-b border-[#F0EDF6] px-4 py-2.5 text-sm font-extrabold text-[#1A1330]">Updates</p>
        {data.items.length ? (
          <ul className="max-h-80 overflow-y-auto">
            {data.items.map((n) => (
              <li key={n.id}>
                <button type="button" onClick={() => go(n.link)} data-testid={`notification-${n.id}`} className="w-full px-4 py-3 text-left transition-colors hover:bg-purple-50">
                  <span className={`block text-sm ${n.read ? "text-[#4B4567]" : "font-semibold text-[#1A1330]"}`}>{n.message}</span>
                  <span className="mt-0.5 block text-xs text-[#6E6787]">{new Date(n.created_at).toLocaleString()}</span>
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="px-4 py-4 text-sm text-[#6E6787]" data-testid="notifications-empty">No updates yet.</p>
        )}
      </PopoverContent>
    </Popover>
  );
}
