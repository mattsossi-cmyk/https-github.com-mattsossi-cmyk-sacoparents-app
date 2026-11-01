// "From Alignment to Agreement": the start card, then the readiness checklist and what happens next.
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Circle } from 'lucide-react';

import { AgreementStartCard } from './AgreementStartCard';
import { AlignmentBooksCard } from '../components/books/AlignmentBooks';
import { SharePreviewDialog } from './SharePreviewDialog';
import { SHARED_PARTS } from './sharedParts';

const SERIF = { fontFamily: "'Lora', Georgia, serif" };
const STEPS = [
  ['Rough draft.', 'We compare your answers section by section: schedule, holidays, decisions, education, healthcare, communication, expenses, moving and disagreements. Matching answers are marked Agreed; every page reads "DRAFT – not legally binding."'],
  ['Review together.', 'Where your answers differ, both are shown side by side as "Needs discussion". Either of you can comment on a section or propose a change.'],
  ['Both sign off.', "It's final only when you both approve the same numbered version."],
];

function Checklist({ r }) {
  const rows = [
    ['safety', 'Safety check complete', r.safetyCheck],
    ['mine', 'Your Self Journey complete', r.mySelfJourney],
    ['signed', 'Your Foundation Statement signed (your proposals come from it)', r.mySigned],
    ['theirs', r.coParentLinked ? 'Your co-parent has shared their proposals (not needed to start)' : "Your co-parent hasn't joined your case yet (not needed to start)", r.coParentShared],
  ];
  const title = r.state === 'ready' && r.mySigned ? "You're ready to start" : 'Almost there';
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
      {r.state !== 'ready' && <p className="mt-3 text-sm text-[#4B4567]">Finish the safety check and your Self Journey to continue.</p>}
      {!r.mySigned && (
        <p className="mt-3 text-sm text-[#4B4567]">
          <Link to="/foundation-statement" className="font-bold text-[#3D1A78] underline" data-testid="agreement-start-sign-link">Sign your Foundation Statement</Link>{' '}
          first, then come back here.
        </p>
      )}
      {r.coParentLinked && !r.coParentShared && <p className="mt-3 text-sm text-[#4B4567]">Your co-parent can add their proposals at any time. We&rsquo;ll let them know in the app when you start.</p>}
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

export function AgreementStart({ readiness, onShared, onOpen }) {
  const [mode, setMode] = useState(null);
  return (
    <div className="mx-auto flex max-w-xl flex-col gap-5" data-testid="agreement-start" data-state={readiness.state}>
      <AgreementStartCard readiness={readiness} busy={!!mode} onShare={setMode} onOpen={onOpen} />
      {readiness.step !== 'open_agreement' && <Checklist r={readiness} />}
      <NextSteps />
      <AlignmentBooksCard testid="agreement-books" />
      {mode && <SharePreviewDialog mode={mode} onClose={() => setMode(null)} onDone={() => { setMode(null); onShared(); }} />}
    </div>
  );
}
