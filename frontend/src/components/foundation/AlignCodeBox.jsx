import React, { useState } from "react";

import { api } from "../../lib/api";

// The parent's own Align invitation code: saved to their account, never shown back.
export function AlignCodeBox({ hasToken, onChange, prefix = "" }) {
  const t = (name) => (prefix ? `${prefix}-${name}` : name);
  const [code, setCode] = useState("");
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      await api.put("/foundation-share/align/token", { token: code.trim() });
      setCode("");
      setEditing(false);
      onChange(true);
    } catch (ex) {
      setErr(ex?.response?.data?.detail || "Couldn't save that code. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  if (hasToken && !editing) {
    return (
      <p data-testid={t("foundation-align-code-saved")} className="text-[0.6875rem] text-slate-600">
        <i className="fa-solid fa-lock mr-1"></i> Your Align invitation code is saved.{" "}
        <button type="button" onClick={() => setEditing(true)} data-testid={t("foundation-align-code-change")} className="font-bold text-purple-800 underline">
          Change
        </button>
      </p>
    );
  }
  return (
    <form onSubmit={save} data-testid={t("foundation-align-code-form")} className="space-y-1.5">
      <label htmlFor={t("align-code")} className="block text-[0.6875rem] font-bold text-slate-700">
        Your Align invitation code
      </label>
      <p className="text-[0.6875rem] text-slate-600 leading-snug">It&rsquo;s in the invitation SA CoParents Align sent you. It tells Align this statement is yours.</p>
      <div className="flex gap-2">
        <input
          id={t("align-code")}
          value={code}
          onChange={(e) => setCode(e.target.value)}
          maxLength={200}
          autoComplete="off"
          spellCheck={false}
          data-testid={t("foundation-align-code-input")}
          className="flex-1 min-w-0 rounded-lg border border-purple-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-purple-400"
        />
        <button type="submit" disabled={busy || code.trim().length < 6} data-testid={t("foundation-align-code-save")} className="shrink-0 px-4 rounded-lg bg-purple-700 text-white text-xs font-bold disabled:opacity-50">
          Save
        </button>
      </div>
      {err && <p role="alert" data-testid={t("foundation-align-code-error")} className="text-[0.6875rem] text-rose-700">{err}</p>}
    </form>
  );
}
