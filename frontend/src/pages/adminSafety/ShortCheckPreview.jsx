import { useEffect, useState } from "react";

import { api } from "../../lib/api";
import { MIN_ANSWERS, NA_IDS, SHORT_IDS } from "../selfJourney30/ShortCoParentingCheck";

// Reviewer-side look at the draft short co-parenting check: the 10 questions by section, word for word.
export function ShortCheckPreview() {
  const [rows, setRows] = useState(null);
  useEffect(() => {
    api.get("/coparenting/schema")
      .then(({ data }) => setRows(data.sections.flatMap((s) => s.questions.filter((q) => SHORT_IDS.includes(q.id))
        .map((q) => ({ id: q.id, section: s.title || s.name, prompt: q.prompt })))))
      .catch(() => setRows([]));
  }, []);

  return (
    <details className="mt-2 rounded-xl border border-[#E5E0EE] bg-[#FBFAFE] px-3 py-2" data-testid="admin-short-check-preview">
      <summary className="cursor-pointer text-sm font-semibold text-[#3D1A78]" data-testid="admin-short-check-preview-toggle">
        Review the 10 questions
      </summary>
      <p className="mt-2 text-xs text-[#4B4567]">
        One question from each section of the full assessment, word for word. Answers: Never, Rarely, Sometimes, Often, Always.
        Parents must answer at least {MIN_ANSWERS} of {SHORT_IDS.length} to save. The Therapy question also offers
        &ldquo;Not applicable&rdquo;, which counts as answered, not as a skip.
      </p>
      {rows === null && <p className="mt-2 text-sm text-[#6E6787]">Loading…</p>}
      {rows?.length === 0 && <p className="mt-2 text-sm text-[#B42318]">Couldn&rsquo;t load the questions. Please refresh.</p>}
      <ol className="mt-2 space-y-2 text-sm">
        {rows?.map((r, n) => (
          <li key={r.id} data-testid={`admin-short-check-q-${r.id}`}>
            <div className="text-xs font-bold uppercase tracking-wide text-[#6E6787]">{n + 1}. {r.section}</div>
            <div className="text-[#1A1330]">{r.prompt}</div>
            {NA_IDS.includes(r.id) && <div className="text-xs text-[#6E6787]" data-testid={`admin-short-check-na-${r.id}`}>Also offers: Not applicable</div>}
          </li>
        ))}
      </ol>
    </details>
  );
}
