import { useState } from "react";
import { toast } from "sonner";
import { FileDown } from "lucide-react";
import api, { formatApiError } from "@/lib/api";

// Per-parent progress for the professional: assessment / agreement percent and Foundation Statement percent (counts only, never content).
const Bar = ({ pct, label, testId, done }) => (
  <div data-testid={testId}>
    <div className="flex items-center justify-between text-[11px]"><span className="text-muted-foreground">{label}</span><span className={`font-semibold ${done ? "text-green-800" : "text-[#1F2A44]"}`}>{pct}%</span></div>
    <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-secondary" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className={`h-full rounded-full transition-[width] ${done ? "bg-align-green" : "bg-brand-purple"}`} style={{ width: `${Math.max(2, pct)}%` }} />
    </div>
  </div>
);

// Signed Important Notices: download the parent's signed PDF, or send one neutral reminder (once a day) / re-send the sign link (once an hour).
const within = (iso, hours) => !!iso && Date.now() - new Date(iso).getTime() < hours * 3600 * 1000;

function NoticeRow({ orderId, role, ackAt, participant }) {
  const [sent, setSent] = useState({ link: within(participant.notice_link_sent_at, 1), nudge: within(participant.notice_nudged_at, 24) });
  const [busy, setBusy] = useState("");
  const send = async (kind) => {
    setBusy(kind);
    try {
      const { data } = await api.post(`/professional/orders/${orderId}/${kind === "link" ? "notice-link" : "notice-nudge"}/${role}`);
      if (data.ok) { setSent((s) => ({ ...s, [kind]: true })); toast.success(kind === "link" ? "Sign link sent" : "Reminder sent"); } else toast.info(data.reason || "Nothing was sent");
    } catch (e) { toast.error(formatApiError(e)); } finally { setBusy(""); }
  };
  if (ackAt) {
    return (
      <p className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-green-800" data-testid={`order-parent-notice-${orderId}-${role}`}>Important Notices signed · {ackAt.slice(0, 10)}
        <a href={`${process.env.REACT_APP_BACKEND_URL}/api/professional/orders/${orderId}/notice-ack/${role}.pdf`} download className="inline-flex items-center gap-1 rounded-full border border-green-700/40 bg-white px-2 py-0.5 font-semibold hover:bg-green-50" data-testid={`order-parent-notice-pdf-${orderId}-${role}`}><FileDown className="h-3 w-3" /> Signed PDF</a>
      </p>
    );
  }
  const pill = "rounded-full border border-yellow-700/40 bg-white px-2 py-0.5 font-semibold hover:bg-yellow-50 disabled:opacity-60";
  return (
    <p className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-yellow-900" data-testid={`order-parent-notice-${orderId}-${role}`}>Important Notices not yet signed — nothing can be finalized until they are
      <button type="button" onClick={() => send("link")} disabled={!!busy || sent.link} className={pill} data-testid={`order-parent-notice-link-${orderId}-${role}`}>{sent.link ? "Sign link sent" : busy === "link" ? "Sending…" : "Resend sign link"}</button>
      <button type="button" onClick={() => send("nudge")} disabled={!!busy || sent.nudge} className={pill} data-testid={`order-parent-notice-remind-${orderId}-${role}`}>{sent.nudge ? "Reminder sent" : busy === "nudge" ? "Sending…" : "Send reminder"}</button>
    </p>
  );
}

export function ParentProgress({ orderId, role, participant, seen }) {
  const p = participant.progress || { assessment: 0, foundation: 0 };
  const state = participant.completed ? "complete" : participant.joined ? "in progress" : "not joined";
  return (
    <div className="rounded-md border border-border bg-white p-3" data-testid={`order-parent-progress-${orderId}-${role}`}>
      <p className="text-xs font-semibold">Parent {role.toUpperCase()}{participant.name ? ` · ${participant.name}` : ""} <span className={`ml-1 font-normal ${participant.completed ? "text-green-800" : "text-muted-foreground"}`} data-testid={`order-parent-state-${orderId}-${role}`}>· {state}</span></p>
      <div className="mt-2 space-y-2">
        <Bar pct={p.assessment} label={p.assessment_label || "Assessment"} done={p.assessment >= 100} testId={`order-progress-assessment-${orderId}-${role}`} />
        <Bar pct={p.foundation} label={p.foundation_shared ? "Foundation Statement · shared" : "Foundation Statement"} done={p.foundation >= 100} testId={`order-progress-foundation-${orderId}-${role}`} />
      </div>
      {seen && seen.sent > 0 && (
        <p className="mt-2 text-[11px]" data-testid={`order-parent-seen-${orderId}-${role}`}>{seen.last_seen_at ? <span className="text-green-800">Opened your messages · {seen.last_seen_at.slice(0, 16).replace("T", " ")}{seen.unseen ? ` · ${seen.unseen} not yet seen` : ""}</span> : <span className="text-yellow-900">Has not opened your messages yet</span>}</p>
      )}
      {"notice_ack_at" in p && <NoticeRow orderId={orderId} role={role} ackAt={p.notice_ack_at} participant={participant} />}
    </div>
  );
}
