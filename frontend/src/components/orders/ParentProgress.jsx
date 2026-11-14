// Per-parent progress for the professional: assessment / agreement percent and Foundation Statement percent (counts only, never content).
const Bar = ({ pct, label, testId, done }) => (
  <div data-testid={testId}>
    <div className="flex items-center justify-between text-[11px]"><span className="text-muted-foreground">{label}</span><span className={`font-semibold ${done ? "text-green-800" : "text-[#1F2A44]"}`}>{pct}%</span></div>
    <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-secondary" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label={label}>
      <div className={`h-full rounded-full transition-[width] ${done ? "bg-align-green" : "bg-brand-purple"}`} style={{ width: `${Math.max(2, pct)}%` }} />
    </div>
  </div>
);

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
      {participant.joined && (
        <p className="mt-1 text-[11px]" data-testid={`order-parent-notice-${orderId}-${role}`}>{p.notice_ack_at ? <span className="text-green-800">Confirmed the court-referred notices · {p.notice_ack_at.slice(0, 10)}</span> : <span className="text-yellow-900">Has not yet confirmed the court-referred notices</span>}</p>
      )}
    </div>
  );
}
