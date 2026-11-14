import { ShieldAlert } from "lucide-react";

// Shown on every view of a case the court flagged: the parents must never be contacted or scheduled together.
export function ProtectiveOrderBanner({ testId = "protective-order-banner", compact = false }) {
  return (
    <div role="alert" className={`flex items-start gap-2 rounded-md border border-red-300 bg-red-50 text-red-900 ${compact ? "px-3 py-2 text-xs" : "px-4 py-3 text-sm"}`} data-testid={testId}>
      <ShieldAlert className={`${compact ? "h-4 w-4" : "h-5 w-5"} mt-0.5 shrink-0 text-red-600`} />
      <p><span className="font-bold uppercase tracking-wide">Protective order in place.</span> The parents must never be contacted or scheduled together. Joint sessions and shared messages are blocked — work with each parent separately.</p>
    </div>
  );
}
