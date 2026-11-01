import { useAuth } from "../../context/AuthContext";
import { JourneyChildNeeds } from "./JourneyChildNeeds";
import { JourneyCoParentingCheck } from "./JourneyCoParentingCheck";
import { JourneySafetyCheck } from "./JourneySafetyCheck";
import SelfJourney from "./SelfJourney30";

// /self-journey: the 30-minute Self Journey, saved privately to the signed-in parent's account.
export default function SelfJourney30Page() {
  const { user } = useAuth();
  return (
    <SelfJourney
      userId={user?.user_id}
      SafetyAssessment={JourneySafetyCheck}
      CoParentingAssessment={JourneyCoParentingCheck}
      ChildNeedsAssessment={JourneyChildNeeds}
    />
  );
}
