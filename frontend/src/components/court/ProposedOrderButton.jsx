import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { FileText, FileDown, Share2, Gavel } from "lucide-react";
import { Button } from "@/components/ui/button";
import { proposedOrderUrl, proposedOrderPdfUrl } from "@/pages/court/ReferralOrderPage";

// Only the public SA CoParents app is ever shared — never a case document.
export const APP_SHARE_URL = "https://sacoparentsapp.online";
const SHARE_TEXT = "SA CoParents — Begin with reflection. Build alignment. Create better agreements.";

export async function shareApp() {
  if (navigator.share) {
    try { await navigator.share({ title: "SA CoParents", text: SHARE_TEXT, url: APP_SHARE_URL }); return; } catch (e) { if (e?.name === "AbortError") return; }
  }
  try { await navigator.clipboard.writeText(APP_SHARE_URL); toast.success("Link copied: sacoparentsapp.online"); } catch { window.open(APP_SHARE_URL, "_blank", "noopener,noreferrer"); }
}

// "Proposed Order of Referral" for anyone signed in; Bexar County court accounts also get "Start an order".
export const ProposedOrderButton = ({ isBexarCourt = false }) => {
  const nav = useNavigate();
  return (
    <div className="flex flex-wrap gap-2" data-testid="proposed-order-actions">
      <Button variant="outline" asChild><a href={proposedOrderUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-open"><FileText className="mr-1.5 h-4 w-4" /> Proposed Order of Referral</a></Button>
      <Button variant="outline" asChild><a href={proposedOrderPdfUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-pdf"><FileDown className="mr-1.5 h-4 w-4" /> PDF</a></Button>
      <Button onClick={shareApp} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="share-app-btn"><Share2 className="mr-1.5 h-4 w-4" /> Share SA CoParents app</Button>
      {isBexarCourt && <Button onClick={() => nav("/court/referral-orders")} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="proposed-order-start"><Gavel className="mr-1.5 h-4 w-4" /> Start an order</Button>}
    </div>
  );
};
