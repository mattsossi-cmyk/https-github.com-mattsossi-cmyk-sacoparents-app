import { useEffect, useState } from "react";
import api from "@/lib/api";

const LABEL = { play: "Played", q25: "Reached 25%", q50: "Reached 50%", q75: "Reached 75%", complete: "Watched to the end" };
const PAGE = { landing: "Landing page", dashboard: "Dashboard", overview: "/overview page", total: "All pages" };

export const VideoStatsCard = () => {
  const [data, setData] = useState(null);
  const [window, setWindow] = useState("last_30_days");
  useEffect(() => { api.get("/video-stats").then((r) => setData(r.data)).catch(() => setData({ error: true })); }, []);
  if (!data) return <p className="text-sm text-muted-foreground" data-testid="video-stats-loading">Loading…</p>;
  if (data.error) return <p className="text-sm text-muted-foreground" data-testid="video-stats-error">Watch counts are unavailable right now.</p>;
  const table = data[window];
  const rate = (p) => (table[p].play ? `${Math.round((table[p].complete / table[p].play) * 100)}%` : "—");
  return (
    <div className="rounded-lg border border-border bg-white p-5" data-testid="video-stats-card">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-semibold text-[#1F2A44]">Overview video — plays and completion</p>
          <p className="text-xs text-muted-foreground">Anonymous counters only: no user id, IP address, cookie or device details are stored.</p>
        </div>
        <div className="flex gap-1 text-xs" data-testid="video-stats-window">
          {[["last_30_days", "Last 30 days"], ["all_time", "All time"]].map(([k, l]) => (
            <button key={k} type="button" onClick={() => setWindow(k)} className={`rounded-full px-3 py-1 border ${window === k ? "bg-brand-purple text-white border-brand-purple" : "border-border text-muted-foreground"}`} data-testid={`video-stats-window-${k}`}>{l}</button>
          ))}
        </div>
      </div>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-sm" data-testid="video-stats-table">
          <thead><tr className="text-left text-xs uppercase tracking-wider text-muted-foreground"><th className="py-2 pr-3">Page</th>{data.events.map((e) => <th key={e} className="py-2 pr-3 text-right">{LABEL[e]}</th>)}<th className="py-2 text-right">Completion</th></tr></thead>
          <tbody>
            {["landing", "dashboard", "overview", "total"].map((p) => (
              <tr key={p} className={`border-t border-border ${p === "total" ? "font-semibold" : ""}`} data-testid={`video-stats-row-${p}`}>
                <td className="py-2 pr-3">{PAGE[p]}</td>
                {data.events.map((e) => <td key={e} className="py-2 pr-3 text-right tabular-nums">{table[p][e]}</td>)}
                <td className="py-2 text-right tabular-nums">{rate(p)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
