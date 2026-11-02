import { ShieldAlert } from "lucide-react";
import { toast } from "sonner";

import AppShell from "../../components/AppShell";
import { AdminGate, useAdminGet } from "../../components/AdminGate";
import { api } from "../../lib/api";
import { ExportCard } from "./ExportCard";
import { ReviewsCard, SettingsCard } from "./ReviewCards";
import { DecidedReviewsCard } from "./ReviewHistory";
import { ActionLog, FlagsCard, HoldsCard } from "./SafetyCards";

// /admin/safety: review amber/red safety checks, clear Safety Holds, lift flags and set the Self Journey switches.
// Every decision needs a note or reason, and every action is logged.
export default function AdminSafety() {
  const { data, err, reload } = useAdminGet("/admin/safety/overview");
  const act = (req, done) =>
    req.then(() => { toast.success(done); reload(); return true; })
      .catch((e) => { toast.error(e?.response?.data?.detail || "Couldn't save. Please try again."); return false; });
  const addNote = (id, text) => act(api.post(`/admin/safety/reviews/${encodeURIComponent(id)}/notes`, { text }), "Note saved.");

  return (
    <AdminGate tp="admin-safety" err={err} forbiddenTitle="Safety reviewers only"
      forbiddenText="Ask the app owner to add you on the Safety reviewers page.">
      <AppShell>
        <div className="mx-auto max-w-3xl space-y-5 px-1 py-6" data-testid="admin-safety-page">
          <div className="inline-flex items-center gap-2 text-[0.6875rem] font-bold uppercase tracking-[0.22em] text-[#3D1A78]">
            <ShieldAlert size={12} /> Admin only
          </div>
          <h1 className="font-serif text-4xl text-[#1A1330]">Safety holds &amp; flags</h1>
          <p className="text-sm text-[#4B4567]">
            Parents are never told who raised a flag or why, and nothing on this page is sent to them, exported or shared with integrations.
          </p>
          {err === "error" && <p className="text-sm text-[#B02A2A]" data-testid="admin-safety-error">Couldn&rsquo;t load. Please refresh.</p>}
          {!data && !err && <p className="text-sm text-[#6E6787]" data-testid="admin-safety-loading">Loading…</p>}
          {data && (
            <>
              <ReviewsCard reviews={data.reviews} onNote={addNote}
                onDecide={(id, decision, note) => act(api.post(`/admin/safety/reviews/${encodeURIComponent(id)}/decide`, { decision, note }), "Review saved and logged.")} />
              <DecidedReviewsCard decided={data.decided} onNote={addNote} />
              <HoldsCard holds={data.holds}
                onClear={(id, r) => act(api.post(`/coparenting-agreement/holds/${encodeURIComponent(id)}/clear`, { reason: r }), "Hold cleared and logged.")} />
              <FlagsCard flagged={data.flagged} truncated={data.flagged_truncated}
                onLift={(id, r) => act(api.post(`/admin/safety/flags/${encodeURIComponent(id)}/lift`, { reason: r }), "Flag lifted and logged.")} />
              <SettingsCard settings={data.settings}
                onChange={(name, value) => act(api.put("/admin/safety/settings", { name, value }), `Turned ${value ? "on" : "off"}.`)} />
              <ExportCard />
              <ActionLog log={data.log} />
            </>
          )}
        </div>
      </AppShell>
    </AdminGate>
  );
}
