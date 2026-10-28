// Shown after the parent finishes the last Self Journey assessment.
// onStart -> open the Foundation Statement page; onSkip -> back to the Self Journey page.
import React from 'react';

export default function SelfJourneyFinish({ onStart, onSkip }) {
  return (
    <div className="mx-auto max-w-xl px-4 py-10" data-testid="sj-finish">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-xs font-bold uppercase tracking-wider text-amber-600">Self Journey complete</p>
        <h1 className="mt-2 text-2xl font-bold text-slate-900">Prepare your Foundation Statement</h1>
        <p className="mt-3 text-slate-700">
          Put your goals and commitments for your children in writing. It's optional, and it stays private:
          your co-parent never sees it.
        </p>
        <p className="mt-3 text-slate-700">
          When you're done, you can choose to share just your proposals for both homes to start a
          Co-Parenting Agreement together.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={onStart}
            data-testid="sj-finish-start"
            className="rounded-md bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700"
          >
            Start my statement
          </button>
          <button
            type="button"
            onClick={onSkip}
            data-testid="sj-finish-skip"
            className="rounded-md border border-slate-300 px-4 py-2 font-semibold text-slate-800 hover:bg-slate-50"
          >
            Skip for now
          </button>
        </div>
        <p className="mt-4 text-sm text-slate-500">You can start it later from your Self Journey page.</p>
      </div>
    </div>
  );
}
