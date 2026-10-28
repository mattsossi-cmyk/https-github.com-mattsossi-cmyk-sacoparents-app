import React, { useState } from "react";
import { Link } from "react-router-dom";

import { OpenTopicsNote } from "../../foundation/OpenTopicsNote";
import { AgreementLinkText } from "../../foundation/useReadiness";
import { STATEMENT_TITLE, useFoundationStatus } from "../../lib/useFoundationStatus";

const PURPLE = "#3D1A78";

function RolePicker({ onPick, testid }) {
  const [busy, setBusy] = useState(false);
  const pick = async (role) => {
    setBusy(true);
    try {
      await onPick(role);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div style={st.picker} data-testid={`${testid}-role-picker`}>
      <p style={{ margin: "0 0 8px", fontSize: 14 }}>Are you the mother or the father on this case? You only need to choose once.</p>
      <div style={{ display: "flex", gap: 8 }}>
        {["mother", "father"].map((r) => (
          <button key={r} type="button" disabled={busy} onClick={() => pick(r)} style={st.pickBtn} data-testid={`${testid}-role-${r}`}>
            I&rsquo;m the {r}
          </button>
        ))}
      </div>
      <p style={{ ...st.small, marginTop: 8 }}>You can change this later in your <Link to="/case-settings" style={{ color: PURPLE }} data-testid={`${testid}-case-settings-link`}>case settings</Link>.</p>
    </div>
  );
}

// Signed-in parent's own Foundation Statement banner on the Self Journey. Never shows the other parent's.
export function FoundationBanner({ testid = "sjr-foundation-banner" }) {
  const { signedIn, status, setRole } = useFoundationStatus();
  if (!signedIn || !status) return null;
  return (
    <section className="sjr-celebrate" style={st.box} data-testid={testid} data-label={status.label} data-status={status.status}>
      <h2 style={st.title} data-testid={`${testid}-title`}>{STATEMENT_TITLE[status.label]}</h2>
      <p style={{ margin: "0 0 14px" }} data-testid={`${testid}-text`}>
        A Foundation Statement is a short statement, in your own words, of what you want for your child and how you will show up as a parent.
      </p>
      <Link to="/foundation-statement" style={st.btn} data-testid={`${testid}-button`}>
        Open my statement →
      </Link>
      <Link to="/coparenting-agreement" style={st.btn2} data-testid={`${testid}-agreement`}>
        <AgreementLinkText /> →
      </Link>
      <OpenTopicsNote testid={`${testid}-open-topics`} className="mt-2 bg-white text-[#3D1A78]" />
      {status.has_case && !status.my_role && <RolePicker onPick={setRole} testid={testid} />}
      {status.my_role && status.label === "your" && (
        <p style={{ ...st.small, marginTop: 10 }} data-testid={`${testid}-check-role`}>
          Please check your role in your <Link to="/case-settings" style={{ color: PURPLE }} data-testid={`${testid}-check-role-link`}>case settings</Link>.
        </p>
      )}
    </section>
  );
}

const st = {
  box: { background: "#FFF8E6", border: "2px solid #E8B64A", borderRadius: 16, padding: "20px 16px", margin: "18px 0", textAlign: "center", color: "#1F1A2E" },
  title: { color: PURPLE, fontSize: 24, lineHeight: 1.25, margin: "0 0 6px" },
  btn2: { display: "block", textAlign: "center", background: "#FFFFFF", color: PURPLE, border: `2px solid ${PURPLE}`, borderRadius: 10, padding: "12px 16px", fontWeight: 700, fontSize: 16, textDecoration: "none", margin: "8px 0 4px" },
  btn: { display: "block", textAlign: "center", background: PURPLE, color: "#FFFFFF", borderRadius: 10, padding: "14px 16px", fontWeight: 700, fontSize: 17, textDecoration: "none", margin: "0 0 4px" },
  picker: { marginTop: 14, paddingTop: 12, borderTop: "1px dashed #E8B64A" },
  pickBtn: { flex: 1, minHeight: 44, borderRadius: 10, border: `1px solid ${PURPLE}`, background: "#FFFFFF", color: PURPLE, fontWeight: 700, fontSize: 15, cursor: "pointer" },
  small: { margin: 0, fontSize: 13, color: "#4B4567" },
};
