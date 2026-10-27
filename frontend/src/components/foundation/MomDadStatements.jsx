import React from "react";
import { Lock } from "lucide-react";

import { PARENTS } from "../../lib/parentStatement";
import { ParentStatementCard } from "./ParentStatementCard";
import "./momDadStatements.css";

// Mom's and Dad's private Foundation Statements: nothing is saved, sent or stored.
export function MomDadStatements() {
  return (
    <section className="fs-section" id="foundation-statements" aria-labelledby="fs-title" data-testid="fs-section">
      <header className="fs-header">
        <p className="fs-eyebrow">Step 1 · Start with your child</p>
        <h2 id="fs-title">Foundation Statements</h2>
        <p className="fs-intro">
          Each parent writes their own foundation statement, separately and privately. It describes what you want for
          your child and how you will show up as a parent, without talking about the other parent&rsquo;s faults. It
          becomes the starting point for finding shared ground.
        </p>
        <p className="fs-privacy" role="note" data-testid="fs-privacy">
          <Lock size={14} aria-hidden="true" /> Private: your answers stay on your screen and are never saved.
        </p>
      </header>
      <div className="fs-grid">
        {PARENTS.map((p) => (
          <ParentStatementCard key={p} parent={p} />
        ))}
      </div>
      <p className="fs-footnote">
        Tip: Write yours on your own first. Comparing statements afterward often shows how much you already agree on.
      </p>
    </section>
  );
}
