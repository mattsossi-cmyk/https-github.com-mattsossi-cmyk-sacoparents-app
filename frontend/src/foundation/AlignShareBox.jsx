// Share with Align: sends only this parent's proposals (never the private parts), using their own Align invitation code.
import React, { useCallback, useEffect, useState } from 'react';

import { AlignCodeBox } from '../components/foundation/AlignCodeBox';
import { getStatementAlign, sendStatementAlign } from './api';

export function AlignShareBox() {
  const [info, setInfo] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const load = useCallback(() => getStatementAlign().then(setInfo).catch((e) => setMsg(e.message)), []);
  useEffect(() => {
    load();
  }, [load]);

  const send = async () => {
    setBusy(true);
    setMsg('');
    try {
      await sendStatementAlign();
      setMsg('Shared with Align.');
      load();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!info) return <p className="mt-4 text-sm text-slate-500" data-testid="statement-align-loading">{msg || 'Loading…'}</p>;
  return (
    <div className="mt-4 space-y-3 rounded-xl border border-purple-200 bg-purple-50/60 p-4" data-testid="statement-align-box">
      <h3 className="font-extrabold text-[#1A1330]">Share with SA CoParents Align</h3>
      <p className="text-sm text-slate-700">
        Only your {info.answersToShare} proposals for both homes are sent. Everything else in your statement stays private.
      </p>
      <p className="text-xs text-slate-600">{info.whoSees}</p>
      {!info.sendingOn && (
        <p className="rounded-lg bg-white px-3 py-2 text-sm font-semibold text-amber-800" data-testid="statement-align-off">
          Sharing with Align isn&rsquo;t switched on yet, so nothing can be sent right now.
        </p>
      )}
      <AlignCodeBox hasToken={info.hasToken} onChange={(has) => setInfo((i) => ({ ...i, hasToken: has }))} prefix="statement" />
      {info.sharedAt && (
        <p className="text-xs text-slate-600" data-testid="statement-align-last">Last shared {new Date(info.sharedAt).toLocaleString()}.</p>
      )}
      <button
        type="button"
        onClick={send}
        disabled={busy || !info.sendingOn || !info.hasToken}
        data-testid="statement-align-send"
        className="min-h-[44px] w-full rounded-xl bg-[#3D1A78] px-5 font-bold text-white transition-colors hover:bg-[#2A0F5F] disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
      >
        {busy ? 'Sharing…' : 'Share my proposals with Align'}
      </button>
      {msg && <p className="text-sm text-slate-700" role="status" data-testid="statement-align-msg">{msg}</p>}
    </div>
  );
}
