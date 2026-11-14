import { useEffect, useState } from "react";
import { Mail } from "lucide-react";
import { toast } from "sonner";
import api from "@/lib/api";
import { Button } from "@/components/ui/button";

const LABEL = { play: "Played", q25: "Reached 25%", q50: "Reached 50%", q75: "Reached 75%", complete: "Watched to the end" };
const PAGE = { landing: "Landing page", dashboard: "Dashboard", overview: "/overview page", "court-dashboard": "Judicial Portal (judge walkthrough)", "court-ordered": "/court-ordered (parents' explainer)", "parent-dashboard": "Parent dashboard (parents' explainer)", total: "All pages" };
const WINDOWS = [["last_7_days", "Last 7 days"], ["last_30_days", "Last 30 days"], ["all_time", "All time"]];

export const VideoStatsCard = () => {
  const [data, setData] = useState(null);
  const [window, setWindow] = useState("last_30_days");
  const [sending, setSending] = useState(false);
  useEffect(() => { api.get("/video-stats").then((r) => setData(r.data)).catch(() => setData({ error: true })); }, []);
  if (!data) return <p className="text-sm text-muted-foreground" data-testid="video-stats-loading">Loading…</p>;
  if (data.error) return <p className="text-sm text-muted-foreground" data-testid="video-stats-error">Watch counts are unavailable right now.</p>;
  const table = data[window];
  const rate = (p) => (table[p].play ? `${Math.round((table[p].complete / table[p].play) * 100)}%` : "—");
  const sendTest = async () => {
    setSending(true);
    try { await api.post("/video-stats/digest/send-test"); toast.success("Digest sent to your admin email."); } catch { toast.error("Could not send the digest right now."); }
    setSending(false);
  };
  return (
    <div className="rounded-lg border border-border bg-white p-5" data-testid="video-stats-card">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-semibold text-[#1F2A44]">Overview video — plays and completion</p>
          <p className="text-xs text-muted-foreground">Anonymous counters only: no user id, IP address, cookie or device details are stored.</p>
        </div>
        <div className="flex gap-1 text-xs" data-testid="video-stats-window">
          {WINDOWS.map(([k, l]) => (
            <button key={k} type="button" onClick={() => setWindow(k)} className={`rounded-full px-3 py-1 border ${window === k ? "bg-brand-purple text-white border-brand-purple" : "border-border text-muted-foreground"}`} data-testid={`video-stats-window-${k}`}>{l}</button>
          ))}
        </div>
      </div>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-sm" data-testid="video-stats-table">
          <thead><tr className="text-left text-xs uppercase tracking-wider text-muted-foreground"><th className="py-2 pr-3">Page</th>{data.events.map((e) => <th key={e} className="py-2 pr-3 text-right">{LABEL[e]}</th>)}<th className="py-2 text-right">Completion</th></tr></thead>
          <tbody>
            {["landing", "dashboard", "overview", "court-dashboard", "court-ordered", "parent-dashboard", "total"].map((p) => (
              <tr key={p} className={`border-t border-border ${p === "total" ? "font-semibold" : ""}`} data-testid={`video-stats-row-${p}`}>
                <td className="py-2 pr-3">{PAGE[p]}</td>
                {data.events.map((e) => <td key={e} className="py-2 pr-3 text-right tabular-nums">{table[p][e]}</td>)}
                <td className="py-2 text-right tabular-nums">{rate(p)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3" data-testid="video-share-row">
        <p className="text-xs text-muted-foreground" data-testid="video-share-counts">
          Share link visitors ({WINDOWS.find(([k]) => k === window)[1].toLowerCase()}): <strong className="text-[#1F2A44]">{table.share?.visitor ?? 0}</strong>
          <span className="ml-2">· link-preview fetches by social networks: {table.share?.preview_bot ?? 0}</span>
          <span className="ml-2">· bio link (/go) arrivals: <strong className="text-[#1F2A44]">{table.share?.bio_link ?? 0}</strong></span>
        </p>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2" data-testid="video-digest-row">
        <p className="text-xs text-muted-foreground" data-testid="video-digest-note">
          Administrators get these counts by email every Monday at 8 am Central.
          {data.digest_last_sent ? ` Last sent ${new Date(data.digest_last_sent).toLocaleDateString()}.` : " Not sent yet."}
        </p>
        <Button size="sm" variant="outline" onClick={sendTest} disabled={sending} className="gap-1.5" data-testid="video-digest-send-test-btn"><Mail className="h-4 w-4" /> {sending ? "Sending…" : "Email me this week's digest"}</Button>
      </div>
    </div>
  );
};
