// "From Alignment to Agreement" card: both shared, first to share, co-parent started it, statement not signed, or open.
import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';

const SERIF = { fontFamily: "'Lora', Georgia, serif" };
const INTRO = {
  both: "You've each shared your perspectives through your Foundation Statements. Now you have the opportunity to bring those perspectives together.",
  other: "You've shared your perspective through your Foundation Statement. Now you have the opportunity to bring your co-parent's perspective together with yours. They can add their proposals at any time.",
  finish: "Your perspective comes from your Foundation Statement. Once it's signed, you have the opportunity to bring your co-parent's perspective together with yours.",
};
const PRIMARY = 'inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-[#3D1A78] px-5 font-extrabold text-white transition-colors hover:bg-[#2D105E] disabled:cursor-not-allowed disabled:bg-slate-300 disabled:text-slate-600 sm:w-auto';
const SECONDARY = 'inline-flex min-h-[48px] w-full items-center justify-center rounded-xl border border-[#CFC6E3] bg-white px-5 font-bold text-[#3D1A78] transition-colors hover:bg-[#F7F4FD] sm:w-auto';

const CARD = { finish_statement: 'finish', add_mine: 'add', open_agreement: 'open' };

export function startState(r) {
  // Agreement already started but this parent hasn't signed: ask them to sign first (they can still open it).
  if (r.step === 'open_agreement' && !r.mySigned && !r.myShared) return 'finish';
  return CARD[r.step] || (r.coParentShared ? 'both' : 'first');
}

function introFor(s, r) {
  if (s === 'finish') return INTRO.finish;
  return s === 'both' || s === 'add' || r.coParentShared ? INTRO.both : INTRO.other;
}

function openText(r) {
  if (r.agreementStatus === 'in_effect') return 'Your Co-Parenting Agreement is signed by both parents and in effect.';
  const n = r.needsResponse;
  return n ? `Your proposed agreement has ${n} item${n === 1 ? '' : 's'} waiting for you.` : 'Your proposed agreement is waiting on your co-parent.';
}

function Equation() {
  const tile = 'flex min-h-[56px] flex-1 items-center justify-center rounded-xl border-2 p-2.5 text-center font-bold sm:min-h-[76px]';
  const sign = 'flex items-center justify-center text-2xl font-bold text-[#3D1A78]';
  return (
    <div className="mt-5 flex flex-col gap-2 sm:flex-row" aria-label="Mother's Foundation plus Father's Foundation equals a Proposed Co-Parenting Agreement" data-testid="agreement-start-equation">
      <div className={`${tile} border-[#E5E0EE] text-[#1A1330]`}>Mother&rsquo;s Foundation</div>
      <span className={sign} aria-hidden="true">+</span>
      <div className={`${tile} border-[#E5E0EE] text-[#1A1330]`}>Father&rsquo;s Foundation</div>
      <span className={sign} aria-hidden="true">=</span>
      <div className={`${tile} border-[#3D1A78] bg-[#F3EFFE] text-[#3D1A78]`}>Proposed Co-Parenting Agreement</div>
    </div>
  );
}

function Actions({ s, r, busy, onShare, onOpen }) {
  const navigate = useNavigate();
  const skip = <button type="button" onClick={() => navigate('/self-journey')} className={SECONDARY} data-testid="agreement-start-skip">Skip for now</button>;
  if (s === 'open') {
    return (
      <>
        <p className="w-full text-[#1A1330]" data-testid="agreement-start-open-text">{openText(r)}</p>
        <button type="button" onClick={onOpen} className={PRIMARY} data-testid="agreement-start-open">Open Our Co-Parenting Agreement <ArrowRight size={18} aria-hidden="true" /></button>
      </>
    );
  }
  if (s === 'finish') {
    return (
      <>
        <p className="w-full text-[#1A1330]" data-testid="agreement-start-finish-text">Sign your Foundation Statement first, then come back to this step.</p>
        <Link to="/foundation-statement" className={PRIMARY} data-testid="agreement-start-finish">Finish my Foundation Statement <ArrowRight size={18} aria-hidden="true" /></Link>
        {r.hasAgreement && <button type="button" onClick={onOpen} className={SECONDARY} data-testid="agreement-start-open-secondary">Open Our Co-Parenting Agreement</button>}
        {skip}
      </>
    );
  }
  const add = s === 'add';
  const canStart = r.state === 'ready';
  return (
    <>
      {add && <p className="w-full text-[#1A1330]" data-testid="agreement-start-add-text">Your co-parent has already started a proposed agreement. Add your proposals so both perspectives are compared.</p>}
      <button type="button" onClick={() => onShare(add ? 'add' : 'start')} disabled={!canStart || busy} className={PRIMARY}
        data-testid={add ? 'agreement-start-add' : 'agreement-create-btn'}>
        {add ? 'Add My Proposals' : 'Create Our Co-Parenting Agreement'}
      </button>
      {add && <button type="button" onClick={onOpen} className={SECONDARY} data-testid="agreement-start-open-secondary">Open Our Co-Parenting Agreement</button>}
      {skip}
      {!canStart && <p className="w-full text-sm font-semibold text-[#4B4567]" data-testid="agreement-start-not-ready">Finish the steps below first.</p>}
    </>
  );
}

export function AgreementStartCard({ readiness, busy, onShare, onOpen }) {
  const s = startState(readiness);
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5 shadow-sm sm:p-7" data-testid="agreement-start-card" data-start={s}>
      <div className="flex flex-wrap items-center gap-2.5">
        <span className="text-xs font-extrabold uppercase tracking-widest text-[#3D1A78]">From Alignment to Agreement</span>
        <span className="rounded-full bg-[#F3EFFE] px-2.5 py-0.5 text-xs font-bold text-[#4B4567]" data-testid="agreement-start-optional">Optional</span>
      </div>
      <h1 className="mt-2 text-3xl font-bold leading-tight text-[#3D1A78] sm:text-4xl" style={SERIF}>Create Your Co-Parenting Agreement</h1>
      <p className="mt-3 text-[#1A1330]" data-testid="agreement-start-intro">{introFor(s, readiness)}</p>
      <p className="mt-3 text-[#4B4567]">
        SA CoParents can compare the proposals you each share, identify areas of agreement, highlight differences, and help you develop a
        child-focused Co-Parenting Agreement.
      </p>
      <Equation />
      <div className="mt-5 space-y-2 rounded-xl bg-[#F3EFFE] p-4 text-sm text-[#1A1330]" data-testid="agreement-start-note">
        <p className="font-bold">Both parents review and approve any proposed agreement. Differences are not treated as agreements.</p>
        <p>Only the proposals for both homes are compared. The rest of each Foundation Statement stays private.</p>
        <p>A Co-Parenting Agreement is not a legal agreement or court order, and it isn&rsquo;t meant to be legally binding. If it conflicts with your court order, the court order applies.</p>
      </div>
      <div className="mt-6 flex flex-col flex-wrap gap-3 sm:flex-row sm:items-center" data-testid="agreement-start-actions">
        <Actions s={s} r={readiness} busy={busy} onShare={onShare} onOpen={onOpen} />
      </div>
      {s !== 'open' && (
        <p className="mt-4 text-sm text-[#6E6787]" data-testid="agreement-start-later">
          You can come back anytime with the &ldquo;{s === 'add' ? 'Add My Proposals' : 'Create Our Co-Parenting Agreement'}&rdquo; button on your Self Journey page.
        </p>
      )}
    </section>
  );
}
