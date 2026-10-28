// Frame for the Foundation Statement and Co-Parenting Agreement pages: back, in-app updates and Quick Exit.
import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';

import { NotificationBell } from '../components/notifications/NotificationBell';
import { clearPrivateMarks } from '../lib/privateMarks';
import { useEscQuickExit } from '../lib/useEscQuickExit';

const EXIT_URL = 'https://www.google.com/search?q=weather';

function quickExit() {
  clearPrivateMarks();
  window.location.replace(EXIT_URL);
}

export function FoundationPageShell({ testid, children }) {
  const navigate = useNavigate();
  useEscQuickExit(quickExit);
  return (
    <main data-testid={testid} className="min-h-screen gentle-bg pb-36 sm:pb-24">
      <div className="mx-auto max-w-5xl px-3 pt-4 sm:px-6">
        <div className="mb-4 flex items-center justify-between gap-2">
          <button type="button" onClick={() => navigate('/dashboard')} data-testid={`${testid}-back`} className="inline-flex min-h-[40px] items-center gap-1.5 text-sm font-semibold text-[#3D1A78]">
            <ArrowLeft size={15} aria-hidden="true" /> My dashboard
          </button>
          <div className="flex items-center gap-2">
            <NotificationBell />
            <button type="button" onClick={quickExit} data-testid={`${testid}-quick-exit`} aria-label="Quick exit: leave this site now" className="min-h-[36px] rounded-full bg-rose-600 px-4 text-xs font-bold text-white shadow-sm transition-colors hover:bg-rose-700">
              Quick Exit
            </button>
          </div>
        </div>
        {children}
      </div>
    </main>
  );
}
