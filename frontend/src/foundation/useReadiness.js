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

// Label for links to /coparenting-agreement: "Create" until an agreement exists, then "Open".
export function AgreementLinkText() {
  const { readiness } = useReadiness();
  return readiness?.hasAgreement ? 'Open Our Co-Parenting Agreement' : 'Create Our Co-Parenting Agreement';
}

