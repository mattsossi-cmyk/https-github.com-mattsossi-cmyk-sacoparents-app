import { useState } from "react";
import { toast } from "sonner";
import { Copy, Link2, Mail, MessageSquare, Printer, QrCode, Share2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

// The share link is a page on our own domain that carries the Open Graph card (logo + tagline) and sends people on to the app.
export const APP_SITE = "https://sacoparentsapp.online";
export const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/sacoparents`;
export const CARD_URL = `${SHARE_URL}/card.png`;
const TITLE = "SA CoParents";
const TAGLINE = "Begin with reflection. Build alignment. Create better agreements.";
const SHARE_TEXT = `${TITLE} — ${TAGLINE}`;
const PLAIN = `${SHARE_TEXT}\n${SHARE_URL}`;
const HTML = `<div style="font-family:Arial,sans-serif;max-width:520px;border:1px solid #ddd;border-radius:12px;overflow:hidden"><a href="${SHARE_URL}"><img src="${CARD_URL}" alt="${TITLE}" width="520" style="display:block;width:100%"></a><div style="padding:12px 16px"><b style="font-size:16px">${TITLE}</b><br><span style="color:#444">${TAGLINE}</span><br><a href="${SHARE_URL}" style="color:#3D1A78">${SHARE_URL}</a></div></div>`;

export async function nativeShare() {
  if (!navigator.share) return false;
  try { await navigator.share({ title: TITLE, text: SHARE_TEXT, url: SHARE_URL }); } catch (e) { if (e?.name !== "AbortError") return false; }
  return true;
}

async function copyText(text, msg) {
  try { await navigator.clipboard.writeText(text); toast.success(msg); } catch { toast.error("Copy failed — long-press or select the link to copy it."); }
}

async function copyCard() {
  try {
    if (window.ClipboardItem) {
      await navigator.clipboard.write([new window.ClipboardItem({ "text/html": new Blob([HTML], { type: "text/html" }), "text/plain": new Blob([PLAIN], { type: "text/plain" }) })]);
      toast.success("Card copied — paste it into an email.");
      return;
    }
  } catch { /* fall back to plain text */ }
  await copyText(PLAIN, "Message with link copied.");
}

export function ShareAppDialog({ open, onOpenChange }) {
  const [imgOk, setImgOk] = useState(true);
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md max-h-[90vh] overflow-y-auto" data-testid="share-app-dialog">
        <DialogHeader>
          <DialogTitle className="text-base">Share SA CoParents</DialogTitle>
          <DialogDescription>This is the card people see when the link is pasted into a text, email or social post.</DialogDescription>
        </DialogHeader>
        <div className="rounded-xl border border-border overflow-hidden bg-white" data-testid="share-card-preview">
          {imgOk && <img src={CARD_URL} alt="SA CoParents share card — logo and tagline" className="block w-full aspect-[1200/630] object-cover" onError={() => setImgOk(false)} data-testid="share-card-image" />}
          <div className="p-3">
            <p className="text-sm font-semibold" data-testid="share-card-title">{TITLE}</p>
            <p className="text-sm text-muted-foreground" data-testid="share-card-tagline">{TAGLINE}</p>
            <p className="text-xs text-brand-purple truncate mt-1" data-testid="share-card-url">{SHARE_URL}</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-2 mt-1">
          {typeof navigator !== "undefined" && navigator.share && <button type="button" onClick={nativeShare} className="col-span-2 inline-flex items-center justify-center gap-2 rounded-md bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground" data-testid="share-native-btn"><Share2 className="h-4 w-4" /> Share…</button>}
          <a href={`sms:?&body=${encodeURIComponent(PLAIN)}`} className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-sms-btn"><MessageSquare className="h-4 w-4" /> Text</a>
          <a href={`mailto:?subject=${encodeURIComponent(SHARE_TEXT)}&body=${encodeURIComponent(PLAIN)}`} className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-email-btn"><Mail className="h-4 w-4" /> Email</a>
          <button type="button" onClick={() => copyText(SHARE_URL, "Link copied.")} className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-copy-link-btn"><Link2 className="h-4 w-4" /> Copy link</button>
          <button type="button" onClick={copyCard} className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-copy-card-btn"><Copy className="h-4 w-4" /> Copy card</button>
          <a href={`${SHARE_URL}/handout`} target="_blank" rel="noopener noreferrer" className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-handout-btn"><Printer className="h-4 w-4" /> Print handout</a>
          <a href={`${SHARE_URL}/qr.png`} download="sacoparents-qr.png" className="inline-flex items-center justify-center gap-2 rounded-md border border-border px-3 py-2 text-sm font-semibold hover:bg-secondary" data-testid="share-qr-btn"><QrCode className="h-4 w-4" /> Download QR</a>
        </div>
        <p className="text-[11px] text-muted-foreground">The link opens {APP_SITE.replace("https://", "")}. "Copy card" pastes the logo, tagline and link into email programs; texts show the card automatically. The card and the printable handout carry a QR code that opens the app from paper.</p>
      </DialogContent>
    </Dialog>
  );
}

export function ShareAppButton({ className = "", label = "Share SA CoParents app", testId = "share-app-btn" }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} className={className} data-testid={testId}><Share2 className="mr-1.5 h-4 w-4" /> {label}</button>
      <ShareAppDialog open={open} onOpenChange={setOpen} />
    </>
  );
}
