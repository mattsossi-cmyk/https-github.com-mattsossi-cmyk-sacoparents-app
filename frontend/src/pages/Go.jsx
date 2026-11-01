import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

const BACKEND = process.env.REACT_APP_BACKEND_URL;
let counted = false; // one arrival per page load (StrictMode re-runs effects in development)

// Short link for Instagram bios: counts an anonymous arrival ({kind, day} only) and opens the overview.
export default function Go() {
  const navigate = useNavigate();
  useEffect(() => {
    if (!counted) {
      counted = true;
      const body = JSON.stringify({ source: "go" });
      try {
        if (navigator.sendBeacon) navigator.sendBeacon(`${BACKEND}/api/video-stats/arrival`, new Blob([body], { type: "application/json" }));
        else fetch(`${BACKEND}/api/video-stats/arrival`, { method: "POST", headers: { "Content-Type": "application/json" }, body, keepalive: true });
      } catch { /* counting is best-effort */ }
    }
    navigate("/overview", { replace: true });
  }, [navigate]);
  return <p className="p-8 text-sm text-muted-foreground" data-testid="go-page">Opening the SA CoParents Align overview…</p>;
}
