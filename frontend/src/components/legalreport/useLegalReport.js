import { useCallback, useEffect, useRef, useState } from "react";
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

export const words = (t) => (String(t || "").trim().match(/\S+/g) || []).length;

export function useLegalReport(rid) {
  const [view, setView] = useState(null);
  const [err, setErr] = useState(null);
  const [ui, setUi] = useState({ flash: "", ok: "" });
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get(`/cases/${rid}/legal-report`).then((r) => setView(r.data)).catch((e) => setErr(e?.response?.data?.detail || "Report not found")), [rid]);
  useEffect(() => { load(); }, [load]);
  const send = useCallback(async (action, okMsg) => {
    setBusy(true);
    try {
      const r = await api.post(`/cases/${rid}/legal-report/action`, action);
      setView(r.data);
      setUi({ flash: "", ok: okMsg === undefined ? "Saved." : okMsg });
      return r.data;
    } catch (e) {
      setUi({ flash: e?.response?.data?.detail || "That couldn't be saved. Please try again.", ok: "" });
      return null;
    } finally {
      setBusy(false);
    }
  }, [rid]);
  return { view, err, ui, setUi, send, busy, reload: load };
}

// Local text state that saves after a pause (and on blur) so the preview refreshes without a request per keystroke.
export function useDraftText(value, save, delay = 800) {
  const [v, setV] = useState(value || "");
  const timer = useRef(null);
  const last = useRef(value || "");
  useEffect(() => { if ((value || "") !== last.current) { setV(value || ""); last.current = value || ""; } }, [value]);
  const commit = useCallback((next) => { if (next !== last.current) { last.current = next; save(next); } }, [save]);
  const onChange = (e) => {
    const next = e.target.value;
    setV(next);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => commit(next), delay);
  };
  const onBlur = () => { clearTimeout(timer.current); commit(v); };
  useEffect(() => () => clearTimeout(timer.current), []);
  return { value: v, onChange, onBlur };
}

export function Counter({ n, max, label }) {
  return <div className={`wc ${n > max ? "bad" : ""}`} data-testid={label ? `lr-wc-${label}` : undefined}>{n} / {max} words</div>;
}
