import { useCallback, useEffect, useState } from 'react';

import { getReadiness } from './api';

// Whether this family's Co-Parenting Agreement can start: ready | waiting | not_ready | hold | not_set_up.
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
