import { useState } from "react";
import { toast } from "sonner";
import { Landmark } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";

const DISTRICTS = ["37th", "45th", "57th", "73rd", "131st", "150th", "166th", "224th", "225th", "285th", "288th", "407th", "408th", "438th"];

// The judge picks their court. Only Bexar County family district courts unlock the digital Order of Referral.
export const CourtDistrictPicker = () => {
  const { user, refresh } = useAuth();
  const [busy, setBusy] = useState(false);
  const current = user?.profile?.judicial_district || "";
  const save = async (value) => {
    setBusy(true);
    try { await api.put("/court-dashboard/judicial-district", { judicial_district: value }); await refresh?.(); toast.success(value ? `Your court is set to the ${value} Judicial District, Bexar County` : "Court cleared"); }
    catch (e) { toast.error(formatApiError(e)); } finally { setBusy(false); }
  };
  return (
    <label className="inline-flex flex-wrap items-center gap-2 text-sm" data-testid="court-district-picker">
      <Landmark className="h-4 w-4 text-brand-purple" />
      <span className="font-semibold">Your court:</span>
      <select value={current} onChange={(e) => save(e.target.value)} disabled={busy} className="h-9 rounded-md border border-border bg-white px-2 text-sm" data-testid="court-district-select">
        <option value="">Not a Bexar County family court</option>
        {DISTRICTS.map((d) => <option key={d} value={d}>{d} Judicial District · Bexar County</option>)}
      </select>
    </label>
  );
};
