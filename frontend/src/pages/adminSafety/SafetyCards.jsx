import { ReasonAction } from "./ReasonAction";

export const day = (v) => (v ? String(v).slice(0, 10) : "–");

function Card({ title, sub, testid, children }) {
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid={testid}>
      <h2 className="font-serif text-2xl text-[#1A1330]">{title}</h2>
      <p className="mt-1 text-sm text-[#4B4567]">{sub}</p>
      <div className="mt-4 divide-y divide-[#EEE9F5]">{children}</div>
    </section>
  );
}

const Empty = ({ testid, children }) => <p className="py-3 text-sm text-[#6E6787]" data-testid={testid}>{children}</p>;

export function HoldsCard({ holds, onClear }) {
  return (
    <Card testid="admin-safety-holds" title="Agreement Safety Holds"
      sub="While a case is held, neither parent can start, sign or change an agreement. Both parents see the same neutral note.">
      {holds.length === 0 && <Empty testid="admin-safety-holds-empty">No cases are on hold.</Empty>}
      {holds.map((h) => (
        <div key={h.case_id} className="flex flex-wrap items-center justify-between gap-3 py-3" data-testid={`admin-safety-hold-${h.case_id}`}>
          <div>
            <div className="font-semibold text-[#1A1330]">Case {h.case_id}</div>
            <div className="text-xs text-[#6E6787]">{h.parents.join(" & ") || "Parents not linked yet"} · held since {day(h.held_at)}</div>
          </div>
          <ReasonAction label="Clear hold" confirmLabel="Clear this hold" testid={`admin-safety-clear-${h.case_id}`}
            hint="Why is it safe to clear this hold? (required, kept in the log)" onConfirm={(r) => onClear(h.case_id, r)} />
        </div>
      ))}
    </Card>
  );
}

export function FlagsCard({ flagged, truncated, onLift }) {
  return (
    <Card testid="admin-safety-flags" title="Parents on the safety pathway"
      sub="A flag keeps this parent's Self Journey on the safety pathway and holds any case they join. Lifting it asks them to take the safety check again. It doesn't clear a hold.">
      {flagged.length === 0 && <Empty testid="admin-safety-flags-empty">No parents are flagged.</Empty>}
      {flagged.map((f) => (
        <div key={f.user_id} className="flex flex-wrap items-center justify-between gap-3 py-3" data-testid={`admin-safety-flag-${f.user_id}`}>
          <div>
            <div className="font-semibold text-[#1A1330]">{f.name || "Parent"} <span className="font-normal text-[#6E6787]">{f.email}</span></div>
            <div className="text-xs text-[#6E6787]">
              {f.sources.join(", ")} · since {day(f.since)}
              {f.on_hold && <span className="ml-2 rounded-full bg-[#FFF4E5] px-2 py-0.5 font-semibold text-[#8A4B00]">case on hold</span>}
            </div>
          </div>
          <ReasonAction label="Lift flag" confirmLabel="Lift this flag" testid={`admin-safety-lift-${f.user_id}`}
            hint="Who reviewed this, and why is it safe to lift? (required, kept in the log)" onConfirm={(r) => onLift(f.user_id, r)} />
        </div>
      ))}
      {truncated && <Empty testid="admin-safety-flags-truncated">Showing the first 500 parents checked.</Empty>}
    </Card>
  );
}

export function ActionLog({ log }) {
  return (
    <Card testid="admin-safety-log" title="Action log" sub="The latest 30 reviews, follow-up notes, holds placed or cleared, flags lifted, setting changes, support exports and reviewer changes.">
      {log.length === 0 && <Empty testid="admin-safety-log-empty">Nothing logged yet.</Empty>}
      {log.map((r, i) => (
        <div key={`${r.at}-${i}`} className="py-2.5 text-sm" data-testid={`admin-safety-log-${i}`}>
          <span className="font-semibold text-[#1A1330]">{r.action}</span> · {r.target} · {day(r.at)} · by {r.by}
          {r.reason && <div className="text-xs text-[#6E6787]">&ldquo;{r.reason}&rdquo;</div>}
        </div>
      ))}
    </Card>
  );
}
