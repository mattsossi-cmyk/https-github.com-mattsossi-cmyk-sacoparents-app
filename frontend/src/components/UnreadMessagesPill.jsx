import { useEffect, useState } from "react";
import { MessageSquare } from "lucide-react";
import api from "@/lib/api";

// Header pill: unread messages on this case for the signed-in side (parent or professional). Does not mark anything read.
export function UnreadMessagesPill({ caseId, count, onCount, href = "#messages" }) {
  const [n, setN] = useState(count ?? null);
  useEffect(() => {
    if (count !== undefined) { setN(count); return undefined; }
    let alive = true;
    const load = () => api.get(`/joint/reports/${caseId}/threads/unread`).then((r) => { if (alive) { setN(r.data.unread); onCount?.(r.data.unread); } }).catch(() => {});
    load();
    const t = setInterval(() => { if (document.visibilityState === "visible") load(); }, 30000);
    return () => { alive = false; clearInterval(t); };
  }, [caseId, count]);
  if (!n) return null;
  return (
    <a href={href} className="inline-flex items-center gap-1.5 rounded-full bg-brand-purple px-3 py-1 text-xs font-bold text-white shadow-sm hover:bg-brand-purple/90" data-testid="unread-messages-pill" aria-label={`${n} new message${n === 1 ? "" : "s"}`}>
      <MessageSquare className="h-3.5 w-3.5" /> {n} new message{n === 1 ? "" : "s"}
    </a>
  );
}
