// The parent's private Foundation Statement, with autosave. After signing: Print, Download, Share with Align and the
// Co-Parenting Agreement step. The statement itself is the HTML file in public/foundation/, shown in a same-site frame.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { PenLine } from 'lucide-react';

import { getStatement, saveStatement } from './api';
import { fitFrame } from './frameFit';
import { SignedStatementActions } from './SignedStatementActions';

export { SHARED_PARTS } from './sharedParts';

const SAVE_DELAY_MS = 800;

function UnsignedNote({ onGoToSign }) {
  return (
    <section className="mx-4 mb-6 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm" data-testid="statement-share-card">
      <h2 className="text-lg font-bold text-slate-900">When you&rsquo;re ready, sign it</h2>
      <p className="mt-2 text-slate-700">
        Sign your statement in the last section. Then you can print it, download it, share your proposals with Align, or start a
        Co-Parenting Agreement with your co-parent.
      </p>
      <button type="button" onClick={onGoToSign} data-testid="statement-go-to-sign" className="mt-4 inline-flex min-h-[44px] items-center gap-2 rounded-xl border border-slate-300 px-4 font-bold text-slate-800 transition-colors hover:bg-slate-50">
        <PenLine size={17} aria-hidden="true" /> Go to the signing section
      </button>
    </section>
  );
}

export default function FoundationStatementPage({ readiness, onShared }) {
  const [loaded, setLoaded] = useState(null); // { role, data, sharedAt }
  const [saveStatus, setSaveStatus] = useState('');
  const [signed, setSigned] = useState(false);
  const [error, setError] = useState('');

  const frameRef = useRef(null);
  const timerRef = useRef(null);
  const pendingRef = useRef(null);
  const savingRef = useRef(Promise.resolve());
  const unfitRef = useRef(() => {});

  useEffect(() => {
    getStatement()
      .then((res) => {
        setLoaded(res);
        setSigned(Boolean(res.data && res.data.signed_at && res.data.sig_typed));
      })
      .catch((e) => setError(e.message));
    return () => unfitRef.current();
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

  const frameApi = () => frameRef.current && frameRef.current.contentWindow && frameRef.current.contentWindow.FoundationStatement;

  const onFrameLoad = () => {
    const win = frameRef.current && frameRef.current.contentWindow;
    if (!win || !win.FoundationStatement || !loaded) return;
    win.FoundationStatement.setData(loaded.data || {});
    if (loaded.lastSigned && win.FoundationStatement.setBaseline) win.FoundationStatement.setBaseline(loaded.lastSigned);
    win.document.addEventListener('foundation:change', (e) => {
      pendingRef.current = e.detail;
      clearTimeout(timerRef.current);
      timerRef.current = setTimeout(flush, SAVE_DELAY_MS);
    });
    unfitRef.current();
    unfitRef.current = fitFrame(frameRef.current);
  };

  const print = async () => {
    await flush();
    if (frameApi()) frameApi().print();
  };
  const goToSign = () => {
    const fs = frameApi();
    if (fs) fs.goTo(fs.lastSection());
  };
  const editResign = () => {
    const fs = frameApi();
    if (!fs) return;
    fs.unlock(); // removes the signature and queues the save
    setSigned(false);
    flush();
    fs.goTo(0);
  };

  if (error && !loaded) return <p className="p-6 text-red-700" role="alert" data-testid="statement-load-error">{error}</p>;
  if (!loaded) return <p className="p-6 text-slate-500" data-testid="statement-loading">Loading your statement…</p>;

  return (
    <div className="flex flex-col gap-4" data-testid="statement-page" data-role={loaded.role} data-signed={signed ? 'yes' : 'no'}>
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

      {signed ? (
        <SignedStatementActions role={loaded.role} readiness={readiness} sharedAt={loaded.sharedAt} flush={flush} onPrint={print} onShared={onShared} onEditResign={editResign} />
      ) : (
        <UnsignedNote onGoToSign={goToSign} />
      )}
    </div>
  );
}
