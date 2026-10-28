// The shared Co-Parenting Agreement. The page itself is public/foundation/coparenting-agreement.html,
// running in "server mode": every change goes to the API, which checks the rules and saves it.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download } from 'lucide-react';

import { downloadFile, getAgreement, sendAgreementAction, shareStatement, withdrawAgreement } from './api';
import { fitFrame } from './frameFit';

const REFRESH_MS = 15000;
const finalName = (id) => `co-parenting-agreement-${id}.pdf`;
const lastSignedId = (a) => {
  const parts = [a && a.original, ...((a && a.amendments) || [])].filter(Boolean);
  return parts.length ? parts[parts.length - 1].versionId : '';
};

function FinalBar({ view, onDownload }) {
  const a = view.agreement;
  const n = (a.amendments || []).length;
  return (
    <div className="mx-3 mb-3 flex flex-col gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-[#1A1330] sm:flex-row sm:items-center sm:justify-between" data-testid="agreement-final-bar">
      <span>
        <strong>Signed by both parents.</strong> Version ID {a.original ? a.original.versionId : a.version} is locked
        {n ? `, with ${n} signed amendment${n === 1 ? '' : 's'}` : ''}.
        {view.openTopics ? <span className="block" data-testid="agreement-final-open-topics">{view.signing && view.signing.note}</span> : null}
        {view.signing && view.signing.kind === 'amendment' && (
          <span className="block font-bold text-[#3D1A78]" data-testid="agreement-amendment-ready">An amendment is ready to sign below.</span>
        )}
      </span>
      <button type="button" onClick={onDownload} data-testid="agreement-final-pdf-btn" className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl bg-emerald-700 px-4 font-bold text-white hover:bg-emerald-800">
        <Download size={17} aria-hidden="true" /> Download final PDF
      </button>
    </div>
  );
}

function AddMyAnswers({ mySigned, onAdd, busy }) {
  return (
    <div className="mx-3 mb-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-[#1A1330]" data-testid="agreement-add-answers">
      <p className="font-bold">Your answers aren&rsquo;t in the draft yet.</p>
      <p className="mt-1">Add the proposals from your signed Foundation Statement so they can be compared with your co-parent&rsquo;s. You can also respond to each item directly.</p>
      {mySigned ? (
        <button type="button" onClick={onAdd} disabled={busy} data-testid="agreement-add-answers-btn" className="mt-3 min-h-[44px] rounded-xl bg-emerald-700 px-4 font-bold text-white hover:bg-emerald-800 disabled:opacity-50">
          {busy ? 'Adding…' : 'Add my answers'}
        </button>
      ) : (
        <Link to="/foundation-statement" data-testid="agreement-add-answers-sign" className="mt-3 inline-block font-bold text-[#3D1A78] underline">Sign my Foundation Statement first</Link>
      )}
    </div>
  );
}

export default function CoParentingAgreementPage({ readiness, onWithdrawn }) {
  const [error, setError] = useState('');
  const [view, setView] = useState(null);
  const [busy, setBusy] = useState(false);
  const frameRef = useRef(null);
  const revRef = useRef(0);
  const viewerRef = useRef(null);
  const versionRef = useRef('');
  const firstRef = useRef(true);
  const unfitRef = useRef(() => {});

  const agreementApi = () => {
    const win = frameRef.current && frameRef.current.contentWindow;
    return win && win.CoParentingAgreement ? win.CoParentingAgreement : null;
  };
  const show = useCallback((res) => {
    const api = agreementApi();
    revRef.current = res.rev;
    viewerRef.current = res.viewer;
    versionRef.current = lastSignedId(res.agreement);
    setView(res);
    if (api) api.load(res.agreement, res.viewer, res);
    if (firstRef.current) {
      firstRef.current = false;
      window.scrollTo(0, 0);
      setTimeout(() => window.scrollTo(0, 0), 400);
    }
  }, []);

  // Pick up the other parent's changes, but never while this parent is typing.
  const refresh = useCallback(async () => {
    const api = agreementApi();
    if (!api || api.isBusy()) return;
    try {
      const res = await getAgreement();
      if (res.rev !== revRef.current) show(res);
    } catch (e) {
      // keep showing what we have; the next refresh will try again
    }
  }, [show]);

  const downloadFinal = async () => {
    setError('');
    try {
      await downloadFile('/coparenting-agreement/final.pdf', finalName(versionRef.current));
    } catch (e) {
      setError(e.message);
    }
  };

  const onFrameLoad = async () => {
    const api = agreementApi();
    if (!api) return;
    api.connect(async (change) => {
      const res = await sendAgreementAction(change); // throws with a message the page shows
      revRef.current = res.rev;
      versionRef.current = lastSignedId(res.agreement);
      setView(res);
      return res;
    });
    const doc = frameRef.current.contentWindow.document;
    doc.addEventListener('agreement:withdraw', async () => {
      try {
        await withdrawAgreement();
        revRef.current = 0;
        api.load(null, viewerRef.current);
        if (onWithdrawn) onWithdrawn();
      } catch (e) {
        setError(e.message);
      }
    });
    doc.addEventListener('agreement:final-pdf', () => downloadFinal());
    doc.addEventListener('agreement:mediator-pdf', () =>
      downloadFile('/coparenting-agreement/mediator-handout.pdf', 'topics-for-our-mediator.pdf').catch((e) => setError(e.message)));
    unfitRef.current();
    unfitRef.current = fitFrame(frameRef.current);
    try {
      show(await getAgreement());
    } catch (e) {
      setError(e.message);
    }
  };

  const addAnswers = async () => {
    setBusy(true);
    setError('');
    try {
      await shareStatement();
      show(await getAgreement());
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const timer = setInterval(refresh, REFRESH_MS);
    window.addEventListener('focus', refresh);
    return () => {
      clearInterval(timer);
      window.removeEventListener('focus', refresh);
      unfitRef.current();
    };
  }, [refresh]);

  const a = view && view.agreement;
  return (
    <div className="flex flex-col" data-testid="agreement-page" data-status={a ? a.status : 'none'} data-version={a ? a.version : ''}>
      {error && <p className="px-4 pb-3 text-red-700" role="alert" data-testid="agreement-page-error">{error}</p>}
      {a && a.status === 'draft' && !a.sharedBy[view.viewer] && (
        <AddMyAnswers mySigned={readiness && readiness.mySigned} onAdd={addAnswers} busy={busy} />
      )}
      {a && a.status === 'in_effect' && <FinalBar view={view} onDownload={downloadFinal} />}
      <iframe
        ref={frameRef}
        title="Co-Parenting Agreement"
        src="/foundation/coparenting-agreement.html"
        onLoad={onFrameLoad}
        data-testid="agreement-frame"
        className="w-full border-0"
        style={{ height: '90vh' }}
      />
    </div>
  );
}
