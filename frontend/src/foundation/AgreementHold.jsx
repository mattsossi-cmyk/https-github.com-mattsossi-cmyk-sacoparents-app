// Same screen for both parents during a safety hold: never says who flagged, or that anyone did.
import React from 'react';
import { Link } from 'react-router-dom';
import { Phone, ShieldAlert } from 'lucide-react';

const HOLD_TEXT = "This case can't continue in the self-guided path.";

export function HoldResources() {
  return (
    <ul className="mt-4 space-y-2 text-sm text-[#1A1330]" data-testid="agreement-hold-resources">
      <li className="flex items-start gap-2">
        <Phone size={16} className="mt-0.5 shrink-0 text-[#3D1A78]" aria-hidden="true" />
        <span>
          National Domestic Violence Hotline:{' '}
          <a href="tel:18007997233" className="font-bold text-[#3D1A78] underline" data-testid="agreement-hold-hotline">1-800-799-7233</a>{' '}
          (24/7), or text START to 88788
        </span>
      </li>
      <li className="flex items-start gap-2">
        <Phone size={16} className="mt-0.5 shrink-0 text-rose-600" aria-hidden="true" />
        <span>
          In an emergency, call <a href="tel:911" className="font-bold text-rose-700 underline" data-testid="agreement-hold-911">911</a>
        </span>
      </li>
    </ul>
  );
}

function FindProfessional() {
  return (
    <Link
      to="/professionals"
      data-testid="agreement-hold-find-professional"
      className="mt-5 flex min-h-[48px] w-full items-center justify-center rounded-xl bg-[#3D1A78] px-5 font-bold text-white transition-colors hover:bg-[#2A0F5F]"
    >
      Find a Professional
    </Link>
  );
}

export function AgreementHold() {
  return (
    <section className="mx-auto max-w-xl rounded-2xl border border-[#E5E0EE] bg-white p-6 shadow-sm" data-testid="agreement-hold">
      <ShieldAlert size={28} className="text-[#3D1A78]" aria-hidden="true" />
      <h1 className="mt-3 text-3xl font-bold text-[#1A1330]" style={{ fontFamily: "'Lora', Georgia, serif" }}>
        Let&rsquo;s take the next step with a professional
      </h1>
      <p className="mt-3 text-[#4B4567]" data-testid="agreement-hold-text">
        {HOLD_TEXT} A family professional can help you decide what comes next, safely.
      </p>
      <FindProfessional />
      <HoldResources />
    </section>
  );
}

// Short version for the Share box on the statement page.
export function HoldNotice() {
  return (
    <div data-testid="statement-share-hold">
      <p className="mt-2 text-slate-700">{HOLD_TEXT} A family professional can help you decide what comes next.</p>
      <FindProfessional />
      <HoldResources />
    </div>
  );
}
