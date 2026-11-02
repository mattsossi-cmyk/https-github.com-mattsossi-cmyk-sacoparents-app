import { ReasonAction } from "./ReasonAction";
import { day } from "./SafetyCards";

// Reviewer-only follow-up notes on one review: oldest first, can't be edited or deleted, never shown to parents.
export function ReviewNotes({ review, onNote }) {
  const notes = review.notes || [];
  return (
    <div className="mt-3" data-testid={`admin-review-notes-${review.review_id}`}>
      {notes.length > 0 && (
        <ul className="space-y-1.5 rounded-xl bg-[#F7F4FD] p-3 text-sm">
          <li className="text-[0.6875rem] font-bold uppercase tracking-[0.14em] text-[#6E6787]">Follow-up notes · reviewers only</li>
          {notes.map((n, i) => (
            <li key={`${n.at}-${i}`} data-testid={`admin-review-note-item-${review.review_id}-${i}`}>
              <span className="text-[#6E6787]">{day(n.at)} · {n.by}:</span> <span className="text-[#1A1330]">{n.text}</span>
            </li>
          ))}
        </ul>
      )}
      <div className="mt-2">
        <ReasonAction label="Add follow-up note" confirmLabel="Save note" testid={`admin-review-note-${review.review_id}`}
          hint="Note for the next reviewer (kept in the history; it can't be edited or deleted, and parents never see it)"
          onConfirm={(text) => onNote(review.review_id, text)} />
      </div>
    </div>
  );
}
