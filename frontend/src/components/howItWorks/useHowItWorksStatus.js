import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "../../lib/api";

// Shared by the dashboard card and the watch page: the parent's How it works status, plus saving the Watched tick and
// where they stopped (on the account). Signed-out visitors get nothing saved.
export function useHowItWorksStatus() {
  const [s, setS] = useState(null);
  const signedIn = useRef(false);
  useEffect(() => {
    api
      .get("/how-it-works/me")
      .then((r) => {
        signedIn.current = true;
        setS(r.data);
      })
      .catch(() => setS(null));
  }, []);
  const saveSpot = useCallback((seconds) => {
    if (signedIn.current) api.post("/how-it-works/position", { seconds }).catch(() => {});
  }, []);
  const finished = useCallback(() => {
    if (!signedIn.current) return;
    saveSpot(0);
    api.post("/how-it-works/watched").then((r) => setS((p) => ({ ...p, watched_at: r.data.watched_at }))).catch(() => {});
  }, [saveSpot]);
  return { s, setS, finished, saveSpot };
}
