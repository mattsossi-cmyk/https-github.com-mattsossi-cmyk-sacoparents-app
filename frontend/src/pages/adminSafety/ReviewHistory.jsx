import { Answers } from "./ReviewCards";
import { ReviewNotes } from "./ReviewNotes";
import { day } from "./SafetyCards";

// The last 30 decided reviews. Decisions are final; reviewers can still add follow-up notes for whoever comes next.
export function DecidedReviewsCard({ decided, onNote }) {
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="admin-safety-decided">
      <h2 className="font-serif text-2xl text-[#1A1330]">Decided reviews</h2>
      <p className="mt-1 text-sm text-[#4B4567]">
        The latest 30 decisions. A decision can&rsquo;t be changed, but you can add a follow-up note so the next reviewer sees the history.
      </p>
      <div className="mt-3 divide-y divide-[#EEE9F5]">
        {decided.length === 0 && <p className="py-3 text-sm text-[#6E6787]" data-testid="admin-safety-decided-empty">No decided reviews yet.</p>}
        {decided.map((r) => (
          <details key={r.review_id} className="py-3" data-testid={`admin-safety-decided-${r.review_id}`}>
            <summary className="cursor-pointer text-sm" data-testid={`admin-safety-decided-toggle-${r.review_id}`}>
              <span className="font-semibold text-[#1A1330]">{r.name || "Parent"}</span>
              <span className="text-[#4B4567]"> · {r.decision} · {day(r.decided_at)}</span>
              {r.notes.length > 0 && <span className="text-[#6E6787]"> · {r.notes.length} note{r.notes.length === 1 ? "" : "s"}</span>}
            </summary>
            <div className="mt-2 text-sm">
              <span className="font-semibold">Decision note:</span> &ldquo;{r.decision_note}&rdquo; <span className="text-[#6E6787]">by {r.decided_by}</span>
            </div>
            {r.items.length > 0 && <Answers items={r.items} />}
            <ReviewNotes review={r} onNote={onNote} />
          </details>
        ))}
      </div>
    </section>
  );
}
