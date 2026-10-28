import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Lock } from "lucide-react";

import { TITLE } from "../../lib/parentStatement";
import { useFoundationStatus } from "../../lib/useFoundationStatus";
import FoundationStatementPage from "../../foundation/FoundationStatementPage";
import { PreviewSendBox } from "../../foundation/PreviewSendBox";
import { useReadiness } from "../../foundation/useReadiness";
import "./momDadStatements.css";

function OwnStatement() {
  const navigate = useNavigate();
  const { readiness } = useReadiness();
  return (
    <>
      <FoundationStatementPage hold={readiness?.state === "hold"} onShared={() => navigate("/coparenting-agreement")} />
      <PreviewSendBox />
    </>
  );
}

const CARD_FOR = { mother: "Mom", father: "Dad" };

function PickRoleFirst({ status, setRole }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const pick = async (role) => {
    setBusy(true);
    setErr("");
    try {
      await setRole(role);
    } catch {
      setErr("Couldn't save that. Please try again.");
    } finally {
      setBusy(false);
    }
  };
  if (!status?.has_case) {
    return (
      <p className="fs-pick" data-testid="fs-pick-no-case">
        Your statement card will appear here once you&rsquo;re linked to a case and choose whether you&rsquo;re the mother or the father.
      </p>
    );
  }
  return (
    <div className="fs-pick" data-testid="fs-pick-role">
      <p>Are you the mother or the father on this case? Choose first and your own statement card will appear.</p>
      <div className="fs-pick-row">
        {["mother", "father"].map((r) => (
          <button key={r} type="button" disabled={busy} onClick={() => pick(r)} className="fs-btn" data-testid={`fs-pick-${r}`}>
            I&rsquo;m the {r}
          </button>
        ))}
      </div>
      {status.my_role && (
        <p className="fs-hint" data-testid="fs-pick-change">
          Please check your choice above, or change it in <Link to="/case-settings?back=foundation">case settings</Link>.
        </p>
      )}
      {err && <p className="fs-hint" role="alert" data-testid="fs-pick-error">{err}</p>}
    </div>
  );
}

// The signed-in parent's own private Mother's or Father's Foundation Statement only (never the other version).
export function MomDadStatements() {
  const { status, setRole } = useFoundationStatus();
  const parent = CARD_FOR[status?.label];
  return (
    <section className="fs-section" id="foundation-statements" aria-labelledby="fs-title" data-testid="fs-section">
      <header className="fs-header">
        <p className="fs-eyebrow">Step 1 · Start with your child</p>
        <h2 id="fs-title">{parent ? TITLE[parent] : "Your Foundation Statement"}</h2>
        <p className="fs-intro">
          You write your own foundation statement, separately and privately. It describes what you want for your child and how
          you will show up as a parent, without talking about the other parent&rsquo;s faults. It becomes the starting point
          for finding shared ground.
        </p>
        <p className="fs-privacy" role="note" data-testid="fs-privacy">
          <Lock size={14} aria-hidden="true" /> Private: only you can see your statement. It saves to your account as you type. Your co-parent never sees it; only the proposals you choose to put into a Co-Parenting Agreement are shared.
        </p>
      </header>
      {!status ? null : parent ? (
        <OwnStatement key={status.label} />
      ) : (
        <PickRoleFirst status={status} setRole={setRole} />
      )}
      <p className="fs-footnote">
        Tip: Write yours on your own first. Comparing statements afterward often shows how much you already agree on.
      </p>
    </section>
  );
}
