import React, { useState } from "react";
import { Link } from "react-router-dom";

import { AgreementHold } from "../../foundation/AgreementHold";
import { AgreementStart } from "../../foundation/AgreementStart";
import CoParentingAgreementPage from "../../foundation/CoParentingAgreementPage";
import { FoundationPageShell } from "../../foundation/FoundationPageShell";
import { SignedAgreementView } from "../../foundation/SignedAgreementView";
import { shareStatement } from "../../foundation/api";
import { useReadiness } from "../../foundation/useReadiness";

function NotSetUp() {
  return (
    <p className="mx-auto max-w-xl rounded-2xl border border-[#E5E0EE] bg-white p-6 text-[#1A1330]" data-testid="agreement-not-set-up">
      The Co-Parenting Agreement opens once you&rsquo;re linked to a case with your co-parent and have chosen whether you&rsquo;re the mother or
      the father. You can choose in your <Link to="/case-settings" className="font-bold text-[#3D1A78] underline" data-testid="agreement-case-settings-link">case settings</Link>.
    </p>
  );
}

// /coparenting-agreement: start screen (ready / waiting), the shared agreement, or the same hold screen for both parents.
export default function CoParentingAgreementRoute() {
  const { readiness, error, reload } = useReadiness();
  const [busy, setBusy] = useState(false);
  const [createError, setCreateError] = useState("");
  const create = async () => {
    setBusy(true);
    setCreateError("");
    try {
      await shareStatement();
      await reload();
    } catch (e) {
      setCreateError(e.message);
    } finally {
      setBusy(false);
    }
  };
  let body;
  if (error) body = <p className="text-rose-700" role="alert" data-testid="agreement-route-error">{error}</p>;
  else if (!readiness) body = <p className="text-[#6E6787]" data-testid="agreement-route-loading">Loading…</p>;
  else if (readiness.state === "hold") body = <><AgreementHold /><SignedAgreementView /></>;
  else if (readiness.state === "not_set_up") body = <NotSetUp />;
  else if (readiness.hasAgreement) body = <CoParentingAgreementPage readiness={readiness} onWithdrawn={reload} />;
  else body = <AgreementStart readiness={readiness} onCreate={create} busy={busy} error={createError} />;
  return <FoundationPageShell testid="agreement-route">{body}</FoundationPageShell>;
}
