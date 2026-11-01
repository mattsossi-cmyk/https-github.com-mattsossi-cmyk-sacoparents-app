import { useState } from "react";
import { ArrowDown } from "lucide-react";

const KEY = "sacp_demo_tour_played";

// Demo visitors: a nudge toward the tour, shown until they first press play (remembered on this device).
export function useDemoTourNudge(demo) {
  const [played, setPlayed] = useState(() => localStorage.getItem(KEY) === "1");
  const started = () => {
    if (!demo || played) return;
    localStorage.setItem(KEY, "1");
    setPlayed(true);
  };
  return { show: demo && !played, started };
}

export function DemoTourNudge() {
  return (
    <p
      data-testid="pd-how-it-works-demo-nudge"
      className="mb-2 inline-flex items-center gap-1.5 rounded-full bg-[#FFF1CC] px-3 py-1.5 text-xs font-bold text-[#6B4200]"
    >
      <ArrowDown size={14} aria-hidden="true" className="animate-bounce" /> New here? Start with the 4-minute tour
    </p>
  );
}
