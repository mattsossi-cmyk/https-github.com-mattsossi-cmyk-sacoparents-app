import { useAuth } from "../../context/AuthContext";
import { BranchingSafetyCheck } from "./branching/BranchingSafetyCheck";
import { JourneyChildNeeds } from "./JourneyChildNeeds";
import { JourneyCoParentingCheck } from "./JourneyCoParentingCheck";
import { JourneySafetyCheck } from "./JourneySafetyCheck";
import { ShortCoParentingCheck } from "./ShortCoParentingCheck";
import SelfJourney from "./SelfJourney30";

// The admin switches (config) pick the branching safety check and the short co-parenting check.
const SafetyStep = ({ config, ...p }) => (config?.branching_safety ? <BranchingSafetyCheck {...p} /> : <JourneySafetyCheck {...p} />);
const CoParentingStep = ({ config, ...p }) => (config?.short_coparenting ? <ShortCoParentingCheck {...p} /> : <JourneyCoParentingCheck {...p} />);

// /self-journey: saved privately to the signed-in parent's account. A demo (guest) session gets a read-only preview.
export default function SelfJourney30Page() {
  const { user } = useAuth();
  const preview = !!user?.is_guest;
  return (
    <SelfJourney
      userId={preview ? undefined : user?.user_id}
      preview={preview}
      SafetyAssessment={SafetyStep}
      CoParentingAssessment={CoParentingStep}
      ChildNeedsAssessment={JourneyChildNeeds}
    />
  );
}
