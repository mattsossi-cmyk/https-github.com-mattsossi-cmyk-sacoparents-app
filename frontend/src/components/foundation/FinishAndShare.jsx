import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";
import { AlignCodeBox } from "./AlignCodeBox";

const errText = (e, fallback) => e?.response?.data?.detail || fallback;

// "Mark as finished" for the parent's own statement, then a "Share with Align" button that sends only on tap.
export function FinishAndShare({ fb }) {
  const { user } = useAuth();
  const [finishedAt, setFinishedAt] = useState(null);
  const [share, setShare] = useState(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");

  useEffect(() => {
    if (!user) return;
    api.get("/foundation-builder/me").then(({ data }) => setFinishedAt(data.finished_at || null)).catch(() => {});
    api.get("/foundation-share/align").then(({ data }) => setShare(data)).catch(() => {});
  }, [user]);

  const started = Object.values(fb.fields || {}).some((v) => (v || "").trim());
  // Clearing every answer un-finishes the statement (the server does the same on save).
  useEffect(() => {
    if (started) return;
    setFinishedAt(null);
    setNote("");
  }, [started]);

  if (!user) return null;
  const finished = !!finishedAt && started;

  const toggleFinished = async () => {
    setBusy(true);
    setNote("");
    try {
      if (!finished && !(await fb.save())) throw new Error("save");
      const { data } = await api.post("/foundation-builder/me/finished", { finished: !finished });
      setFinishedAt(data.finished_at || null);
      setShare((await api.get("/foundation-share/align")).data);
    } catch (e) {
      setNote(errText(e, "Couldn't save that. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const sendToAlign = async () => {
    setBusy(true);
    setNote("");
    try {
      const { data } = await api.post("/foundation-share/align");
      setShare((s) => ({ ...s, shared_at: data.shared_at, shared_from: "builder" }));
      setNote("Sent. Align will also email you a short notice.");
    } catch (e) {
      setNote(errText(e, "Couldn't share right now. Nothing was sent."));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div data-testid="foundation-finish-share" className="mt-4 rounded-xl border border-purple-100 bg-purple-50/50 p-3 space-y-2">
      {finished ? (
        <p data-testid="foundation-finished-badge" className="text-xs font-bold text-emerald-700">
          <i className="fa-solid fa-circle-check mr-1"></i> You marked your statement finished.
        </p>
      ) : (
        <p className="text-xs text-slate-600">When your statement says what you want it to, mark it finished.</p>
      )}
      <button type="button" data-testid="foundation-mark-finished" disabled={busy || (!finished && !started)} onClick={toggleFinished} className="w-full py-2.5 rounded-full border border-purple-700 text-purple-800 text-xs font-bold hover:bg-white disabled:opacity-50 transition-colors">
        {finished ? "Mark as not finished" : "Mark as finished"}
      </button>
      {finished && share?.can_share && (
        <div data-testid="foundation-align-share" className="pt-1 space-y-2">
          <AlignCodeBox hasToken={share.has_token} onChange={(has) => setShare((s) => ({ ...s, has_token: has }))} />
          <button type="button" data-testid="foundation-share-align" disabled={busy || !share.has_token} onClick={sendToAlign} className="w-full py-2.5 rounded-full bg-purple-700 hover:bg-purple-800 disabled:opacity-60 text-white text-xs font-bold transition-colors">
            {share.shared_from === "builder" ? "Send again to Align (replaces your earlier one)" : share.shared_at ? "Share with Align (replaces the one you sent before)" : "Share with Align"}
          </button>
          <p data-testid="foundation-share-who" className="text-[0.6875rem] text-slate-600 leading-snug">
            {share.who_sees}{" "}
            <Link to="/privacy-notice#foundation-align" data-testid="foundation-share-privacy-link" className="font-bold text-purple-800 underline">
              How sharing works
            </Link>
          </p>
          {share.shared_at && share.shared_from && share.shared_from !== "builder" && (
            <p data-testid="foundation-shared-other" className="text-[0.6875rem] text-slate-600">
              Align has the Foundation Statement you shared from your statement page on {new Date(share.shared_at).toLocaleDateString([], { dateStyle: "medium" })}. Sending this one replaces it.
            </p>
          )}
          {share.shared_at && (!share.shared_from || share.shared_from === "builder") && (
            <p data-testid="foundation-shared-at" className="text-[0.6875rem] font-semibold text-emerald-700">
              <i className="fa-solid fa-circle-check mr-1"></i>
              Align received it {new Date(share.shared_at).toLocaleDateString([], { dateStyle: "medium" })} at{" "}
              {new Date(share.shared_at).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}
            </p>
          )}
        </div>
      )}
      {note && <p role="status" data-testid="foundation-share-note" className="text-[0.6875rem] font-semibold text-slate-700">{note}</p>}
    </div>
  );
}
