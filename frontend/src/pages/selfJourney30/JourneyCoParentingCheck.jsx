import { useEffect, useState } from "react";

import { useAuth } from "../../context/AuthContext";
import { CoparentingAssessmentView } from "../portal/coparenting/CoparentingAssessmentView";
import { quickExitAction } from "../portal/JourneyShell";
import { useCoparentingDone } from "../portal/selfJourney/useCoparentingDone";

// Today's Co-Parenting Assessment (9 questions), opened full screen; done once it's completed on the account.
export function JourneyCoParentingCheck({ onComplete, concern, done }) {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const finished = useCoparentingDone(user?.user_id, open);
  useEffect(() => {
    if (finished && !done) onComplete({ completed: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [finished, done]);

  return (
    <div className="flex flex-col gap-2 rounded-[14px] border border-[#E3DCF3] p-4">
      <div className="text-[15px] font-extrabold">Co-Parenting Assessment</div>
      <div className="text-[13px] text-[#5E5672]">67 questions · about 11 minutes. Only you see your answers.</div>
      {finished && (
        <div data-testid="sj30-cp-done" className="rounded-[10px] bg-[#EEF7F1] px-3 py-2 text-sm font-bold text-[#1D6B40]">
          Finished ✓ Your results are saved on your account.
        </div>
      )}
      <button type="button" onClick={() => setOpen(true)} data-testid="sj30-cp-open"
        className="min-h-[48px] rounded-xl border-[1.5px] border-[#5B3FA0] bg-white text-[15px] font-extrabold text-[#5B3FA0]">
        {finished ? "Open my Co-Parenting Assessment" : "Start the Co-Parenting Assessment"}
      </button>
      {open && (
        <CoparentingAssessmentView userId={user?.user_id} onClose={() => setOpen(false)} onQuickExit={quickExitAction}
          onOpenSelfAssessment={() => setOpen(false)} safetyFlag={!!concern} />
      )}
    </div>
  );
}
