import React, { useState } from "react";
import { Download } from "lucide-react";

import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription,
  AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "../ui/alert-dialog";
import { api } from "../../lib/api";
import { myInfoHtml } from "../../lib/myInfoPage";

function save(html) {
  const url = URL.createObjectURL(new Blob([html], { type: "text/html" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = `sacoparents-my-information-${new Date().toISOString().slice(0, 10)}.html`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// "Download my information": a readable copy of everything the account holds, made on the parent's own device.
export function DownloadMyInfoCard() {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const download = async () => {
    setBusy(true);
    setMsg("");
    try {
      const { data } = await api.get("/me/information");
      try {
        const { data: own } = await api.get("/my-information/foundation");
        delete data.sections.foundation_statements;
        data.sections.my_foundation = [own];
      } catch {
        // Not set up as the mother or father on a case yet: the general copy above is complete.
      }
      save(myInfoHtml(data));
      setMsg("Downloaded. Open the file to read, print or save it as a PDF.");
    } catch {
      setMsg("Couldn't prepare your copy. Please try again.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="account-download-info">
      <h2 className="font-serif text-xl text-[#1A1330]">Your information</h2>
      <p className="text-sm text-[#4B4567] mt-1">Get a copy of everything your account holds, as a page you can open, print or save as a PDF.</p>
      <AlertDialog>
        <AlertDialogTrigger asChild>
          <button type="button" disabled={busy} data-testid="account-download-info-button" className="mt-3 inline-flex items-center gap-2 rounded-full bg-[#3D1A78] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#2A0F5F] disabled:opacity-60 transition-colors">
            <Download size={16} aria-hidden="true" /> {busy ? "Preparing…" : "Download my information"}
          </button>
        </AlertDialogTrigger>
        <AlertDialogContent data-testid="account-download-info-dialog">
          <AlertDialogHeader>
            <AlertDialogTitle>Download your information?</AlertDialogTitle>
            <AlertDialogDescription>
              The file can include your child&apos;s records and your notes. If this phone or computer is shared, delete it from Downloads when you&apos;re done.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel data-testid="account-download-info-cancel">Cancel</AlertDialogCancel>
            <AlertDialogAction onClick={download} data-testid="account-download-info-confirm">Download</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      {msg && <p className="text-xs text-[#4B4567] mt-2" role="status" data-testid="account-download-info-status">{msg}</p>}
    </div>
  );
}
