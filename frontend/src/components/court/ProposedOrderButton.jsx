import { useNavigate } from "react-router-dom";
import { FileText, FileDown, Gavel } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ShareAppButton } from "@/components/ShareApp";
import { proposedOrderUrl, proposedOrderPdfUrl } from "@/pages/court/ReferralOrderPage";

// "Proposed Order of Referral" for anyone signed in; Bexar County court accounts also get "Start an order". Only the public app is ever shared.
export const ProposedOrderButton = ({ isBexarCourt = false }) => {
  const nav = useNavigate();
  return (
    <div className="flex flex-wrap gap-2" data-testid="proposed-order-actions">
      <Button variant="outline" asChild><a href={proposedOrderUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-open"><FileText className="mr-1.5 h-4 w-4" /> Proposed Order of Referral</a></Button>
      <Button variant="outline" asChild><a href={proposedOrderPdfUrl()} target="_blank" rel="noreferrer" data-testid="proposed-order-pdf"><FileDown className="mr-1.5 h-4 w-4" /> PDF</a></Button>
      <ShareAppButton className="inline-flex h-10 items-center justify-center rounded-md bg-brand-purple px-4 py-2 text-sm font-medium text-white hover:bg-brand-purple/90" />
      {isBexarCourt && <Button onClick={() => nav("/court/referral-orders")} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="proposed-order-start"><Gavel className="mr-1.5 h-4 w-4" /> Start an order</Button>}
    </div>
  );
};
