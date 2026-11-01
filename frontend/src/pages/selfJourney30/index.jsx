import { useAuth } from "../../context/AuthContext";
import { JourneyChildNeeds } from "./JourneyChildNeeds";
import { JourneyCoParentingCheck } from "./JourneyCoParentingCheck";
import { JourneySafetyCheck } from "./JourneySafetyCheck";
import SelfJourney from "./SelfJourney30";

// /self-journey: saved privately to the signed-in parent's account. A demo (guest) session gets a read-only preview.
export default function SelfJourney30Page() {
  const { user } = useAuth();
  const preview = !!user?.is_guest;
  return (
    <SelfJourney
      userId={preview ? undefined : user?.user_id}
      preview={preview}
      SafetyAssessment={JourneySafetyCheck}
      CoParentingAssessment={JourneyCoParentingCheck}
      ChildNeedsAssessment={JourneyChildNeeds}
    />
  );
}
