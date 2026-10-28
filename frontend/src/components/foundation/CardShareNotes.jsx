import React from "react";

export const when = (iso) =>
  `${new Date(iso).toLocaleDateString([], { dateStyle: "medium" })} at ${new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`;

export function SharedNote({ id, share, source = "card" }) {
  if (!share?.shared_at) return null;
  if (share.shared_from === source) {
    return <p className="fs-shared" data-testid={`fs-shared-at-${id}`}>Align received this statement {when(share.shared_at)}.</p>;
  }
  return (
    <p className="fs-hint" data-testid={`fs-shared-other-${id}`}>
      Align has a Foundation Statement you shared earlier ({when(share.shared_at)}). Sharing this one replaces it.
    </p>
  );
}

// Gentle nudge, only while sharing is on: saved but never shared, or saved changes after the last share.
export function ReadyReminder({ id, share, savedAt, saved, source = "card" }) {
  if (!share?.sending_on || !saved || !savedAt) return null;
  const fromCard = share.shared_at && share.shared_from === source;
  if (share.shared_at && !fromCard) return null;
  const changed = fromCard && new Date(savedAt) > new Date(share.shared_at);
  if (fromCard && !changed) return null;
  return (
    <p className="fs-ready" role="note" data-testid={`fs-ready-reminder-${id}`}>
      {changed
        ? "You've saved changes since you shared. Align still has your earlier copy. Tap Save and share with Align to send the new one."
        : "Your statement is saved but not shared with Align yet. When you're ready, tap Save and share with Align."}
    </p>
  );
}
