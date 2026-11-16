import { useEffect, useState } from "react";
import { Eye, Loader2 } from "lucide-react";
import api from "@/lib/api";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";

async function blobError(e) {
  const d = e?.response?.data;
  if (d instanceof Blob) { try { return JSON.parse(await d.text()).detail || "Preview failed"; } catch { return "Preview failed"; } }
  return d?.detail || e?.message || "Preview failed";
}

// One click: the exact merged packet the judge receives (Legal Lens Report + Exhibit A, then the perspective reports). Nothing is sent or recorded.
export function PacketPreview({ rid, final }) {
  const [open, setOpen] = useState(false);
  const [url, setUrl] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);
  const run = async () => {
    setBusy(true); setErr(""); setOpen(true);
    try {
      const r = await api.post(`/joint/reports/${rid}/court-packet-preview`, { packet_mode: null, include_research_sources: false, agreement_report_id: null }, { responseType: "blob" });
      if (url) URL.revokeObjectURL(url);
      setUrl(URL.createObjectURL(r.data));
    } catch (e) { setErr(await blobError(e)); } finally { setBusy(false); }
  };
  return (
    <>
      <button type="button" className="hb ghost" onClick={run} disabled={busy} data-testid="lr-packet-preview-btn">{busy ? <Loader2 size={14} className="animate-spin" /> : <Eye size={14} />} Preview court packet</button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-w-5xl w-[96vw] h-[92vh] flex flex-col p-4" data-testid="lr-packet-preview">
          <DialogHeader className="space-y-1">
            <DialogTitle className="text-base">Court packet preview {final ? "" : "· DRAFT"}</DialogTitle>
            <DialogDescription data-testid="lr-packet-preview-note">
              {final
                ? "This is exactly what the judge receives on submission: the signed Legal Lens Report with Exhibit A, followed by the perspective report(s). Nothing has been submitted."
                : "Built from the current draft so you can check the whole packet before signing. The filed packet is built from the signed, locked version. Nothing has been submitted or recorded."}
            </DialogDescription>
          </DialogHeader>
          {err ? <div className="flash" role="alert" data-testid="lr-packet-preview-error">{err}</div>
            : busy || !url ? <div className="flex-1 flex items-center justify-center text-sm text-muted-foreground" data-testid="lr-packet-preview-loading"><Loader2 className="h-5 w-5 animate-spin mr-2" /> Building the packet…</div>
              : <iframe title="Court packet preview" src={url} className="flex-1 w-full rounded-md border border-border bg-[#525659]" data-testid="lr-packet-preview-frame" />}
        </DialogContent>
      </Dialog>
    </>
  );
}
