// "N topics are still being worked out…": count only, never topic names. Same wording as the agreement and its PDF.
import React from 'react';
import { Link } from 'react-router-dom';

import { useReadiness } from './useReadiness';

export function OpenTopicsNote({ testid, className = '' }) {
  const { readiness } = useReadiness();
  const n = readiness && readiness.state !== 'hold' && readiness.agreementSigned ? readiness.openTopics : 0;
  if (!n) return null;
  return (
    <Link to="/coparenting-agreement" data-testid={testid} className={`block rounded-xl px-4 py-3 text-sm font-semibold ${className}`}>
      Co-Parenting Agreement: {n === 1 ? '1 topic is' : `${n} topics are`} still being worked out and may be added later by amendment.
    </Link>
  );
}
