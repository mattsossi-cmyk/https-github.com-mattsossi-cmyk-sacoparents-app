import { useState } from "react";
import { fmt, REPORT_NAME } from "./useLegalReport";
import { BrandHead, Closing, Foot, HowToRead, ReportInfo, Sources } from "./ReportParts";
import { Part1, Part2, Part3, Safety } from "./ReportParts123";

// The report sheet, exactly as it prints. `editable` adds the dashed editing panels (never printed); `isPro` shows the safety section.
export function ReportSheet({ view, editable, send, isPro, onFlash }) {
  const r = view.report, i = r.info || {};
  const final = ["final", "submitted_to_court"].includes(view.status);
  const byline = [fmt(final ? r.finalized_at : new Date().toISOString()), i.case_name, `Version ${view.version}`].filter(Boolean).join(" · ");
  const key = `${view.version}-${view.status}`;
  return (
    <section className="sheet" data-testid="lr-sheet" key={key}>
      <BrandHead badge={view.versionText} />
      <h1>SA CoParents Align — {REPORT_NAME}</h1>
      <div className="byline" data-testid="lr-byline">{byline}</div>
      <p>{view.text.intro}</p>
      <HowToRead text={view.text} />
      <ReportInfo view={view} editable={editable} send={send} />
      <Sources view={view} />
      <Part1 view={view} editable={editable} send={send} />
      <Part2 view={view} editable={editable} send={send} isPro={isPro} onFlash={onFlash} />
      {isPro && <Safety view={view} editable={editable} send={send} />}
      <Part3 view={view} editable={editable} send={send} />
      <Closing view={view} />
      <Foot />
    </section>
  );
}

export function Messages({ ui }) {
  return <>{ui.flash && <div className="flash no-print" role="alert" data-testid="lr-flash">{ui.flash}</div>}{ui.ok && <div className="ok no-print" role="status" data-testid="lr-ok">{ui.ok}</div>}</>;
}

export function ToolsSheet({ view, ui, send, legacyPdf }) {
  const [confirm, setConfirm] = useState(false);
  const [name, setName] = useState(view.report.info?.professional_name || "");
  const final = ["final", "submitted_to_court"].includes(view.status);
  const probs = view.finalizeProblems || [];
  return (
    <section className="sheet tools no-print" data-testid="lr-tools">
      <div className="tools-title">Professional tools — not part of the report</div>
      <Messages ui={ui} />
      {!final ? (
        <>
          <h3>Sign and finalize</h3>
          {probs.length ? <ul className="bullets finalize-problems" data-testid="lr-finalize-problems">{probs.map((p) => <li key={p}>{p}</li>)}</ul> : (
            <div className="sig">
              <label className="check"><input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} data-testid="lr-final-confirm" /><span>I confirm the professional's attestation in this report. It will be locked as version {view.version}.</span></label>
              <input type="text" value={name} onChange={(e) => setName(e.target.value)} placeholder="Type your full name" data-testid="lr-final-name" />
              <button type="button" className="btn btn-navy" onClick={() => send({ action: "finalize", confirm, name }, "Report signed and finalized.")} data-testid="lr-finalize-btn">Sign and finalize</button>
            </div>
          )}
          <p className="small muted">Parts 1 and 2 are drafted by the app from the parents' answers; approve every Part 2 row, complete Part 3, then sign. Finalizing locks this version and makes it available for the court packet.{view.version > 1 && " Starting a new version re-opens every Part 2 row for approval against the current answers."}</p>
        </>
      ) : (
        <div className="actions"><button type="button" className="btn btn-ghost" onClick={() => { if (window.confirm("Start a new version? The current version stays locked and on record.")) send({ action: "new_version" }, "New version started."); }} data-testid="lr-new-version-btn">Start a new version</button><span className="small muted">This version stays locked; the new one starts as a draft.</span></div>
      )}
      {view.versions?.length > 0 && <p className="small muted" data-testid="lr-versions">Earlier versions: {view.versions.map((v, i) => <span key={v.version}>{i > 0 ? ", " : ""}version {v.version} (final {fmt(v.finalized_at)}{v.legacy ? ", earlier format" : ""}){v.legacy && legacyPdf && <> · <a href={legacyPdf} download style={{ color: "var(--navy)", fontWeight: 600 }} data-testid={`lr-legacy-pdf-${v.version}`}>download PDF</a></>}</span>)}</p>}
    </section>
  );
}
