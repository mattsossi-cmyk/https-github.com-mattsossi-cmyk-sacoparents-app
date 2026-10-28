// "Alignment into Agreement": ready (both parents done), waiting (your part done) or not ready yet.
import React from 'react';
import { Link } from 'react-router-dom';
import { Check, Circle } from 'lucide-react';

import { SHARED_PARTS } from './sharedParts';

const SERIF = { fontFamily: "'Lora', Georgia, serif" };
const STEPS = [
  ['Rough draft.', 'We compare your answers section by section: schedule, holidays, decisions, education, healthcare, communication, expenses, moving and disagreements. Matching answers are marked Agreed; every page reads "DRAFT – not legally binding."'],
  ['Review together.', 'Where your answers differ, both are shown side by side as "Needs discussion". Either of you can comment on a section or propose a change.'],
  ['Both sign off.', "It's final only when you both approve the same numbered version."],
];

function Hero() {
  return (
    <section className="rounded-2xl bg-[#3D1A78] p-5 text-white sm:p-7" data-testid="agreement-start-hero">
      <span className="inline-block rounded-full bg-white/15 px-3 py-1 text-xs font-extrabold uppercase tracking-wider">Your next chapter</span>
      <p className="mt-3 text-xs font-bold uppercase tracking-widest text-purple-200">From Alignment to Agreement</p>
      <h1 className="mt-1 text-3xl font-bold leading-tight sm:text-4xl" style={SERIF}>Create Your Co-Parenting Agreement</h1>
      <p className="mt-2 max-w-md text-purple-100">Turn the work you&rsquo;ve each done into one co-parenting agreement for your child.</p>
      <p className="mt-4 border-t border-white/20 pt-3 text-sm font-bold">Rough draft &rarr; Review together &rarr; Both sign off</p>
    </section>
  );
}

function Checklist({ r }) {
  const rows = [
    ['safety', 'Safety check complete for both of you', r.safetyCheck],
    ['mine', 'Your Self Journey complete', r.mySelfJourney],
    ['theirs', r.coParentLinked ? "Your co-parent's Self Journey complete" : "Your co-parent hasn't joined your case yet", r.coParentSelfJourney],
    ['signed', 'Your Foundation Statement signed (your answers come from it)', r.mySigned],
  ];
  const title = r.state === 'ready' ? "You're both ready" : r.state === 'waiting' ? 'Your part is done' : 'Almost there';
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="agreement-start-checklist">
      <h2 className="text-lg font-extrabold text-[#1A1330]" data-testid="agreement-start-status">{title}</h2>
      <ul className="mt-3 space-y-2">
        {rows.map(([id, text, done]) => (
          <li key={id} className="flex items-center gap-2.5 text-[#1A1330]" data-testid={`agreement-check-${id}`} data-done={done ? 'yes' : 'no'}>
            {done ? (
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-emerald-700 text-white"><Check size={14} aria-hidden="true" /></span>
            ) : (
              <Circle size={24} className="text-slate-300" aria-hidden="true" />
            )}
            <span>{text}</span>
            <span className="sr-only">{done ? '(done)' : '(not yet)'}</span>
          </li>
        ))}
      </ul>
      {r.state === 'waiting' && <p className="mt-3 text-sm text-[#4B4567]">We&rsquo;ll let you know in the app when your co-parent has finished theirs.</p>}
      {r.state !== 'ready' && r.state !== 'waiting' && <p className="mt-3 text-sm text-[#4B4567]">Finish your Self Journey to continue.</p>}
      {r.state === 'ready' && !r.mySigned && (
        <p className="mt-3 text-sm text-[#4B4567]">
          <Link to="/foundation-statement" className="font-bold text-[#3D1A78] underline" data-testid="agreement-start-sign-link">Sign your Foundation Statement</Link>{' '}
          first, then come back here.
        </p>
      )}
    </section>
  );
}

function NextSteps() {
  return (
    <section data-testid="agreement-start-steps">
      <h2 className="text-xs font-extrabold uppercase tracking-widest text-[#4B4567]">What happens next</h2>
      <ol className="mt-2 space-y-2.5">
        {STEPS.map(([b, t], i) => (
          <li key={b} className="flex gap-3 text-[#1A1330]">
            <span className="font-extrabold text-[#3D1A78]">{i + 1}</span>
            <span><strong>{b}</strong> {t}</span>
          </li>
        ))}
      </ol>
      <details className="mt-4 rounded-xl bg-[#F3EFFE] p-4 text-sm text-[#1A1330]" data-testid="agreement-start-shared">
        <summary className="cursor-pointer font-bold">What is shared from your statement</summary>
        <ul className="mt-2 list-disc space-y-1 pl-5">{SHARED_PARTS.map((p) => <li key={p}>{p}</li>)}</ul>
        <p className="mt-2 font-semibold">Everything else in your statement stays private.</p>
      </details>
      <p className="mt-4 text-xs text-[#6E6787]">
        This agreement isn&rsquo;t a court order; if it conflicts with your court order, the court order applies. An agreement may need
        court approval to be enforceable, so consider a legal review before filing it.
      </p>
    </section>
  );
}

export function AgreementStart({ readiness, onCreate, busy, error }) {
  const canCreate = readiness.state === 'ready' && readiness.mySigned;
  return (
    <div className="mx-auto flex max-w-xl flex-col gap-5" data-testid="agreement-start" data-state={readiness.state}>
      <Hero />
      <Checklist r={readiness} />
      <NextSteps />
      {error && <p className="text-sm font-semibold text-rose-700" role="alert" data-testid="agreement-start-error">{error}</p>}
      <button
        type="button"
        onClick={onCreate}
        disabled={!canCreate || busy}
        data-testid="agreement-create-btn"
        className="min-h-[52px] rounded-xl bg-emerald-700 px-5 text-lg font-extrabold text-white transition-colors hover:bg-emerald-800 disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600"
      >
        {busy ? 'Creating…' : 'Create Our Agreement'}
      </button>
      {readiness.state === 'waiting' && (
        <p className="-mt-2 text-center text-sm font-bold text-[#4B4567]" data-testid="agreement-start-waiting">Waiting for your co-parent</p>
      )}
    </div>
  );
}
