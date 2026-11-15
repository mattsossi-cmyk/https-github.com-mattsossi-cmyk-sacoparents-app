import { useState } from "react";
import { Check, Code, Copy, Mail } from "lucide-react";
import { toast } from "sonner";
import api, { formatApiError } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { useAuth } from "@/context/AuthContext";

const ORIGIN = window.location.origin;
const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/align-overview`;
const THUMB = `${ORIGIN}/overview-sig.jpg`;

const esc = (s) => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const signatureHtml = (u) => {
  const p = u?.profile || {};
  const line2 = [p.pro_role, p.organization].filter(Boolean).join(" · ");
  const line3 = [p.phone, u?.email].filter(Boolean).map(esc).join(" · ");
  const photo = p.signature_photo_token ? `<td style="padding-right:12px;vertical-align:top"><img src="${process.env.REACT_APP_BACKEND_URL}/api/public/signature-photo/${p.signature_photo_token}" width="64" height="64" alt="" style="display:block;border:0;border-radius:32px"></td>` : "";
  return `<table cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#1F2A44;line-height:1.45"><tr>
${photo}<td style="padding-right:14px;vertical-align:top"><a href="${SHARE_URL}" target="_blank" rel="noopener"><img src="${THUMB}" width="160" height="90" alt="Watch: How SA CoParents Align works" style="display:block;border:0;border-radius:6px"></a></td>
<td style="vertical-align:top;border-left:3px solid #5B2A86;padding-left:14px">
<div style="font-size:15px;font-weight:bold;color:#5B2A86">${esc(u?.name)}</div>
${line2 ? `<div>${esc(line2)}</div>` : ""}
${line3 ? `<div style="color:#555">${line3}</div>` : ""}
<div style="margin-top:6px"><a href="${SHARE_URL}" target="_blank" rel="noopener" style="color:#25A19A;font-weight:bold;text-decoration:none">&#9654; Watch: How SA CoParents Align works (2 min)</a></div>
<div style="font-size:11px;color:#888;margin-top:2px">Two private parent assessments. One child-focused Joint Report.</div>
</td></tr></table>`;
};

const signatureText = (u) => {
  const p = u?.profile || {};
  return [u?.name, [p.pro_role, p.organization].filter(Boolean).join(" · "), [p.phone, u?.email].filter(Boolean).join(" · "), `Watch: How SA CoParents Align works (2 min) — ${SHARE_URL}`].filter(Boolean).join("\n");
};

export const EmailSignatureCard = ({ user }) => {
  const { refresh } = useAuth();
  const [done, setDone] = useState("");
  const [toggling, setToggling] = useState(false);
  const html = signatureHtml(user);
  const hasHeadshot = Boolean(user?.profile?.images?.headshot);
  const photoOn = Boolean(user?.profile?.signature_photo_token);
  const flash = (k, msg) => { setDone(k); toast.success(msg); setTimeout(() => setDone(""), 2000); };
  const copyRich = async () => {
    try {
      if (window.ClipboardItem) {
        await navigator.clipboard.write([new window.ClipboardItem({ "text/html": new Blob([html], { type: "text/html" }), "text/plain": new Blob([signatureText(user)], { type: "text/plain" }) })]);
      } else {
        await navigator.clipboard.writeText(signatureText(user));
      }
      flash("rich", "Signature copied — paste it into your email signature settings.");
    } catch { toast.error("Could not copy. Use “Copy HTML” instead."); }
  };
  const copyHtml = async () => {
    try { await navigator.clipboard.writeText(html); flash("html", "HTML copied."); } catch { toast.error("Could not copy."); }
  };
  const togglePhoto = async (enabled) => {
    setToggling(true);
    try {
      await api.put("/me/profile/signature-photo", { enabled });
      await refresh();
      toast.success(enabled ? "Headshot added to your signature. Copy it again to update your email." : "Headshot removed — the image link no longer works.");
    } catch (e) { toast.error(formatApiError(e)); }
    setToggling(false);
  };
  return (
    <section className="mb-6 min-w-0 max-w-full rounded-lg border border-border bg-white p-5" data-testid="email-signature-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand-purple"><Mail className="h-4 w-4" /> Email signature</p>
          <h2 className="mt-1 text-base md:text-lg font-semibold text-[#1F2A44]">Put the overview in every email you send</h2>
          <p className="mt-1 text-sm text-muted-foreground">Your name and contact details from your profile, the video thumbnail, and the share link. Paste it into Gmail or Outlook signature settings.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" onClick={copyRich} className="gap-1.5" data-testid="email-signature-copy-btn">{done === "rich" ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} Copy signature</Button>
          <Button size="sm" variant="outline" onClick={copyHtml} className="gap-1.5" data-testid="email-signature-copy-html-btn">{done === "html" ? <Check className="h-4 w-4" /> : <Code className="h-4 w-4" />} Copy HTML</Button>
        </div>
      </div>
      {/* Phone preview stacks the signature's cells (photo / thumbnail / text) and lets images shrink; the copied HTML keeps the real one-row table. */}
      <div className="mt-4 min-w-0 max-w-full overflow-hidden rounded-md border border-dashed border-border bg-[#faf9fc] p-4 [&_table]:max-w-full [&_img]:h-auto [&_img]:max-w-full [&_td]:break-words max-sm:[&_table]:w-full max-sm:[&_tr]:flex max-sm:[&_tr]:flex-col max-sm:[&_tr]:gap-3 max-sm:[&_td]:block max-sm:[&_td]:!pr-0 max-sm:[&_td]:!pl-0 max-sm:[&_td]:!border-l-0 max-sm:[&_td:last-child]:border-t-[3px] max-sm:[&_td:last-child]:border-[#5B2A86] max-sm:[&_td:last-child]:pt-3" data-testid="email-signature-preview" dangerouslySetInnerHTML={{ __html: html }} />
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-md border border-border px-3 py-2" data-testid="email-signature-photo-row">
        <div className="text-sm">
          <label htmlFor="signature-photo-switch" className="font-medium text-[#1F2A44]">Show my headshot in the signature</label>
          <p className="text-xs text-muted-foreground" data-testid="email-signature-photo-hint">
            {hasHeadshot
              ? photoOn ? "On — your headshot is published at a private, unguessable image link so email clients can show it. Turn off to disable the link." : "Off — uses the headshot you uploaded under Report Cover Contact. Nothing is published until you turn this on."
              : "Upload a headshot under Report Cover Contact first."}
          </p>
        </div>
        <Switch id="signature-photo-switch" checked={photoOn} disabled={!hasHeadshot || toggling} onCheckedChange={togglePhoto} data-testid="email-signature-photo-switch" />
      </div>
      <p className="mt-2 text-xs text-muted-foreground">Missing a title, firm or phone? Add them under Report Cover Contact and the signature updates automatically.</p>
    </section>
  );
};
