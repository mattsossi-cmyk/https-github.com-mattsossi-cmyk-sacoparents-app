import { useEffect, useState } from "react";
import { Clock, FileText, Gavel, MessageSquare, PenLine, Users } from "lucide-react";
import api from "@/lib/api";

const ICON = { court: Gavel, order: FileText, parent: Users, signature: PenLine, message: MessageSquare, filing: FileText };
const TONE = { court: "bg-brand-purple text-white", order: "bg-align-blue/15 text-align-blue", parent: "bg-secondary text-[#1F2A44]", signature: "bg-align-green/20 text-green-900", message: "bg-amber-50 text-amber-900", filing: "bg-[#1F2A44] text-white" };

// One dated history for an order: referral → acceptance → links → parents → signatures → messages (who/when only) → filing.
export function OrderTimeline({ baseUrl, testId = "order-timeline", refreshKey }) {
  const [items, setItems] = useState(null);
  useEffect(() => { api.get(`${baseUrl}/timeline`).then((r) => setItems(r.data.items)).catch(() => setItems([])); }, [baseUrl, refreshKey]);
  return (
    <section className="rounded-lg border border-border bg-white p-5" data-testid={testId}>
      <h3 className="flex items-center gap-2 text-sm font-semibold"><Clock className="h-4 w-4" /> Order history</h3>
      <p className="mt-0.5 text-xs text-muted-foreground">Everything that has happened on this order, in time order. Messages show who and when — the text stays in the threads.</p>
      {items === null ? <p className="mt-3 text-sm text-muted-foreground">Loading…</p> : items.length === 0 ? <p className="mt-3 text-sm text-muted-foreground" data-testid={`${testId}-empty`}>Nothing yet.</p> : (
        <ol className="mt-3 space-y-0" data-testid={`${testId}-list`}>
          {items.map((it, i) => {
            const Icon = ICON[it.kind] || FileText;
            return (
              <li key={`${it.at}-${i}`} className="relative flex gap-3 pb-4 last:pb-0" data-testid={`${testId}-item-${i}`}>
                {i < items.length - 1 && <span className="absolute left-[13px] top-7 h-[calc(100%-1.25rem)] w-px bg-border" aria-hidden="true" />}
                <span className={`mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${TONE[it.kind] || TONE.order}`}><Icon className="h-3.5 w-3.5" /></span>
                <div className="min-w-0 text-sm">
                  <p className="leading-snug text-[#1F2A44]">{it.label}</p>
                  <p className="text-[11px] text-muted-foreground">{it.at?.slice(0, 16).replace("T", " ")} UTC</p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
