import { useState } from "react";

const CHIP = { open: "Open", applied: "Applied", declined: "Declined" };

function Row({ c, send }) {
  const [note, setNote] = useState("");
  const ok = note.trim().split(/\s+/).length >= 3;
  const act = (resolution) => send({ action: "resolve_correction", correction_id: c.id, resolution, note });
  return (
    <div className="fix" data-testid={`lr-fix-${c.id}`}>
      <div className="inline" style={{ justifyContent: "space-between" }}>
        <b>{c.parent} · {c.topic}</b>
        <span className={`pillrow ${c.status === "open" ? "warn" : ""}`} data-testid={`lr-fix-status-${c.id}`}>{CHIP[c.status] || c.status}</span>
      </div>
      <p style={{ margin: "4px 0" }} data-testid={`lr-fix-note-${c.id}`}>{c.note}</p>
      {c.status === "open" ? (
        <>
          <textarea rows={2} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Note for the parent (required): what you changed, or why not." data-testid={`lr-fix-reply-${c.id}`} />
          <div className="inline" style={{ marginTop: 6 }}>
            <button type="button" className="hb" disabled={!ok} onClick={() => act("applied")} data-testid={`lr-fix-apply-${c.id}`}>Mark applied</button>
            <button type="button" className="hb ghost" disabled={!ok} onClick={() => act("declined")} data-testid={`lr-fix-decline-${c.id}`}>Decline</button>
          </div>
          <p className="hint">Applying a correction means you re-read the source answer and adjusted the comparison summary or withheld the item; the parent's own answers are never rewritten.</p>
        </>
      ) : <p className="hint" data-testid={`lr-fix-resolution-${c.id}`}>{c.resolved_by || "Professional"}: {c.resolution_note}</p>}
    </div>
  );
}

// Parents' correction requests about their own Part 1 statement; every open one must be answered before signing.
export function CorrectionsSec({ view, send }) {
  const list = view.corrections || [];
  if (!list.length) return <p className="hint" data-testid="lr-fixes-none">No correction requests. Each parent can review their Part 1 statement from the case page and ask for a correction until you sign.</p>;
  return <div className="stack">{list.map((c) => <Row key={c.id} c={c} send={send} />)}</div>;
}
