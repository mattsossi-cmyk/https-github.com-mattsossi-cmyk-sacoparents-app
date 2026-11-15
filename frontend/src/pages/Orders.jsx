import { useEffect, useMemo, useState } from "react";
import { Link, Navigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Gavel } from "lucide-react";
import api from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { BrandLogo } from "@/components/Brand";
import { OrderCard, STAGE_META } from "@/components/orders/OrderCard";

const FILTERS = ["new", "in_progress", "finished", "declined", "all"];

export default function Orders() {
  const { user } = useAuth();
  const [params] = useSearchParams();
  const [data, setData] = useState(null);
  const [filter, setFilter] = useState(params.get("stage") || "all");
  const load = (nextStage) => {
    if (typeof nextStage === "string") setFilter((f) => (f === "all" ? f : nextStage));
    return api.get("/professional/orders").then((r) => setData(r.data)).catch(() => setData({ items: [], counts: {} }));
  };
  useEffect(() => { load(); }, []);
  const items = useMemo(() => (data?.items || []).filter((o) => filter === "all" || o.stage === filter), [data, filter]);
  const focusCase = params.get("case");
  const focusOrder = params.get("order");
  useEffect(() => {
    if (!data || !window.location.hash.startsWith("#file-")) return;
    const t = setTimeout(() => document.getElementById(window.location.hash.slice(1))?.scrollIntoView({ behavior: "smooth", block: "start" }), 400);
    return () => clearTimeout(t);
  }, [data]);
  if (user && !["professional", "admin"].includes(user.role)) return <Navigate to="/dashboard" replace />;
  const c = data?.counts || {};

  return (
    <div className="min-h-screen bg-background" data-testid="orders-page">
      <header className="bg-white border-b border-border">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <Link to="/dashboard" className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground" data-testid="orders-back-link"><ArrowLeft className="h-4 w-4" /> Dashboard</Link>
          <BrandLogo size="text-xl" />
          <span className="text-sm text-muted-foreground hidden sm:inline">{user?.name}</span>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-accent flex items-center gap-1.5"><Gavel className="h-3.5 w-3.5" /> Court Orders</p>
        <h1 className="mt-1 text-2xl font-semibold sm:text-3xl" data-testid="orders-title">Court-ordered cases</h1>
        <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Every order a judge has sent you: what the court ordered, where it stands, and your private communication with each parent — all inside Align.</p>

        <div className="mt-6 flex flex-wrap gap-2" data-testid="orders-filters">
          {FILTERS.map((f) => {
            const n = f === "all" ? (data?.items || []).length : c[f] || 0;
            const active = filter === f;
            return (
              <button key={f} type="button" onClick={() => setFilter(f)} className={`rounded-full border px-4 py-2 text-sm font-medium transition-colors ${active ? "border-brand-purple bg-brand-purple text-white" : "border-border bg-white text-[#1F2A44] hover:border-brand-purple/60"}`} data-testid={`orders-filter-${f}`}>
                {f === "all" ? "All" : STAGE_META[f].label} <span className={`ml-1 rounded-full px-1.5 text-xs ${active ? "bg-white/20" : "bg-secondary"}`} data-testid={`orders-count-${f}`}>{n}</span>
              </button>
            );
          })}
          {c.unread_messages > 0 && <span className="ml-auto self-center rounded-full bg-brand-purple/10 px-3 py-1 text-xs font-semibold text-brand-purple" data-testid="orders-unread-total">{c.unread_messages} unread parent message{c.unread_messages === 1 ? "" : "s"}</span>}
        </div>

        {data === null ? (
          <p className="mt-6 text-sm text-muted-foreground" data-testid="orders-loading">Loading orders…</p>
        ) : items.length === 0 ? (
          <div className="mt-6 rounded-lg border border-dashed border-border bg-white p-8 text-center text-sm text-muted-foreground" data-testid="orders-empty">
            {filter === "all" ? "No court orders yet. When a judge sends you a case from the Judicial Portal, it appears here." : `No ${STAGE_META[filter]?.label.toLowerCase()} orders.`}
          </div>
        ) : (
          <ul className="mt-6 space-y-3" data-testid="orders-list">
            {items.map((o) => <OrderCard key={o.id} order={o} onChange={load} defaultOpen={o.id === focusOrder || o.case_id === focusCase || (items.length === 1 && o.stage === "new")} />)}
          </ul>
        )}
      </main>
    </div>
  );
}
