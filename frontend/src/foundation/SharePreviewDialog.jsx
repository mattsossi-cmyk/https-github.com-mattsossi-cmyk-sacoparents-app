// Shows exactly what goes into the Co-Parenting Agreement before a parent shares (start, add or update).
import React, { useEffect, useState } from 'react';

import { getSharePreview, shareStatement } from './api';
import { PRIVATE_PARTS, SHARED_PARTS } from './sharedParts';

const CONFIRM = { start: 'Share and continue', add: 'Share and continue', update: 'Share updated answers' };

export function SharePreviewDialog({ mode, flush, onClose, onDone }) {
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.resolve(flush && flush())
      .then(getSharePreview)
      .then(setPreview)
      .catch((e) => setError(e.message));
  }, [flush]);

  const confirm = async () => {
    setBusy(true);
    setError('');
    try {
      await shareStatement();
      onDone();
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-3 sm:items-center" role="dialog" aria-modal="true" aria-labelledby="share-title" data-testid="statement-share-dialog">
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white p-6 shadow-xl">
        <h2 id="share-title" className="text-xl font-bold text-slate-900">What goes into your agreement</h2>
        {preview && (
          <p className="mt-2 text-slate-700" data-testid="statement-share-count">
            {preview.answersToShare} of your answers from these parts will be compared with your co-parent&rsquo;s:
          </p>
        )}
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-700">
          {SHARED_PARTS.map((p) => <li key={p}>{p}</li>)}
        </ul>
        <p className="mt-3 font-semibold text-slate-900">Everything else in your statement stays private.</p>
        <p className="mt-1 text-sm text-slate-500">{PRIVATE_PARTS}</p>
        {error && <p className="mt-3 text-sm font-semibold text-rose-700" role="alert" data-testid="statement-share-error">{error}</p>}
        <div className="mt-6 flex flex-col gap-3 sm:flex-row">
          <button type="button" disabled={busy || !preview} onClick={confirm} data-testid="statement-share-confirm" className="min-h-[48px] rounded-xl bg-emerald-700 px-5 font-bold text-white transition-colors hover:bg-emerald-800 disabled:opacity-50">
            {busy ? 'Working…' : CONFIRM[mode]}
          </button>
          <button type="button" onClick={onClose} data-testid="statement-share-cancel" className="min-h-[48px] rounded-xl border border-slate-300 px-5 font-bold text-slate-800 transition-colors hover:bg-slate-50">
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
