import { ShieldAlert } from "lucide-react";
import { toast } from "sonner";

import AppShell from "../../components/AppShell";
import { AdminGate, useAdminGet } from "../../components/AdminGate";
import { api } from "../../lib/api";
import { ActionLog, FlagsCard, HoldsCard } from "./SafetyCards";

// /admin/safety: clear Safety Holds and lift parents' safety flags. A reason is required; every action is logged.
export default function AdminSafety() {
  const { data, err, reload } = useAdminGet("/admin/safety/overview");
  const act = (path, reason, done) =>
    api.post(path, { reason })
      .then(() => { toast.success(done); reload(); return true; })
      .catch((e) => { toast.error(e?.response?.data?.detail || "Couldn't save. Please try again."); return false; });

  return (
    <AdminGate tp="admin-safety" err={err}>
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
              <HoldsCard holds={data.holds}
                onClear={(id, r) => act(`/coparenting-agreement/holds/${encodeURIComponent(id)}/clear`, r, "Hold cleared and logged.")} />
              <FlagsCard flagged={data.flagged} truncated={data.flagged_truncated}
                onLift={(id, r) => act(`/admin/safety/flags/${encodeURIComponent(id)}/lift`, r, "Flag lifted and logged.")} />
              <ActionLog log={data.log} />
            </>
          )}
        </div>
      </AppShell>
    </AdminGate>
  );
}
