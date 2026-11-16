import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { FileSignature } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";

// Digital Order of Referral for a case: link to the signed order, or "Start Order of Referral" for Bexar courts (prefilled from the case).
export function ReferralOrderLink({ x }) {
  const { user } = useAuth();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const isBexar = Boolean(user?.profile?.judicial_district);
  const ro = x.referral_order;
  const start = async () => {
    setBusy(true);
    try { const { data } = await api.post("/court-dashboard/referral-orders", { case_id: x.id }); nav(`/court/referral-orders/${data.id}`); }
    catch (e) { toast.error(formatApiError(e)); setBusy(false); }
  };
  if (ro && !ro.voided_at) {
    return (
      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-brand-purple/30 bg-brand-purple/5 px-4 py-3 text-sm" data-testid={`court-referral-order-${x.id}`}>
        <span className="font-semibold">Digital Order of Referral signed by {ro.signed_by} on {ro.signed_at?.slice(0, 10)}{ro.filed_date ? ` · filed ${ro.filed_date}` : ""}</span>
        {x.legal_report_ordered && <span className="rounded bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-900" data-testid={`court-legal-report-ordered-${x.id}`}>Professional Legal Report ordered{x.legal_report_due ? ` · due ${x.legal_report_due}` : ""}</span>}
        <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referral-orders/${ro.order_id}/document.pdf`} target="_blank" rel="noreferrer" className="font-semibold text-brand-purple underline" data-testid={`court-referral-order-doc-${x.id}`}>Signed order (PDF)</a>
        <Link to={`/court/referral-orders/${ro.order_id}`} className="text-xs font-semibold text-brand-purple underline" data-testid={`court-referral-order-manage-${x.id}`}>Filing / void</Link>
        <span className="font-mono text-[10px] text-muted-foreground">SHA-256 {ro.sha256?.slice(0, 12)}…</span>
      </div>
    );
  }
  if (!isBexar || x.status === "declined") return null;
  return <Button variant="outline" size="sm" onClick={start} disabled={busy} className="gap-1.5" data-testid={`court-start-referral-order-${x.id}`}><FileSignature className="h-4 w-4" /> Start Order of Referral from this case</Button>;
}
