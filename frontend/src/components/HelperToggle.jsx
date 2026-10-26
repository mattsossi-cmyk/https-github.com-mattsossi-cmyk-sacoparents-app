import React, { useState } from "react";
import { FillInHelper } from "./FillInHelper";
import { FILL_IN_TOPICS } from "../data/fillInHelpData";

// Small "How do we agree on this?" button that opens the matching ready-made helper topic inline.
export function HelperToggle({ topicId, testid, label = "How do we agree on this?" }) {
  const [open, setOpen] = useState(false);
  const topic = FILL_IN_TOPICS.find((t) => t.id === topicId);
  if (!topic) return null;
  return (
    <div className="mt-2" data-testid={testid} data-topic={topicId}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
        data-testid={`${testid}-toggle`}
        className="inline-flex items-center gap-1.5 rounded-full border border-purple-200 bg-purple-50 hover:bg-purple-100 px-3 py-1.5 text-xs font-bold text-purple-800 transition-colors"
      >
        <i className={`fa-solid ${open ? "fa-xmark" : "fa-circle-question"}`}></i>
        {open ? "Hide the helper" : label}
      </button>
      {open && (
        <div className="mt-2">
          <FillInHelper
            compact
            topicIds={[topicId]}
            testid={`${testid}-helper`}
            greeting={`Tap a question about ${topic.label.toLowerCase()} and I'll explain. Nothing you tap is saved or sent.`}
          />
        </div>
      )}
    </div>
  );
}
