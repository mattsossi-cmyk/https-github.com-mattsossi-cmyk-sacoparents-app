import React, { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { AgreementHold } from "../../foundation/AgreementHold";
import { AgreementStart } from "../../foundation/AgreementStart";
import CoParentingAgreementPage from "../../foundation/CoParentingAgreementPage";
import { FoundationPageShell } from "../../foundation/FoundationPageShell";
import { SignedAgreementView } from "../../foundation/SignedAgreementView";
import { useReadiness } from "../../foundation/useReadiness";

function NotSetUp() {
  return (
    <p className="mx-auto max-w-xl rounded-2xl border border-[#E5E0EE] bg-white p-6 text-[#1A1330]" data-testid="agreement-not-set-up">
      The Co-Parenting Agreement opens once you&rsquo;re linked to a case with your co-parent and have chosen whether you&rsquo;re the mother or
      the father. You can choose in your <Link to="/case-settings" className="font-bold text-[#3D1A78] underline" data-testid="agreement-case-settings-link">case settings</Link>.
    </p>
  );
}

// /coparenting-agreement: start card, the shared agreement, or the same hold screen for both parents.
// /alignment-to-agreement (stepOnly): just the "From Alignment to Agreement" step; it leads on to the agreement page.
export default function CoParentingAgreementRoute({ stepOnly = false }) {
  const navigate = useNavigate();
  const location = useLocation();
  const { readiness, error, reload } = useReadiness();
  const [opened, setOpened] = useState(!!location.state?.open);
  const toAgreement = () => navigate("/coparenting-agreement", { state: { open: true } });
  // A parent who hasn't added their proposals sees the start card first; they can still open the agreement.
  const showAgreement = !stepOnly && readiness?.hasAgreement && (readiness.step === "open_agreement" || opened);
  let body;
  if (error) body = <p className="text-rose-700" role="alert" data-testid="agreement-route-error">{error}</p>;
  else if (!readiness) body = <p className="text-[#6E6787]" data-testid="agreement-route-loading">Loading…</p>;
  else if (readiness.state === "hold") body = stepOnly ? <AgreementHold /> : <><AgreementHold /><SignedAgreementView /></>;
  else if (readiness.state === "not_set_up") body = <NotSetUp />;
  else if (showAgreement) body = <CoParentingAgreementPage readiness={readiness} onWithdrawn={reload} />;
  else body = <AgreementStart readiness={readiness} onShared={stepOnly ? toAgreement : reload} onOpen={stepOnly ? toAgreement : () => setOpened(true)} />;
  return <FoundationPageShell testid="agreement-route">{body}</FoundationPageShell>;
}
