import React, { useState } from "react";
import { Link } from "react-router-dom";

import { api } from "../../lib/api";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "../ui/dialog";
import { AlignCodeBox } from "./AlignCodeBox";

const errText = (e, fallback) => e?.response?.data?.detail || fallback;

const TOPICS = {
  child_name: "Child's initials",
  needs: "What my child needs",
  priorities: "Values I want to pass on",
  parent_commitment: "My commitment as a parent",
  wellness_tech: "Emotional wellness",
  commitments: "Commitments",
};

function SentFields({ id, fields }) {
  return (
    <dl className="fs-sent-fields" data-testid={`fs-share-fields-${id}`}>
      {Object.entries(fields).map(([k, v]) => (
        <div key={k} data-testid={`fs-share-field-${id}-${k}`}>
          <dt>{TOPICS[k] || k}</dt>
          <dd>{Array.isArray(v) ? <ul>{v.map((x, i) => <li key={i}>{x}</li>)}</ul> : v}</dd>
        </div>
      ))}
    </dl>
  );
}

// Exactly what Align would receive; nothing is sent until the parent taps Share with Align.
export function CardSharePreview({ parent, preview, setPreview, onShared, sharePath = "/foundation-card/me/share", shareBody }) {
  const id = parent.toLowerCase();
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [sent, setSent] = useState(false);
  const close = () => setPreview(null);

  const send = async () => {
    setBusy(true);
    setNote("");
    try {
      const { data } = await api.post(sharePath, shareBody);
      onShared(data.shared_at);
      setSent(true);
      setNote("Sent. Align will also email you a short notice.");
    } catch (e) {
      setNote(errText(e, "Couldn't share right now. Nothing was sent."));
    } finally {
      setBusy(false);
    }
  };

  const mine = sharePath.startsWith("/foundation-card") ? "card" : "statement";
  const label = preview.shared_from === mine ? "Send again (replaces your earlier one)" : preview.shared_at ? "Share with Align (replaces the one you sent before)" : "Share with Align";
  return (
    <Dialog open onOpenChange={(o) => !o && close()}>
      <DialogContent className="fs-share-dialog max-h-[90vh] w-[calc(100%-24px)] overflow-y-auto rounded-xl sm:max-w-lg" data-testid={`fs-share-dialog-${id}`}>
        <DialogHeader>
          <DialogTitle>Check what will be sent to SA CoParents Align</DialogTitle>
          <DialogDescription>This is exactly what Align will receive. Nothing is sent until you tap Share with Align.</DialogDescription>
        </DialogHeader>
        <section className="fs-sent" data-testid={`fs-share-sent-${id}`}>
          <p className="fs-preview-label">Title</p>
          <p className="fs-sent-title" data-testid={`fs-share-title-${id}`}>{preview.title}</p>
          <p className="fs-preview-label">Statement</p>
          <pre className="fs-sent-content" data-testid={`fs-share-content-${id}`}>{preview.content}</pre>
          <p className="fs-preview-label">Answers by topic</p>
          <SentFields id={id} fields={preview.fields} />
          {preview.truncated && (
            <p className="fs-hint" data-testid={`fs-share-truncated-${id}`}>
              Align takes up to 5,000 characters of statement text, so the text above stops there. Every answer is still sent in the answers by topic.
            </p>
          )}
          <p className="fs-hint" data-testid={`fs-share-also-${id}`}>
            {mine === "card"
              ? "Also sent: your Align invitation code (kept hidden here) and the date you share it, as the date you finished. "
              : "Also sent: your Align invitation code (kept hidden here) and the date you signed, as the date you finished. "}
            Not sent: your name, email, role, case code or your co-parent&rsquo;s statement.{mine === "card" && " Sharing marks your statement finished."}
          </p>
        </section>
        <AlignCodeBox prefix="card" hasToken={preview.has_token} onChange={(has) => setPreview({ ...preview, has_token: has })} />
        {!preview.sending_on && (
          <p role="note" className="fs-share-off" data-testid={`fs-share-off-${id}`}>
            Sharing with Align is switched off right now, so nothing can be sent yet. Your statement is saved in your account.
          </p>
        )}
        <p className="fs-hint" data-testid={`fs-share-who-${id}`}>
          {preview.who_sees}{" "}
          <Link to="/privacy-notice#foundation-align" className="font-bold text-purple-800 underline" data-testid={`fs-share-privacy-${id}`}>
            How sharing works
          </Link>
        </p>
        {note && <p role="status" className="fs-shared" data-testid={`fs-share-note-${id}`}>{note}</p>}
        <div className="fs-actions">
          <button type="button" className="fs-btn" onClick={close} data-testid={`fs-share-cancel-${id}`}>{sent ? "Close" : "Not now"}</button>
          <button
            type="button"
            className="fs-btn fs-btn-primary"
            disabled={busy || sent || !preview.sending_on || !preview.has_token}
            onClick={send}
            data-testid={`fs-share-confirm-${id}`}
          >
            {label}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
