import { useState } from "react";

// A button that opens a short "why" box; the action only runs with a reason of 5+ characters.
export function ReasonAction({ label, confirmLabel, hint, testid, onConfirm }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const ok = reason.trim().length >= 5;
  const run = async () => {
    setBusy(true);
    const done = await onConfirm(reason.trim());
    setBusy(false);
    if (done) { setOpen(false); setReason(""); }
  };
  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)} data-testid={testid}
        className="min-h-[40px] rounded-full border border-[#3D1A78]/30 bg-white px-4 text-sm font-semibold text-[#3D1A78] hover:bg-[#F5EFFB]">
        {label}
      </button>
    );
  }
  return (
    <div className="mt-3 w-full space-y-2" data-testid={`${testid}-form`}>
      <label htmlFor={`${testid}-reason`} className="block text-xs font-semibold text-[#4B4567]">{hint}</label>
      <textarea id={`${testid}-reason`} rows={2} maxLength={500} value={reason} onChange={(e) => setReason(e.target.value)}
        data-testid={`${testid}-reason`} className="w-full rounded-xl border border-[#E5E0EE] p-2.5 text-sm" />
      <div className="flex gap-2">
        <button type="button" disabled={!ok || busy} onClick={run} data-testid={`${testid}-confirm`}
          className="min-h-[40px] rounded-full bg-[#3D1A78] px-4 text-sm font-semibold text-white disabled:opacity-40">
          {busy ? "Saving…" : confirmLabel}
        </button>
        <button type="button" onClick={() => { setOpen(false); setReason(""); }} data-testid={`${testid}-cancel`}
          className="min-h-[40px] px-3 text-sm font-semibold text-[#4B4567]">
          Cancel
        </button>
      </div>
    </div>
  );
}
