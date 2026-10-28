// The Self Journey's agreement button: Create, Add My Proposals or Open, so a parent who skipped can come back to the step.
import React from 'react';
import { Link } from 'react-router-dom';

import { useAgreementLink } from './useReadiness';

export function AgreementStepLink({ testid, className, style, noteClassName, noteStyle, children }) {
  const { label, to, note } = useAgreementLink();
  return (
    <>
      <Link to={to} className={className} style={style} data-testid={testid}>
        {label} {children}
      </Link>
      {note && <p className={noteClassName} style={noteStyle} data-testid={`${testid}-note`}>{note}</p>}
    </>
  );
}
