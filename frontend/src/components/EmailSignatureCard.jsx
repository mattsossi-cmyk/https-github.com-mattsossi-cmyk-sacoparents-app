import { useState } from "react";
import { Check, Code, Copy, Mail } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";

const ORIGIN = window.location.origin;
const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/align-overview`;
const THUMB = `${ORIGIN}/overview-sig.jpg`;

const esc = (s) => String(s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

const signatureHtml = (u) => {
  const p = u?.profile || {};
  const line2 = [p.pro_role, p.organization].filter(Boolean).join(" · ");
  const line3 = [p.phone, u?.email].filter(Boolean).map(esc).join(" · ");
  return `<table cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#1F2A44;line-height:1.45"><tr>
<td style="padding-right:14px;vertical-align:top"><a href="${SHARE_URL}" target="_blank" rel="noopener"><img src="${THUMB}" width="160" height="90" alt="Watch: How SA CoParents Align works" style="display:block;border:0;border-radius:6px"></a></td>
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
  const [done, setDone] = useState("");
  const html = signatureHtml(user);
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
  return (
    <section className="rounded-lg border border-border bg-white p-5 mb-6" data-testid="email-signature-card">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand-purple"><Mail className="h-4 w-4" /> Email signature</p>
          <h2 className="mt-1 text-base md:text-lg font-semibold text-[#1F2A44]">Put the overview in every email you send</h2>
          <p className="mt-1 text-sm text-muted-foreground">Your name and contact details from your profile, the video thumbnail, and the share link. Paste it into Gmail or Outlook signature settings.</p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={copyRich} className="gap-1.5" data-testid="email-signature-copy-btn">{done === "rich" ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} Copy signature</Button>
          <Button size="sm" variant="outline" onClick={copyHtml} className="gap-1.5" data-testid="email-signature-copy-html-btn">{done === "html" ? <Check className="h-4 w-4" /> : <Code className="h-4 w-4" />} Copy HTML</Button>
        </div>
      </div>
      <div className="mt-4 overflow-x-auto rounded-md border border-dashed border-border bg-[#faf9fc] p-4 [&_table]:min-w-[440px]" data-testid="email-signature-preview" dangerouslySetInnerHTML={{ __html: html }} />
      <p className="mt-2 text-xs text-muted-foreground">Missing a title, firm or phone? Add them under Report Cover Contact and the signature updates automatically.</p>
    </section>
  );
};
