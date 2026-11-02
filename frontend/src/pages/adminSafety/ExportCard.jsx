import { useState } from "react";
import { toast } from "sonner";

import { api } from "../../lib/api";

// Support: download one verified parent's safety answers as a PDF to send them. The identity check is logged.
export function ExportCard() {
  const [email, setEmail] = useState("");
  const [verified, setVerified] = useState(false);
  const [how, setHow] = useState("");
  const [busy, setBusy] = useState(false);
  const ok = email.includes("@") && verified && how.trim().length >= 5;

  const run = async () => {
    setBusy(true);
    try {
      const r = await api.post("/admin/safety/export", { email: email.trim(), verified, how: how.trim() }, { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = Object.assign(document.createElement("a"), { href: url, download: "sacoparents-safety-answers.pdf" });
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Exported and logged.");
      setEmail(""); setVerified(false); setHow("");
    } catch (e) {
      const msg = e?.response?.data instanceof Blob ? JSON.parse(await e.response.data.text()).detail : null;
      toast.error(msg || "Couldn't export. Please try again.");
    }
    setBusy(false);
  };

  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="admin-safety-export">
      <h2 className="font-serif text-2xl text-[#1A1330]">Export a parent&rsquo;s safety answers</h2>
      <p className="mt-1 text-sm text-[#4B4567]">
        For a parent who asked support for a copy. Safety answers are never in &ldquo;Download my data&rdquo;. Only send the file to the parent, and only after you&rsquo;ve checked it&rsquo;s really them.
      </p>
      <div className="mt-4 space-y-3">
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Parent's account email"
          data-testid="admin-safety-export-email" className="min-h-[44px] w-full rounded-xl border border-[#E5E0EE] px-3 text-sm" />
        <label className="flex items-start gap-2 text-sm text-[#1A1330]">
          <input type="checkbox" checked={verified} onChange={(e) => setVerified(e.target.checked)} data-testid="admin-safety-export-verified" className="mt-1" />
          I&rsquo;ve checked this parent&rsquo;s identity.
        </label>
        <input value={how} onChange={(e) => setHow(e.target.value)} maxLength={300} placeholder="How did you check? (kept in the log)"
          data-testid="admin-safety-export-how" className="min-h-[44px] w-full rounded-xl border border-[#E5E0EE] px-3 text-sm" />
        <button type="button" disabled={!ok || busy} onClick={run} data-testid="admin-safety-export-download"
          className="min-h-[40px] rounded-full bg-[#3D1A78] px-4 text-sm font-semibold text-white disabled:opacity-40">
          {busy ? "Preparing…" : "Download PDF"}
        </button>
      </div>
    </section>
  );
}
