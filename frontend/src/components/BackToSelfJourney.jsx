import { Link } from "react-router-dom";

// Shown when a parent finishes an assessment that belongs to a Self Journey page.
export function BackToSelfJourney({ stepId, className = "" }) {
  return (
    <Link
      to={`/self-journey/${stepId}`}
      data-testid={`back-to-self-journey-${stepId}`}
      className={`inline-flex min-h-[44px] items-center justify-center gap-1 rounded-full border-2 border-[#3D1A78] bg-white px-5 text-sm font-bold text-[#3D1A78] transition-colors hover:bg-[#F4EFFB] ${className}`}
    >
      Back to my Self Journey <span aria-hidden="true">→</span>
    </Link>
  );
}
