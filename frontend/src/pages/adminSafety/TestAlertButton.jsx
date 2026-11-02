import { useState } from "react";
import { toast } from "sonner";

import { api } from "../../lib/api";

// Sends a test alert to the signed-in reviewer's own inbox, to check alert emails arrive.
export function TestAlertButton() {
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/admin/safety/test-alert");
      toast.success(`Test alert sent to ${data.sent_to}. Check your inbox, and your spam folder too.`);
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Couldn't send the test alert. Please try again later.");
    }
    setBusy(false);
  };
  return (
    <button type="button" onClick={send} disabled={busy} data-testid="admin-safety-test-alert"
      className="mt-2 min-h-[40px] rounded-full border border-[#3D1A78]/30 bg-white px-4 text-sm font-semibold text-[#3D1A78] transition-colors hover:bg-[#F5EFFB] disabled:opacity-50">
      {busy ? "Sending…" : "Send me a test alert"}
    </button>
  );
}
