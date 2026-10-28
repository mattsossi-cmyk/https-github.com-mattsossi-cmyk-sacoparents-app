import React from "react";

import { MomDadStatements } from "../../components/foundation/MomDadStatements";
import { FoundationPageShell } from "../../foundation/FoundationPageShell";

// /foundation-statement: the signed-in parent's own private Mother's or Father's Foundation Statement.
export default function FoundationStatementRoute() {
  return (
    <FoundationPageShell testid="foundation-statement-route">
      <MomDadStatements />
    </FoundationPageShell>
  );
}
