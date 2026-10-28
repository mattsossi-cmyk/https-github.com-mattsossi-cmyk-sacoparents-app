// Self Journey banner: the parent's own Mother's or Father's Foundation Statement, and the Co-Parenting Agreement.
import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, FileSignature } from 'lucide-react';

import { STATEMENT_TITLE, useFoundationStatus } from '../lib/useFoundationStatus';
import { useReadiness } from './useReadiness';

// Count only, never topic names (same wording as the agreement and the PDF).
function OpenTopics() {
  const { readiness } = useReadiness();
  const n = readiness && readiness.state !== 'hold' && readiness.hasAgreement ? readiness.openTopics : 0;
  if (!n) return null;
  return (
    <p className="mt-3 rounded-xl bg-white/15 px-4 py-2 text-sm font-semibold" data-testid="sj-foundation-links-open-topics">
      {n === 1 ? '1 topic is' : `${n} topics are`} still being worked out and may be added later by amendment.
    </p>
  );
}

export function FoundationLinks() {
  const { status } = useFoundationStatus();
  if (!status) return null;
  return (
    <section className="rounded-2xl bg-[#3D1A78] p-5 text-white shadow-lg sm:p-6" data-testid="sj-foundation-links">
      <div className="flex items-start gap-4">
        <span className="hidden h-14 w-14 shrink-0 items-center justify-center rounded-full bg-white/15 sm:inline-flex" aria-hidden="true">
          <FileSignature size={28} />
        </span>
        <div className="min-w-0 flex-1">
          <h2 className="text-2xl font-black leading-tight sm:text-3xl" data-testid="sj-foundation-links-title">
            {STATEMENT_TITLE[status.label] || STATEMENT_TITLE.your}
          </h2>
          <p className="mt-1 text-sm text-purple-100 sm:text-base">
            Optional and private to you; it saves as you type. When you&rsquo;re ready, it can start a Co-Parenting Agreement with your co-parent.
          </p>
        </div>
      </div>
      <OpenTopics />
      <div className="mt-4 flex flex-col gap-2.5 sm:flex-row">
        <Link to="/foundation-statement" data-testid="sj-foundation-links-statement" className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl bg-white px-5 font-extrabold text-[#3D1A78] transition-colors hover:bg-purple-50">
          Open my statement <ArrowRight size={18} aria-hidden="true" />
        </Link>
        <Link to="/coparenting-agreement" data-testid="sj-foundation-links-agreement" className="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl border border-white/60 px-5 font-extrabold text-white transition-colors hover:bg-white/10">
          Co-Parenting Agreement <ArrowRight size={18} aria-hidden="true" />
        </Link>
      </div>
    </section>
  );
}
