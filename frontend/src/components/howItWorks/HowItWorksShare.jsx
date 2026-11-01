import { useState } from "react";
import { Send, Share2 } from "lucide-react";
import { toast } from "sonner";

import { api } from "../../lib/api";
import { HOW_IT_WORKS_SHARE_PATH } from "./HowItWorksVideo";

const btn =
  "inline-flex min-h-[40px] flex-1 items-center justify-center gap-1.5 rounded-full px-4 text-xs font-bold transition-colors disabled:opacity-60";

async function shareLink() {
  const url = `${window.location.origin}${HOW_IT_WORKS_SHARE_PATH}`;
  if (navigator.share) {
    try {
      await navigator.share({ title: "How SA CoParents works", text: "A short video about SA CoParents.", url });
    } catch {
      /* closed the share menu */
    }
    return;
  }
  await navigator.clipboard?.writeText(url);
  toast.success("Link copied", { description: "Paste it into a text, WhatsApp or email." });
}

// Sending options; the card leaves this out entirely during a Safety Hold.
export function HowItWorksShare({ linked, sentAt, onSent }) {
  const [busy, setBusy] = useState(false);
  const send = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/how-it-works/send");
      onSent(data.sent_at);
      toast.success("Sent to your co-parent", { description: "It's waiting in their app notifications." });
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Couldn't send right now.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="mt-3 flex flex-col gap-2 sm:flex-row" data-testid="pd-how-it-works-share">
      {linked && (
        <button type="button" onClick={send} disabled={busy} data-testid="pd-how-it-works-send" className={`${btn} bg-[#3D1A78] text-white hover:bg-[#2C1259]`}>
          <Send size={14} aria-hidden="true" /> {sentAt ? "Send again" : "Send to my co-parent"}
        </button>
      )}
      <button type="button" onClick={shareLink} data-testid="pd-how-it-works-share-link" className={`${btn} border border-[#D9CFEE] bg-white text-[#3D1A78] hover:bg-[#F4EFFB]`}>
        <Share2 size={14} aria-hidden="true" /> Share link
      </button>
    </div>
  );
}
