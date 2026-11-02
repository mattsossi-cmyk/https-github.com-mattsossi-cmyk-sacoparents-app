import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../../lib/api";

// Admin dashboard: how many amber safety reviews are waiting. Count only; hidden for anyone who isn't a named reviewer.
export function SafetyWaitingPill() {
  const [count, setCount] = useState(null);
  useEffect(() => {
    api.get("/admin/safety/waiting").then(({ data }) => setCount(data.amber_waiting)).catch(() => setCount(null));
  }, []);
  if (count === null) return null;
  return (
    <Link
      to="/admin/safety"
      data-testid="admin-safety-waiting"
      className={`mt-4 ml-2 inline-flex min-h-6 items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors ${count ? "border-[#8A4B00]/40 bg-[#FFF4E5] text-[#8A4B00] hover:bg-[#FFE9CC]" : "border-[#3D1A78]/25 bg-white text-[#3D1A78] hover:bg-[#F5EFFB]"}`}
    >
      Amber reviews waiting: <span data-testid="admin-safety-waiting-count">{count}</span>
    </Link>
  );
}
