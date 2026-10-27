import { useCallback, useEffect, useState } from "react";

import { api } from "./api";
import { EMPTY } from "./parentStatement";

const same = (a, b) => Object.keys(EMPTY).every((k) => (a?.[k] || "") === (b?.[k] || ""));

// The parent's saved statement card: loaded once, written only when they tap Save.
export function useSavedCard(setValues) {
  const [saved, setSaved] = useState(null);

  useEffect(() => {
    let live = true;
    api
      .get("/foundation-card/me")
      .then(({ data }) => {
        if (!live) return;
        setSaved(data);
        if (data.saved_at) setValues({ ...EMPTY, ...data.values });
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, [setValues]);

  const save = useCallback(async (values) => {
    const { data } = await api.put("/foundation-card/me", { values });
    setSaved(data);
    return data;
  }, []);

  const remove = useCallback(async () => {
    await api.delete("/foundation-card/me");
    setSaved({ values: EMPTY, saved_at: null, finished_at: null });
  }, []);

  const hasSaved = !!saved?.saved_at;
  const isSaved = (values) => hasSaved && same(values, saved.values);
  return { saved, hasSaved, save, remove, isSaved };
}
