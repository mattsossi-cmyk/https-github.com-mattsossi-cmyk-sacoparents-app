import { useState } from "react";
import { UserCheck } from "lucide-react";
import { toast } from "sonner";

import AppShell from "../../components/AppShell";
import { AdminGate, useAdminGet } from "../../components/AdminGate";
import { api } from "../../lib/api";
import { day } from "./SafetyCards";

// /admin/safety-reviewers (admins): the named people who can open /admin/safety. Every change is logged.
export default function AdminSafetyReviewers() {
  const { data, err, reload } = useAdminGet("/admin/safety-reviewers");
  const [email, setEmail] = useState("");
  const [showAll, setShowAll] = useState(false);
  const act = (req, done) => req.then(() => { toast.success(done); reload(); })
    .catch((e) => toast.error(e?.response?.data?.detail || "Couldn't save. Please try again."));

  return (
    <AdminGate tp="admin-reviewers" err={err}>
      <AppShell>
        <div className="mx-auto max-w-2xl space-y-5 px-1 py-6" data-testid="admin-reviewers-page">
          <div className="inline-flex items-center gap-2 text-[0.6875rem] font-bold uppercase tracking-[0.22em] text-[#3D1A78]">
            <UserCheck size={12} /> Admin only
          </div>
          <h1 className="font-serif text-4xl text-[#1A1330]">Safety reviewers</h1>
          <p className="text-sm text-[#4B4567]">
            Only the people listed here can open the Safety holds &amp; flags page, review safety checks and export a parent&rsquo;s safety answers. Admins who aren&rsquo;t listed can&rsquo;t. Only the app owner can add or remove reviewers. Removing someone keeps their past decisions in the log.
          </p>
          {data && !data.can_manage && (
            <p className="rounded-xl bg-[#F5EFFB] px-3 py-2 text-sm text-[#3D1A78]" data-testid="admin-reviewers-owner-only">
              Only the app owner can change this list. Ask them if someone needs to be added or removed.
            </p>
          )}
          {data?.can_manage && (
          <>
          <p className="text-sm text-[#4B4567]" data-testid="admin-reviewers-backup-hint">
            Add a backup reviewer so reviews and alert emails are covered when you&rsquo;re away.
            {data.reviewers.length < 2 && <span className="font-semibold text-[#8A4B00]"> You don&rsquo;t have a backup yet.</span>}
          </p>
          <div className="flex gap-2" data-testid="admin-reviewers-form">
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Backup reviewer's email"
              data-testid="admin-reviewers-email" className="min-h-[44px] flex-1 rounded-xl border border-[#E5E0EE] px-3 text-sm" />
            <button type="button" disabled={!email.includes("@")} data-testid="admin-reviewers-add"
              onClick={() => act(api.post("/admin/safety-reviewers", { email }), "Reviewer added.").then(() => setEmail(""))}
              className="min-h-[44px] rounded-full bg-[#3D1A78] px-4 text-sm font-semibold text-white disabled:opacity-40">
              Add reviewer
            </button>
          </div>
          </>
          )}
          {data && (
            <section className="divide-y divide-[#EEE9F5] rounded-2xl border border-[#E5E0EE] bg-white px-5" data-testid="admin-reviewers-list">
              {data.reviewers.length === 0 && <p className="py-3 text-sm text-[#6E6787]" data-testid="admin-reviewers-empty">No reviewers yet, so nobody can open the Safety page.{data.can_manage && " Add yourself first."}</p>}
              {data.reviewers.map((r) => (
                <div key={r.email} className="flex items-center justify-between gap-3 py-3" data-testid={`admin-reviewer-${r.email}`}>
                  <div className="text-sm">
                    <span className="font-semibold text-[#1A1330]">{r.name || r.email}</span> <span className="text-[#6E6787]">{r.email}</span>
                    <span data-testid={`admin-reviewer-role-${r.email}`}
                      className={`ml-2 rounded-full px-2 py-0.5 text-xs font-semibold ${r.is_owner ? "bg-[#EDE6FA] text-[#3D1A78]" : "bg-[#EEF7F1] text-[#1D6B40]"}`}>
                      {r.is_owner ? "Owner" : "Backup reviewer"}
                    </span>
                    {!r.has_account && <span className="ml-2 text-xs text-[#8A4B00]">no account yet</span>}
                  </div>
                  {data.can_manage && (
                  <button type="button" data-testid={`admin-reviewer-remove-${r.email}`}
                    onClick={() => act(api.delete(`/admin/safety-reviewers/${encodeURIComponent(r.email)}`), "Reviewer removed.")}
                    className="min-h-[40px] rounded-full border border-[#3D1A78]/30 px-3 text-sm font-semibold text-[#3D1A78]">
                    Remove
                  </button>
                  )}
                </div>
              ))}
            </section>
          )}
          {data?.log?.length > 0 && (
            <section className="text-sm text-[#4B4567]" data-testid="admin-reviewers-log">
              <h2 className="mb-2 font-semibold text-[#1A1330]">Changes</h2>
              {(showAll ? data.log : data.log.slice(0, 10)).map((l, i) => <div key={i}>{day(l.at)} · {l.email} {l.action} by {l.by}</div>)}
              {data.log.length > 10 && (
                <button type="button" onClick={() => setShowAll((v) => !v)} data-testid="admin-reviewers-log-toggle"
                  className="mt-2 text-sm font-semibold text-[#3D1A78] underline">
                  {showAll ? "Show fewer" : `Show all ${data.log.length}`}
                </button>
              )}
            </section>
          )}
        </div>
      </AppShell>
    </AdminGate>
  );
}
