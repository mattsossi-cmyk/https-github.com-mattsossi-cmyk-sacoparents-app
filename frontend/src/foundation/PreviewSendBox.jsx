// Test parents only: send the proposals they chose to share to the preview, after seeing exactly what goes.
import React, { useCallback, useEffect, useState } from 'react';

import { getPreviewSubmit, sendPreviewSubmit } from './api';

const shown = (v) => (v === true ? 'yes' : String(v));

export function PreviewSendBox() {
  const [info, setInfo] = useState(null);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const load = useCallback(() => getPreviewSubmit().then(setInfo).catch(() => setInfo(null)), []);
  useEffect(() => {
    load();
  }, [load]);
  if (!info || !info.available) return null;

  const open = async () => {
    setMsg('');
    const fresh = await getPreviewSubmit().catch(() => null);
    if (fresh) setInfo(fresh);
    setConfirming(true);
  };
  const send = async () => {
    setBusy(true);
    try {
      await sendPreviewSubmit();
      setMsg('Sent to the preview.');
      setConfirming(false);
      load();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };
  const answers = Object.entries(info.preview.statement.answers).filter(([, v]) => v !== '' && v !== false && v != null);

  return (
    <section className="mx-4 mb-6 rounded-xl border border-dashed border-amber-400 bg-amber-50 p-5" data-testid="preview-send-box">
      <h2 className="text-lg font-bold text-slate-900">Send to the preview (test parents only)</h2>
      <p className="mt-1 text-sm text-slate-700">Sends only the proposals you can share, for test case {info.preview.case}. Nothing private is sent.</p>
      {info.sentAt && <p className="mt-1 text-xs text-slate-500" data-testid="preview-send-last">Last sent {new Date(info.sentAt).toLocaleString()}.</p>}
      {!confirming ? (
        <button type="button" onClick={open} data-testid="preview-send-open" className="mt-3 rounded-md bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700">
          Send my proposals to the preview
        </button>
      ) : (
        <div className="mt-3" data-testid="preview-send-confirm">
          {!info.signed && <p className="text-sm font-semibold text-rose-700">Please sign your Foundation Statement first.</p>}
          {!info.configured && <p className="text-sm font-semibold text-rose-700">Sending to the preview isn&rsquo;t set up yet.</p>}
          <p className="text-sm font-semibold text-slate-900">Exactly what will be sent ({info.preview.parent}):</p>
          <ul className="mt-1 max-h-56 overflow-y-auto rounded-md bg-white p-3 text-xs text-slate-700" data-testid="preview-send-list">
            {answers.length ? answers.map(([k, v]) => <li key={k}><strong>{k}</strong>: {shown(v)}</li>) : <li>No proposals filled in yet.</li>}
          </ul>
          <div className="mt-3 flex flex-wrap gap-3">
            <button type="button" onClick={send} disabled={busy || !info.signed || !info.configured} data-testid="preview-send-confirm-btn" className="rounded-md bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-700 disabled:opacity-50">
              {busy ? 'Sending…' : 'Send'}
            </button>
            <button type="button" onClick={() => setConfirming(false)} data-testid="preview-send-cancel" className="rounded-md border border-slate-300 px-4 py-2 font-semibold text-slate-800 hover:bg-white">
              Cancel
            </button>
          </div>
        </div>
      )}
      {msg && <p className="mt-2 text-sm text-slate-700" role="status" data-testid="preview-send-msg">{msg}</p>}
    </section>
  );
}
