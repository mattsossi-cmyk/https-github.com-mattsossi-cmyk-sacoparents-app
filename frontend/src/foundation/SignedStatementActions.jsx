// Shown once the parent has signed: Print, Download, Share with Align, and the Co-Parenting Agreement step.
import React, { useState } from 'react';
import { CheckCircle2, Download, Printer, Send } from 'lucide-react';

import { AlignShareBox } from './AlignShareBox';
import { downloadFile } from './api';
import { StatementAgreementCta } from './StatementAgreementCta';

const ACTION = 'inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl border px-4 font-bold transition-colors';

export function SignedStatementActions({ role, readiness, sharedAt, flush, onPrint, onShared }) {
  const [alignOpen, setAlignOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const download = async () => {
    setBusy(true);
    setError('');
    try {
      await flush();
      await downloadFile('/foundation-statement/pdf', `${role}s-foundation-statement.pdf`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="mx-4 mb-6 rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm" data-testid="statement-signed-card">
      <h2 className="flex items-center gap-2 text-lg font-extrabold text-slate-900">
        <CheckCircle2 size={22} className="text-emerald-700" aria-hidden="true" /> Your statement is signed
      </h2>
      <p className="mt-1 text-sm text-slate-600">It stays private to you. Changing any answer removes your signature until you sign again.</p>
      <div className="mt-4 grid gap-2 sm:grid-cols-3">
        <button type="button" onClick={onPrint} data-testid="statement-print-btn" className={`${ACTION} border-slate-300 text-slate-800 hover:bg-slate-50`}>
          <Printer size={18} aria-hidden="true" /> Print
        </button>
        <button type="button" onClick={download} disabled={busy} data-testid="statement-download-btn" className={`${ACTION} border-slate-300 text-slate-800 hover:bg-slate-50 disabled:opacity-50`}>
          <Download size={18} aria-hidden="true" /> {busy ? 'Preparing…' : 'Download PDF'}
        </button>
        <button type="button" onClick={() => setAlignOpen((o) => !o)} aria-expanded={alignOpen} data-testid="statement-align-btn" className={`${ACTION} border-purple-300 text-[#3D1A78] hover:bg-purple-50`}>
          <Send size={18} aria-hidden="true" /> Share with Align
        </button>
      </div>
      {error && <p className="mt-2 text-sm font-semibold text-rose-700" role="alert" data-testid="statement-download-error">{error}</p>}
      {alignOpen && <AlignShareBox />}
      <StatementAgreementCta readiness={readiness} sharedAt={sharedAt} flush={flush} onShared={onShared} />
    </section>
  );
}
