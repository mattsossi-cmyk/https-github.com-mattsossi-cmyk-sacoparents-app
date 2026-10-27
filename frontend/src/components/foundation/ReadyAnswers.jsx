import React, { useState } from "react";
import { Plus } from "lucide-react";

import { READY } from "../../lib/parentStatementReady";

// Tap-to-add example wording under one card question.
export function ReadyAnswers({ field, parent, onAdd }) {
  const [open, setOpen] = useState(false);
  const items = READY[field]?.[parent];
  if (!items) return null;
  const id = `${parent.toLowerCase()}-${field}`;
  return (
    <div className="fs-ready">
      <button
        type="button"
        className="fs-ready-toggle"
        aria-expanded={open}
        onClick={() => setOpen((o) => !o)}
        data-testid={`fs-ready-toggle-${id}`}
      >
        {open ? "Hide ready answers" : "Ready answers"}
      </button>
      {open && (
        <div className="fs-ready-row" data-testid={`fs-ready-list-${id}`}>
          {items.map((t, i) => (
            <button key={t} type="button" className="fs-chip" onClick={() => onAdd(t)} data-testid={`fs-ready-${id}-${i}`}>
              <Plus size={12} aria-hidden="true" /> {t}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
