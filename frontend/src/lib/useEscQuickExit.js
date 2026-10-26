import { useEffect } from "react";

// Pressing Escape twice quickly (within 800 ms) runs Quick Exit.
export function useEscQuickExit(onExit) {
  useEffect(() => {
    let last = 0;
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      const now = Date.now();
      if (now - last < 800) onExit();
      last = now;
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onExit]);
}
