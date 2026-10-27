import React, { useEffect, useState } from "react";

import { api } from "../../lib/api";
import { CardSharePreview } from "./CardSharePreview";

const when = (iso) =>
  `${new Date(iso).toLocaleDateString([], { dateStyle: "medium" })} at ${new Date(iso).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}`;
const errText = (e, fallback) => e?.response?.data?.detail || fallback;

function SharedNote({ id, share }) {
  if (!share?.shared_at) return null;
  if (share.shared_from === "card") {
    return <p className="fs-shared" data-testid={`fs-shared-at-${id}`}>Align received this statement {when(share.shared_at)}.</p>;
  }
  return (
    <p className="fs-hint" data-testid={`fs-shared-other-${id}`}>
      Align has your step-by-step statement from {when(share.shared_at)}. Sharing this card replaces it.
    </p>
  );
}

// Save the card to the parent's own account, or save it and check exactly what Align would receive first.
export function CardSaveShare({ parent, values, filled, card }) {
  const id = parent.toLowerCase();
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [preview, setPreview] = useState(null);
  const [share, setShare] = useState(null);
  const saved = card.isSaved(values);

  useEffect(() => {
    api.get("/foundation-share/align").then(({ data }) => setShare(data)).catch(() => {});
  }, []);

  const save = async () => {
    setBusy(true);
    setNote("");
    try {
      await card.save(values);
      return true;
    } catch (e) {
      setNote(errText(e, "Couldn't save. Please try again."));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const saveAndShare = async () => {
    if (!saved && !(await save())) return;
    setBusy(true);
    try {
      setPreview((await api.get("/foundation-card/me/align-preview")).data);
    } catch (e) {
      setNote(errText(e, "Couldn't get your statement ready. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const status = saved
    ? `Saved to your account ${when(card.saved.saved_at)}. Only you can see it.`
    : card.hasSaved
      ? "You have changes that aren't saved yet."
      : "Not saved yet. Tap Save to keep it in your account.";

  return (
    <div className="fs-save" data-testid={`fs-save-area-${id}`}>
      <p className={`fs-save-status${saved ? " is-saved" : ""}`} data-testid={`fs-save-status-${id}`}>{status}</p>
      <div className="fs-actions">
        <button type="button" className="fs-btn" disabled={busy || saved || !filled} onClick={save} data-testid={`fs-save-${id}`}>
          {saved ? "Saved" : "Save"}
        </button>
        <button type="button" className="fs-btn fs-btn-primary" disabled={busy || !filled} onClick={saveAndShare} data-testid={`fs-save-share-${id}`}>
          Save and share with Align
        </button>
      </div>
      {note && <p role="status" className="fs-hint" data-testid={`fs-save-note-${id}`}>{note}</p>}
      <SharedNote id={id} share={share} />
      {preview && (
        <CardSharePreview
          parent={parent}
          preview={preview}
          setPreview={setPreview}
          onShared={(at) => setShare((s) => ({ ...s, shared_at: at, shared_from: "card" }))}
        />
      )}
    </div>
  );
}
