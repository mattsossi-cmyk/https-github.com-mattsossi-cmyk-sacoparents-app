// The parent's private Foundation Statement, with autosave and the optional "Share" step.
// The statement itself is the HTML file in public/foundation/, shown in a same-site frame.
// onShared -> open the Co-Parenting Agreement page after sharing.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { getStatement, getSharePreview, saveStatement, shareStatement } from './api';
import { HoldNotice } from './AgreementHold';

const SAVE_DELAY_MS = 800;

export const SHARED_PARTS = [
  "Your children's initials and ages",
  'Commitments about communication and exchanges',
  'School and counselor positions, and the outside support guidelines',
  'The activities covenant, cost split and activity limit',
  "Each child's 1-year goal",
  'Bullying response steps (not what happened)',
  'Event attendance',
  "Phones, screens and social media rules, including each child's devices",
  'How to handle disagreements, and the review period',
];

function formatDate(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' });
}

export default function FoundationStatementPage({ onShared, hold = false }) {
  const [loaded, setLoaded] = useState(null); // { role, data, sharedAt }
  const [saveStatus, setSaveStatus] = useState('');
  const [signed, setSigned] = useState(false);
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const frameRef = useRef(null);
  const timerRef = useRef(null);
  const pendingRef = useRef(null);
  const savingRef = useRef(Promise.resolve());

  useEffect(() => {
    getStatement()
      .then((res) => {
        setLoaded(res);
        setSigned(Boolean(res.data && res.data.signed_at && res.data.sig_typed));
      })
      .catch((e) => setError(e.message));
  }, []);

  const flush = useCallback(() => {
    clearTimeout(timerRef.current);
    const data = pendingRef.current;
    if (!data) return savingRef.current;
    pendingRef.current = null;
    setSaveStatus('Saving…');
    savingRef.current = saveStatement(data)
      .then((res) => {
        setSaveStatus('Saved');
        setSigned(res.signed);
      })
      .catch(() => {
        pendingRef.current = pendingRef.current || data; // try again with the next change
        setSaveStatus("Couldn't save. Check your connection.");
      });
    return savingRef.current;
  }, []);

  // Save anything still waiting when the parent leaves the page.
  useEffect(() => {
    const onLeave = () => flush();
    window.addEventListener('pagehide', onLeave);
    return () => {
      window.removeEventListener('pagehide', onLeave);
      flush();
    };
  }, [flush]);

  const onFrameLoad = () => {
    const win = frameRef.current && frameRef.current.contentWindow;
    if (!win || !win.FoundationStatement || !loaded) return;
    win.FoundationStatement.setData(loaded.data || {});
    win.document.addEventListener('foundation:change', (e) => {
      pendingRef.current = e.detail;
      clearTimeout(timerRef.current);
      timerRef.current = setTimeout(flush, SAVE_DELAY_MS);
    });
  };

  const openPreview = async () => {
    setError('');
    await flush();
    try {
      setPreview(await getSharePreview());
    } catch (e) {
      setError(e.message);
    }
  };

  const confirmShare = async () => {
    setBusy(true);
    setError('');
    try {
      await shareStatement();
      setPreview(null);
      if (onShared) onShared();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (error && !loaded) return <p className="p-6 text-red-700" role="alert" data-testid="statement-load-error">{error}</p>;
  if (!loaded) return <p className="p-6 text-slate-500" data-testid="statement-loading">Loading your statement…</p>;

  return (
    <div className="flex flex-col gap-4" data-testid="statement-page" data-role={loaded.role}>
      <div className="flex items-center justify-between px-4 pt-4 text-sm text-slate-600">
        <span>Only you can see this statement.</span>
        <span aria-live="polite" data-testid="statement-save-status">{saveStatus}</span>
      </div>

      <iframe
        ref={frameRef}
        title="Foundation Statement"
        src={`/foundation/${loaded.role}-foundation-statement.html?embed=1`}
        onLoad={onFrameLoad}
        data-testid="statement-frame"
        className="w-full border-0"
        style={{ height: '80vh' }}
      />

      <div className="mx-4 mb-6 rounded-xl border border-slate-200 bg-white p-5 shadow-sm" data-testid="statement-share-card">
        <h2 className="text-lg font-bold text-slate-900">Share with your co-parent (optional)</h2>
        {hold && <HoldNotice />}
        {!hold && !signed && (
          <p className="mt-2 text-slate-700">
            Sign your statement at the end of the last section first. Then you can choose to share your proposals
            to start a Co-Parenting Agreement.
          </p>
        )}
        {!hold && signed && (
          <>
            <p className="mt-2 text-slate-700">
              Sharing sends only your proposals for both homes to a draft Co-Parenting Agreement. Everything else in
              your statement stays private.
            </p>
            {loaded.sharedAt && (
              <p className="mt-2 text-sm text-slate-500">
                You shared on {formatDate(loaded.sharedAt)}. Share again to update your proposals in the draft.
              </p>
            )}
            <button
              type="button"
              onClick={openPreview}
              data-testid="statement-share-btn"
              className="mt-4 rounded-md bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700"
            >
              {loaded.sharedAt ? 'Share updated proposals' : 'Share with my co-parent'}
            </button>
          </>
        )}
        {error && <p className="mt-3 text-red-700" role="alert" data-testid="statement-share-error">{error}</p>}
      </div>

      {preview && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4" role="dialog" aria-modal="true" aria-labelledby="share-title" data-testid="statement-share-dialog">
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-6 shadow-xl">
            <h2 id="share-title" className="text-xl font-bold text-slate-900">What will be shared</h2>
            <p className="mt-2 text-slate-700" data-testid="statement-share-count">
              {preview.answersToShare} of your answers from these parts will go into the draft Co-Parenting Agreement:
            </p>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-slate-700">
              {SHARED_PARTS.map((p) => <li key={p}>{p}</li>)}
            </ul>
            <p className="mt-3 font-semibold text-slate-900">Everything else in your statement stays private.</p>
            <p className="mt-1 text-sm text-slate-500">
              That includes your purpose and vision, priorities, each child's needs and current standing, ratings,
              observations, bullying concerns and your support plan.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <button
                type="button"
                disabled={busy}
                onClick={confirmShare}
                data-testid="statement-share-confirm"
                className="rounded-md bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-50"
              >
                {busy ? 'Sharing…' : 'Share'}
              </button>
              <button
                type="button"
                onClick={() => setPreview(null)}
                data-testid="statement-share-cancel"
                className="rounded-md border border-slate-300 px-4 py-2 font-semibold text-slate-800 hover:bg-slate-50"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
