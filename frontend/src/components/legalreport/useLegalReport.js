import { useCallback, useEffect, useState } from "react";
import api from "@/lib/api";

export const REPORT_NAME = "Legal Lens Report";
export const LABEL = { a: "Parent A", b: "Parent B" };

export function fmt(iso) {
  if (!iso) return "";
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(iso));
  const d = m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : new Date(iso);
  if (isNaN(d)) return String(iso);
  return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

export const Or = ({ v, ph = "Not filled in" }) => (v ? <>{v}</> : <span className="placeholder">{ph}</span>);

export function useLegalReport(rid) {
  const [view, setView] = useState(null);
  const [err, setErr] = useState(null);
  const [ui, setUi] = useState({ flash: "", ok: "" });
  const load = useCallback(() => api.get(`/cases/${rid}/legal-report`).then((r) => setView(r.data)).catch((e) => setErr(e?.response?.data?.detail || "Report not found")), [rid]);
  useEffect(() => { load(); }, [load]);
  const send = useCallback(async (action, okMsg) => {
    try {
      const r = await api.post(`/cases/${rid}/legal-report/action`, action);
      setView(r.data);
      setUi({ flash: "", ok: okMsg || "Saved." });
      return r.data;
    } catch (e) {
      setUi({ flash: e?.response?.data?.detail || "That couldn't be saved. Please try again.", ok: "" });
      return null;
    }
  }, [rid]);
  return { view, err, ui, setUi, send, reload: load };
}
