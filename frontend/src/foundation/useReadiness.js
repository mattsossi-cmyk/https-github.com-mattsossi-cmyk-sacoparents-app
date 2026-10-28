import { useCallback, useEffect, useState } from 'react';

import { getReadiness } from './api';

// Whether this family's Co-Parenting Agreement can start: ready | not_ready | hold | not_set_up.
export function useReadiness() {
  const [readiness, setReadiness] = useState(null);
  const [error, setError] = useState('');
  const reload = useCallback(
    () =>
      getReadiness()
        .then((r) => {
          setReadiness(r);
          setError('');
        })
        .catch((e) => setError(e.message)),
    []
  );
  useEffect(() => {
    reload();
  }, [reload]);
  return { readiness, error, reload };
}

// Where the Self Journey's agreement button goes, so a parent who skipped can come back to the step.
export function useAgreementLink() {
  const { readiness } = useReadiness();
  const r = readiness || {};
  if (r.step === 'add_mine') return { label: 'Add My Proposals', to: '/alignment-to-agreement', note: 'Your co-parent has started a proposed agreement. Add your proposals.' };
  if (r.step === 'open_agreement') {
    const n = r.needsResponse;
    const note = r.agreementStatus === 'in_effect' ? 'Signed by both parents and in effect.'
      : n ? `${n} item${n === 1 ? '' : 's'} waiting for you.` : 'Waiting on your co-parent.';
    return { label: 'Open Our Co-Parenting Agreement', to: '/coparenting-agreement', note };
  }
  if (r.step) return { label: 'Create Our Co-Parenting Agreement', to: '/alignment-to-agreement', note: '' };
  return { label: 'Co-Parenting Agreement', to: '/coparenting-agreement', note: '' };
}

