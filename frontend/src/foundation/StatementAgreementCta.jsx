// After signing: the agreement step that fits where the family is (start, add my answers, open, waiting or hold).
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Handshake } from 'lucide-react';

import { HoldNotice } from './AgreementHold';
import { SharePreviewDialog } from './SharePreviewDialog';

const BTN = 'inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl px-5 font-extrabold transition-colors sm:w-auto';
const GREEN = `${BTN} bg-emerald-700 text-white hover:bg-emerald-800`;

function Waiting({ text, testid }) {
  return (
    <>
      <button type="button" disabled data-testid="statement-agreement-start-disabled" className={`${BTN} cursor-not-allowed bg-slate-200 text-slate-500`}>
        Start our Agreement
      </button>
      <p className="mt-2 text-sm text-slate-600" data-testid={testid}>{text}</p>
    </>
  );
}

function Body({ readiness, sharedAt, open }) {
  const r = readiness;
  if (r.state === 'hold') return <HoldNotice />;
  if (r.state === 'not_set_up') {
    return (
      <p className="text-sm text-slate-700" data-testid="statement-agreement-not-set-up">
        Your agreement opens once you&rsquo;re linked to a case with your co-parent. Check your{' '}
        <Link to="/case-settings" className="font-bold text-[#3D1A78] underline">case settings</Link>.
      </p>
    );
  }
  if (r.hasAgreement && sharedAt) {
    return (
      <div className="flex flex-col gap-2 sm:flex-row">
        <Link to="/coparenting-agreement" data-testid="statement-agreement-open" className={GREEN}>
          Open our Agreement <ArrowRight size={18} aria-hidden="true" />
        </Link>
        <button type="button" onClick={() => open('update')} data-testid="statement-agreement-update" className={`${BTN} border border-slate-300 text-slate-800 hover:bg-slate-50`}>
          Share updated answers
        </button>
      </div>
    );
  }
  if (r.hasAgreement) {
    return (
      <>
        <p className="mb-3 text-sm text-slate-700">Your co-parent started your agreement. Add your answers so they can be compared with theirs.</p>
        <button type="button" onClick={() => open('add')} data-testid="statement-agreement-add" className={GREEN}>Add my answers to our Agreement</button>
      </>
    );
  }
  if (r.state === 'ready') {
    return (
      <button type="button" onClick={() => open('start')} data-testid="statement-agreement-start" className={GREEN}>
        Start our Agreement <ArrowRight size={18} aria-hidden="true" />
      </button>
    );
  }
  if (r.state === 'waiting') return <Waiting text="Waiting for your co-parent to finish the safety check and their Self Journey." testid="statement-share-waiting" />;
  return <Waiting text="Finish the safety check and your Self Journey first." testid="statement-share-not-ready" />;
}

export function StatementAgreementCta({ readiness, sharedAt, flush, onShared }) {
  const [mode, setMode] = useState(null);
  if (!readiness) return null;
  return (
    <div className="mt-5 border-t border-slate-200 pt-5" data-testid="statement-agreement-cta" data-state={readiness.state}>
      <h3 className="flex items-center gap-2 font-extrabold text-slate-900">
        <Handshake size={18} className="text-emerald-700" aria-hidden="true" /> Co-Parenting Agreement
      </h3>
      <p className="mb-3 mt-1 text-sm text-slate-600">Only your proposals for both homes are compared. Everything else stays private.</p>
      <Body readiness={readiness} sharedAt={sharedAt} open={setMode} />
      {mode && <SharePreviewDialog mode={mode} flush={flush} onClose={() => setMode(null)} onDone={onShared} />}
    </div>
  );
}
