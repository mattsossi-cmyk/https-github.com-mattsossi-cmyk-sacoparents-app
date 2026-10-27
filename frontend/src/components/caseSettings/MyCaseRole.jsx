import React, { useState } from "react";

import { useFoundationStatus } from "../../lib/useFoundationStatus";

const OPTIONS = [
  ["mother", "Mother"],
  ["father", "Father"],
  [null, "Not set"],
];

// This parent's own role on the case (used only for their own Foundation Statement title).
export function MyCaseRole({ emptyText = "" }) {
  const { status, setRole } = useFoundationStatus();
  const [busy, setBusy] = useState(false);
  if (status && !status.has_case && emptyText) {
    return <p className="card-soft mt-6 p-5 text-sm text-[#4B4567]" data-testid="case-role-none-linked">{emptyText}</p>;
  }
  if (!status?.has_case) return null;
  const pick = async (role) => {
    setBusy(true);
    try {
      await setRole(role);
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="card-soft mt-6 p-5 sm:p-6" data-testid="case-role-card">
      <p className="text-xs font-bold uppercase tracking-wider text-[#6E6787]">Your role on this case</p>
      <p className="text-sm text-[#4B4567] mt-1">Used only to title your own Foundation Statement. Your co-parent doesn&rsquo;t see your choice.</p>
      <div className="flex gap-2 mt-3" role="radiogroup" aria-label="Your role on this case">
        {OPTIONS.map(([value, label]) => {
          const on = (status.my_role || null) === value;
          return (
            <button
              key={label}
              type="button"
              role="radio"
              aria-checked={on}
              disabled={busy}
              onClick={() => pick(value)}
              data-testid={`case-role-${value || "none"}`}
              className={`flex-1 min-h-11 rounded-xl border text-sm font-semibold transition-colors ${on ? "bg-[#3D1A78] text-white border-[#3D1A78]" : "bg-white text-[#3D1A78] border-[#D6CFE8] hover:bg-[#F5F1FB]"}`}
            >
              {label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
