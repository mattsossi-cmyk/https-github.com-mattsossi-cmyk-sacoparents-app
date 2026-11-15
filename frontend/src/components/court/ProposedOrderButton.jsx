import { useNavigate } from "react-router-dom";
import { FileText, FileDown, Linkedin, Gavel } from "lucide-react";
import { Button } from "@/components/ui/button";
import { proposedOrderUrl, proposedOrderPdfUrl } from "@/pages/court/ReferralOrderPage";

// Public, BLANK copy of the proposed order (no case data). Only this page is ever shared.
const PUBLIC_PROPOSED_ORDER_URL = `${process.env.REACT_APP_BACKEND_URL}/api/public/proposed-order`;

// "Proposed Order of Referral" for anyone signed in; Bexar County court accounts also get "Start an order".
export const ProposedOrderButton = ({ isBexarCourt = false }) => {
  const nav = useNavigate();
  return (
    <div className="flex flex-wrap gap-2" data-testid="proposed-order-actions">
      <Button variant="outline" asChild><a href={proposedOrderUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-open"><FileText className="mr-1.5 h-4 w-4" /> Proposed Order of Referral</a></Button>
      <Button variant="outline" asChild><a href={proposedOrderPdfUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-pdf"><FileDown className="mr-1.5 h-4 w-4" /> PDF</a></Button>
      <Button asChild className="bg-[#0A66C2] text-white hover:bg-[#004182]">
        <a href={`https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(PUBLIC_PROPOSED_ORDER_URL)}`} target="_blank" rel="noopener noreferrer" data-testid="proposed-order-linkedin"><Linkedin className="mr-1.5 h-4 w-4" /> Share on LinkedIn</a>
      </Button>
      {isBexarCourt && <Button onClick={() => nav("/court/referral-orders")} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="proposed-order-start"><Gavel className="mr-1.5 h-4 w-4" /> Start an order</Button>}
    </div>
  );
};
