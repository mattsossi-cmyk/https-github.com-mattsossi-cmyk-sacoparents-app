import { useState } from "react";
import { fmt } from "./useLegalReport";

const STATUS = { sent: "sent", skipped: "skipped (test address)", failed: "failed", no_address: "no address on file" };

export function FinalizePanel({ view, send, busy, pdfUrl }) {
  const [confirm, setConfirm] = useState(false);
  const [name, setName] = useState("");
  const final = ["final", "submitted_to_court"].includes(view.status);
  const probs = view.problems || [];
  return (
    <div className="row" style={{ marginBottom: 10 }} data-testid="lr-finalize">
      {!final ? (
        <>
          <b>Finalize</b>
          {probs.length ? <ul className="probs" data-testid="lr-problems">{probs.map((p) => <li key={p}>{p}</li>)}</ul> : <div className="okbox" data-testid="lr-ready">Every page fits, every limit is met and every category is confirmed. Ready to sign.</div>}
          <label className="ck" style={{ fontSize: 12.5 }}><input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} data-testid="lr-final-confirm" /><span>I confirm the Professional's verification printed on report page 4; it covers the report and Exhibit A. This version will be locked, hashed and released to the Court and both parties at the same time.</span></label>
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Type your full name to sign" data-testid="lr-final-name" />
          <button type="button" className="btn" disabled={busy || !confirm || !name.trim() || probs.length > 0} onClick={() => send({ action: "finalize", confirm, name }, "Report finalized and released.")} data-testid="lr-finalize-btn">Sign, finalize and release</button>
        </>
      ) : (
        <>
          <b>Final, version {view.version} · {fmt(view.finalized_at)}</b>
          <span className="hint">Signed electronically by {view.attestation?.name}. SHA-256 {view.pdf_sha256?.slice(0, 16)}…</span>
          {view.delivery && <div className="hint" data-testid="lr-delivery">Released {fmt(view.delivery.released_at)}: {view.delivery.recipients.map((r) => `${r.to_role} — ${STATUS[r.status] || r.status}`).join(" · ")}</div>}
          <div className="inline">
            <a href={pdfUrl} download className="btn" data-testid="lr-final-pdf">Download the filed PDF</a>
            <button type="button" className="btn ghost" onClick={() => { if (window.confirm("Start a new version? This version stays locked and on record; every category must be confirmed again.")) send({ action: "new_version" }, "New version started."); }} data-testid="lr-new-version-btn">Start a new version</button>
          </div>
        </>
      )}
      {view.versions?.length > 0 && <div className="hint" data-testid="lr-versions">Earlier versions: {view.versions.map((v, i) => <span key={v.version}>{i > 0 ? " · " : ""}v{v.version} ({fmt(v.finalized_at)}{v.legacy ? ", earlier format" : ""}) <a href={v.legacy ? pdfUrl.replace(/\/pdf$/, "/legacy.pdf") : `${pdfUrl}?version=${v.version}`} download data-testid={`lr-version-pdf-${v.version}`}>PDF</a></span>)}</div>}
    </div>
  );
}
