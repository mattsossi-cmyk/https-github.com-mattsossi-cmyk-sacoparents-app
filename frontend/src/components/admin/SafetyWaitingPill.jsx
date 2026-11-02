import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../../lib/api";

// Admin dashboard: how many amber safety reviews are waiting, with a gentle warning for any past 24 hours.
// Counts only; hidden for anyone who isn't a named reviewer.
export function SafetyWaitingPill() {
  const [data, setData] = useState(null);
  useEffect(() => {
    api.get("/admin/safety/waiting").then(({ data: d }) => setData(d)).catch(() => setData(null));
  }, []);
  if (!data) return null;
  const { amber_waiting: count, over_24h: late } = data;
  return (
    <Link
      to="/admin/safety"
      data-testid="admin-safety-waiting"
      className={`inline-flex min-h-6 flex-wrap items-center gap-x-2 gap-y-0.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors ${count ? "border-[#8A4B00]/40 bg-[#FFF4E5] text-[#8A4B00] hover:bg-[#FFE9CC]" : "border-[#3D1A78]/25 bg-white text-[#3D1A78] hover:bg-[#F5EFFB]"}`}
    >
      <span>Amber reviews waiting: <span data-testid="admin-safety-waiting-count">{count}</span></span>
      {late > 0 && (
        <span className="rounded-full bg-[#FBE3BF] px-2 font-bold" data-testid="admin-safety-waiting-overdue">
          {late} over 24 hours
        </span>
      )}
    </Link>
  );
}
