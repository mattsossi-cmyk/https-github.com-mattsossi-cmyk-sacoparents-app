import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { POST_COPY } from "@/data/socialPostCopy";

const SHARE_URL = `${process.env.REACT_APP_BACKEND_URL}/api/share/align-overview`;
const NETWORKS = [["linkedin", "LinkedIn"], ["facebook", "Facebook"], ["instagram", "Instagram"]];
const HINT = {
  linkedin: "Includes the share link, which shows the cover image as the preview.",
  facebook: "Upload the MP4 as a video post and paste this as the text — the share link gives people the full overview.",
  instagram: "Instagram does not link from captions — put the bio link (…/go) in your profile first.",
};

export const PostCopyPanel = ({ video = "overview", testIdPrefix = "post-copy" }) => {
  const [net, setNet] = useState("linkedin");
  const [copied, setCopied] = useState(false);
  const raw = POST_COPY[video][net];
  const text = typeof raw === "function" ? raw(SHARE_URL) : raw;
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* clipboard unavailable */ }
  };
  return (
    <div className="mt-5 rounded-md border border-border bg-[#faf9fc] p-4" data-testid={`${testIdPrefix}-panel`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Ready-to-paste post</p>
        <div className="flex gap-1" data-testid={`${testIdPrefix}-network`}>
          {NETWORKS.map(([k, l]) => (
            <button key={k} type="button" onClick={() => setNet(k)} aria-pressed={net === k} data-testid={`${testIdPrefix}-network-${k}`}
              className={`rounded-full border px-3 py-1 text-xs font-medium ${net === k ? "border-brand-purple bg-brand-purple text-white" : "border-border bg-white text-muted-foreground hover:bg-secondary"}`}>{l}</button>
          ))}
        </div>
      </div>
      <textarea readOnly value={text} rows={net === "instagram" ? 7 : 9} onFocus={(e) => e.target.select()} className="mt-3 w-full resize-none rounded-md border border-border bg-white p-3 text-xs leading-relaxed text-[#1F2A44]" aria-label={`${net} post text`} data-testid={`${testIdPrefix}-text`} />
      <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
        <p className="text-[11px] text-muted-foreground">{HINT[net]}</p>
        <button type="button" onClick={copy} className="inline-flex items-center gap-1.5 rounded-md border border-border bg-white px-3 h-8 text-xs font-medium hover:bg-secondary" data-testid={`${testIdPrefix}-copy-btn`}>
          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} {copied ? "Copied" : "Copy post"}
        </button>
      </div>
    </div>
  );
};
