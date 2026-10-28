// The signed agreement (and signed amendments) only: stays viewable and downloadable during a hold. Same for both parents.
import React, { useEffect, useState } from 'react';
import { Download, Lock } from 'lucide-react';

import { downloadFile, getSignedAgreement } from './api';

const when = (iso) => (iso ? new Date(iso).toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' }) : '');

function Clauses({ lines }) {
  return (
    <div className="mt-2 space-y-1 text-sm text-[#1A1330]">
      {lines.map(([kind, label, text], i) => {
        if (kind === 'section') return <h4 key={i} className="pt-2 font-bold text-[#3D1A78]">{label}</h4>;
        if (kind === 'sub') return <p key={i} className="font-semibold text-[#6E6787]">{label}</p>;
        if (kind === 'note') return <p key={i} className="rounded-lg bg-purple-50 p-2 font-semibold" data-testid="signed-open-note">{text}</p>;
        return <p key={i}>{label ? <><span className="font-semibold">{label}:</span> {text}</> : `• ${text}`}</p>;
      })}
    </div>
  );
}

function Part({ title, rec, testid }) {
  return (
    <details className="rounded-xl border border-[#E5E0EE] bg-white p-4" data-testid={testid}>
      <summary className="cursor-pointer font-bold text-[#1A1330]">
        {title} <span className="font-normal text-[#6E6787]">· Version ID {rec.versionId} · signed {when(rec.effectiveAt || rec.signedAt)}</span>
      </summary>
      <Clauses lines={rec.lines} />
    </details>
  );
}

function History({ items }) {
  if (!items || !items.length) return null;
  return (
    <>
    <h3 className="text-sm font-bold uppercase tracking-wide text-[#3D1A78]">Agreement history</h3>
    <ol className="space-y-2 border-l-2 border-[#E5E0EE] pl-4" data-testid="agreement-hold-history">
      {items.map((e) => {
        const left = e.openAfter ? `${e.openAfter} ${e.openAfter === 1 ? 'topic' : 'topics'} still being worked out` : 'Every topic signed';
        const what = e.kind === 'agreement'
          ? `Agreement signed by both parents · ${e.topics.length} ${e.topics.length === 1 ? 'topic' : 'topics'}`
          : `Amendment ${e.number} signed by both parents · adds ${e.topics.join(', ')}`;
        return (
          <li key={e.versionId} className="text-sm text-[#1A1330]" data-testid={`agreement-hold-history-${e.kind === 'agreement' ? 'original' : `amendment-${e.number}`}`}>
            <span className="font-bold text-[#3D1A78]">{when(e.at)}</span> · {what}
            <span className="block text-[#6E6787]">Version ID {e.versionId} · {left}</span>
          </li>
        );
      })}
    </ol>
    </>
  );
}

export function SignedAgreementView() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    getSignedAgreement().then(setData).catch(() => setData(null));
  }, []);
  if (!data) return null;
  const last = data.amendments.length ? data.amendments[data.amendments.length - 1] : data.original;
  const download = () =>
    downloadFile('/coparenting-agreement/final.pdf', `co-parenting-agreement-${last.versionId}.pdf`).catch((e) => setError(e.message));
  return (
    <section className="mx-auto mt-5 max-w-xl space-y-3" data-testid="agreement-hold-signed">
      <h2 className="flex items-center gap-2 text-lg font-bold text-[#1A1330]">
        <Lock size={18} className="text-[#3D1A78]" aria-hidden="true" /> Your signed agreement
      </h2>
      <p className="text-sm text-[#4B4567]">What you both signed stays available to read and download. Nothing new can be signed right now.</p>
      <History items={data.history} />
      <Part title="Co-Parenting Agreement" rec={data.original} testid="agreement-hold-signed-original" />
      {data.amendments.map((a) => (
        <Part key={a.number} title={`Amendment ${a.number}`} rec={a} testid={`agreement-hold-signed-amendment-${a.number}`} />
      ))}
      <button type="button" onClick={download} data-testid="agreement-hold-signed-pdf" className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-emerald-700 px-5 font-bold text-white hover:bg-emerald-800">
        <Download size={17} aria-hidden="true" /> Download signed PDF
      </button>
      {error && <p className="text-sm text-rose-700" role="alert" data-testid="agreement-hold-signed-error">{error}</p>}
    </section>
  );
}
