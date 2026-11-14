import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Gavel, MessageSquare } from "lucide-react";
import api from "@/lib/api";
import { STAGE_META } from "@/components/orders/OrderCard";

// Dashboard entry point to /orders: counts per stage + unread parent messages.
export function OrdersSummaryCard() {
  const [counts, setCounts] = useState(null);
  useEffect(() => { api.get("/professional/orders").then((r) => setCounts(r.data.counts)).catch(() => setCounts({})); }, []);
  const c = counts || {};
  return (
    <section id="court-referrals" className="mb-6 scroll-mt-6 rounded-lg border border-border bg-white p-6" data-testid="orders-summary-card">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 className="text-lg font-semibold flex items-center gap-2"><Gavel className="h-4 w-4" /> Court Orders {c.new > 0 && <span className="rounded-full bg-align-yellow px-2 py-0.5 text-xs font-bold text-yellow-950" data-testid="court-referrals-pending-count">{c.new} new</span>}</h2>
          <p className="mt-1 text-sm text-muted-foreground">Cases a judge has ordered to you — what was ordered, status to finished, and your private communication with each parent.</p>
          <div className="mt-3 flex flex-wrap gap-2 text-xs">
            {["new", "in_progress", "finished"].map((s) => (
              <Link key={s} to={`/orders?stage=${s}`} className={`rounded-full px-3 py-1 font-semibold ${STAGE_META[s].cls}`} data-testid={`orders-summary-${s}`}>{counts === null ? "…" : c[s] || 0} {STAGE_META[s].label.toLowerCase()}</Link>
            ))}
            {c.unread_messages > 0 && <Link to="/orders" className="inline-flex items-center gap-1 rounded-full bg-brand-purple px-3 py-1 font-semibold text-white" data-testid="orders-summary-unread"><MessageSquare className="h-3 w-3" /> {c.unread_messages} unread parent message{c.unread_messages === 1 ? "" : "s"}</Link>}
          </div>
        </div>
        <Link to="/orders" className="inline-flex items-center gap-1.5 rounded-md bg-brand-purple px-4 py-2 text-sm font-semibold text-white hover:bg-brand-purple/90" data-testid="orders-open-btn">Open Court Orders <ArrowRight className="h-4 w-4" /></Link>
      </div>
    </section>
  );
}
