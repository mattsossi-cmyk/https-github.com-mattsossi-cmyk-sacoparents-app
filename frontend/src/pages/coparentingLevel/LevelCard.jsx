import React from "react";
import { Link } from "react-router-dom";

const CARD = "rounded-2xl border border-[#E5E0EE] bg-white p-5 shadow-sm";
const BUTTON = "mt-4 inline-flex min-h-[48px] items-center justify-center rounded-full bg-[#3D1A78] px-5 text-sm font-bold text-white transition-colors hover:bg-[#2A0F5F]";
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-");
export const day = (iso) => new Date(iso).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });

export function Notice({ testid, title, to, onAction, action, children }) {
  return (
    <section data-testid={testid} className={`${CARD} mt-6 max-w-xl`}>
      <h2 className="text-lg font-bold text-slate-900">{title}</h2>
      <p className="mt-1 text-sm leading-relaxed text-slate-600">{children}</p>
      {to
        ? <Link to={to} data-testid={`${testid}-action`} className={BUTTON}>{action}</Link>
        : <button type="button" onClick={onAction} data-testid={`${testid}-action`} className={BUTTON}>{action}</button>}
    </section>
  );
}

function Scale({ levels, current }) {
  return (
    <ol data-testid="cpl-scale" aria-label="Co-Parenting Assessment levels, lowest to highest" className="mt-4 grid gap-2 sm:grid-cols-3">
      {levels.map((name) => {
        const on = name === current;
        return (
          <li key={name} data-testid={`cpl-scale-${slug(name)}`} aria-current={on ? "true" : undefined}
            className={`flex min-h-[56px] flex-col justify-center rounded-xl px-3 py-2 text-sm ${on ? "border-2 border-[#3D1A78] bg-[#F1ECFA] font-extrabold text-[#3D1A78]" : "border border-[#E5E0EE] text-slate-600"}`}>
            <span>{name}</span>
            {on && (
              <span data-testid="cpl-scale-marker" className="mt-0.5 text-xs font-bold">
                <i className="fa-solid fa-check mr-1" aria-hidden="true"></i>
                Your level
              </span>
            )}
          </li>
        );
      })}
    </ol>
  );
}

export function LevelCard({ levels, latest, previous }) {
  if (!latest) {
    return (
      <section data-testid="cpl-empty" className={CARD}>
        <h2 className="text-lg font-bold text-slate-900">No level yet</h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">
          Your level shows here after you complete the Co-Parenting Assessment. It is Step 3 of the Self Journey, and it is also on the Court Ordered Path page.
        </p>
        <Link to="/self-journey" data-testid="cpl-empty-open" className={BUTTON}>Open Self Journey</Link>
      </section>
    );
  }
  return (
    <section data-testid="cpl-current" className={CARD}>
      <h2 className="text-[0.6875rem] font-bold uppercase tracking-wider text-[#5B3FA0]">Your current level</h2>
      <p data-testid="cpl-current-level" className="mt-1 text-3xl font-extrabold leading-tight text-[#3D1A78]">{latest.level}</p>
      <p className="mt-1 text-sm text-slate-600">
        From your most recent Co-Parenting Assessment, completed <span data-testid="cpl-current-date">{day(latest.date)}</span>.
      </p>
      {previous && levels.indexOf(latest.level) > levels.indexOf(previous.level) && (
        <p data-testid="cpl-level-up" className="mt-3 flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm font-semibold leading-relaxed text-emerald-900">
          <i className="fa-solid fa-arrow-trend-up mt-1 shrink-0" aria-hidden="true"></i>
          <span>You moved up from {previous.level} to {latest.level} since your assessment on {day(previous.date)}. Small steps add up.</span>
        </p>
      )}
      <Scale levels={levels} current={latest.level} />
    </section>
  );
}

export function HistoryCard({ history }) {
  if (!history.length) return null;
  return (
    <section data-testid="cpl-history" className={CARD}>
      <h2 className="text-base font-bold text-slate-900">Your assessments</h2>
      <p className="mt-0.5 text-xs text-slate-600">Each completed Co-Parenting Assessment, newest first.</p>
      <ol className="mt-3 space-y-2">
        {history.map((row, i) => (
          <li key={row.date} data-testid={`cpl-history-row-${i}`} className="flex min-h-[48px] flex-wrap items-center justify-between gap-x-3 gap-y-0.5 rounded-xl border border-[#E5E0EE] px-3 py-2">
            <span className="text-sm text-slate-700">
              <span data-testid={`cpl-history-date-${i}`}>{day(row.date)}</span>
              {i === 0 && <span className="ml-2 rounded-full bg-[#F1ECFA] px-2 py-0.5 text-[0.6875rem] font-bold text-[#3D1A78]">Most recent</span>}
            </span>
            <span data-testid={`cpl-history-level-${i}`} className="text-sm font-bold text-slate-900">{row.level}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
