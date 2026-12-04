import React from "react";
import { Link } from "react-router-dom";

// Each status has its own word and icon, so it never depends on colour alone.
const LOOK = {
  done: { text: "Done", icon: "fa-solid fa-circle-check", tone: "text-emerald-700" },
  in_progress: { text: "In progress", icon: "fa-solid fa-circle-half-stroke", tone: "text-amber-700" },
  next: { text: "Next", icon: "fa-solid fa-arrow-right", tone: "text-[#3D1A78]" },
  todo: { text: "Not started", icon: "fa-regular fa-circle", tone: "text-slate-500" },
};

export function StepList({ testid, title, rows, to, openLabel }) {
  const next = rows.findIndex((r) => r.status !== "done");
  const done = rows.filter((r) => r.status === "done").length;
  return (
    <section data-testid={testid} className="rounded-2xl border border-[#E5E0EE] bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-base font-bold text-slate-900">{title}</h3>
        <span data-testid={`${testid}-count`} className="text-xs font-semibold text-slate-600">{done} of {rows.length} done</span>
      </div>
      <ol className="mt-3 space-y-2">
        {rows.map((row, i) => {
          const key = row.status === "todo" && i === next ? "next" : row.status;
          const look = LOOK[key];
          return (
            <li key={row.label} data-testid={`${testid}-row-${i}`} data-status={key}
              className={`flex min-h-[48px] items-center gap-3 rounded-xl border px-3 py-2 ${key === "next" ? "border-2 border-[#3D1A78] bg-[#F1ECFA]" : "border-[#E5E0EE]"}`}>
              <i className={`${look.icon} w-4 shrink-0 text-center ${look.tone}`} aria-hidden="true"></i>
              <span className="min-w-0 flex-1 text-sm font-semibold text-slate-800">{row.label}</span>
              <span className={`shrink-0 text-xs font-bold ${look.tone}`}>{look.text}</span>
            </li>
          );
        })}
      </ol>
      {to && (
        <Link to={to} data-testid={`${testid}-open`} className="mt-4 inline-flex min-h-[44px] items-center justify-center rounded-full border-2 border-[#3D1A78] px-5 text-sm font-bold text-[#3D1A78] transition-colors hover:bg-[#F1ECFA]">
          {openLabel}
        </Link>
      )}
    </section>
  );
}
