import { useCallback, useEffect, useState } from "react";

import { useAuth } from "../context/AuthContext";
import { api } from "./api";

// The signed-in parent's own Foundation Statement label (mother | father | your), role and progress.
export function useFoundationStatus() {
  const { user } = useAuth();
  const [status, setStatus] = useState(null);

  useEffect(() => {
    if (!user) return setStatus(null);
    let live = true;
    api.get("/foundation-status/me").then(({ data }) => live && setStatus(data)).catch(() => live && setStatus(null));
    return () => {
      live = false;
    };
  }, [user]);

  const setRole = useCallback(async (role) => {
    const { data } = await api.put("/case-role/me", { role });
    setStatus(data);
    return data;
  }, []);

  return { signedIn: !!user, status, setRole };
}

export const STATEMENT_TITLE = { mother: "Mother\u2019s Foundation Statement", father: "Father\u2019s Foundation Statement", your: "Your Foundation Statement" };
export const STATEMENT_BUTTON = { not_started: "Start my Foundation Statement", started: "Continue my Foundation Statement", finished: "View my Foundation Statement" };
