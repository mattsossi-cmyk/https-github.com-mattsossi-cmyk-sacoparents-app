// The shared Co-Parenting Agreement. The page itself is public/foundation/coparenting-agreement.html,
// running in "server mode": every change goes to the API, which checks the rules and saves it.
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { getAgreement, sendAgreementAction, withdrawAgreement } from './api';

const REFRESH_MS = 15000;

export default function CoParentingAgreementPage() {
  const [error, setError] = useState('');
  const frameRef = useRef(null);
  const revRef = useRef(0);
  const viewerRef = useRef(null);

  const agreementApi = () => {
    const win = frameRef.current && frameRef.current.contentWindow;
    return win && win.CoParentingAgreement ? win.CoParentingAgreement : null;
  };

  // Pick up the other parent's changes, but never while this parent is typing.
  const refresh = useCallback(async () => {
    const api = agreementApi();
    if (!api || api.isBusy()) return;
    try {
      const res = await getAgreement();
      if (res.rev !== revRef.current) {
        revRef.current = res.rev;
        api.load(res.agreement, res.viewer);
      }
    } catch (e) {
      // keep showing what we have; the next refresh will try again
    }
  }, []);

  const onFrameLoad = async () => {
    const api = agreementApi();
    if (!api) return;
    api.connect(async (change) => {
      const res = await sendAgreementAction(change); // throws with a message the page shows
      revRef.current = res.rev;
      return res.agreement;
    });
    frameRef.current.contentWindow.document.addEventListener('agreement:withdraw', async () => {
      try {
        await withdrawAgreement();
        revRef.current = 0;
        api.load(null, viewerRef.current);
      } catch (e) {
        setError(e.message);
      }
    });
    try {
      const res = await getAgreement();
      revRef.current = res.rev;
      viewerRef.current = res.viewer;
      api.load(res.agreement, res.viewer);
    } catch (e) {
      setError(e.message);
    }
  };

  useEffect(() => {
    const timer = setInterval(refresh, REFRESH_MS);
    window.addEventListener('focus', refresh);
    return () => {
      clearInterval(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [refresh]);

  return (
    <div className="flex flex-col" data-testid="agreement-page">
      {error && <p className="px-4 pt-4 text-red-700" role="alert" data-testid="agreement-page-error">{error}</p>}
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
