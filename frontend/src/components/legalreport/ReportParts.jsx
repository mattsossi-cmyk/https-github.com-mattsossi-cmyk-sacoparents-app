import { useState } from "react";
import { fmt, Or, REPORT_NAME } from "./useLegalReport";

export const Logo = () => (
  <svg viewBox="0 0 100 100" fill="none" aria-hidden="true"><rect x="4" y="4" width="92" height="92" rx="16" fill="#0f2d4a" /><circle cx="36" cy="38" r="10" fill="#c59b27" /><circle cx="64" cy="38" r="10" fill="#c59b27" /><path d="M22 68C22 56 32 48 50 48C68 48 78 56 78 68V76H22V68Z" fill="#ffffff" fillOpacity="0.9" /></svg>
);

export const BrandHead = ({ badge }) => (
  <div className="head" data-testid="lr-head">
    <div className="brand"><Logo /><div><div className="brand-name">SA CoParents Align</div><div className="brand-sub">{REPORT_NAME}</div></div></div>
    <div className="badge-wrap"><span className="badge">{REPORT_NAME}</span><span className="sub-badge" data-testid="lr-version-badge">{badge}</span></div>
  </div>
);

export const Foot = () => <div className="foot"><span>© 2026 SA CoParents Align</span><span>{REPORT_NAME}</span></div>;

export const Editor = ({ id, title, children }) => (
  <details className="editor no-print" data-testid={`lr-editor-${id}`}><summary>{title}</summary><div className="editor-body">{children}</div></details>
);

export function HowToRead({ text }) {
  return (
    <section data-testid="lr-how-to-read">
      <h2>How to read this report</h2>
      <p>{text.how_to_read}</p>
      <table className="stack kv"><thead><tr><th>Part</th><th>What it contains</th><th>Who writes it</th><th>Is it a finding?</th></tr></thead>
        <tbody>{text.how_rows.map((r) => <tr key={r[0]}><td className="label">{r[0]}</td><td data-label="What it contains">{r[1]}</td><td data-label="Who writes it">{r[2]}</td><td data-label="Is it a finding?">{r[3]}</td></tr>)}</tbody></table>
      <p><strong>Important notice.</strong> {text.notice}</p>
    </section>
  );
}

function infoRows(view) {
  const i = view.report.info || {};
  const court = [i.court, i.county ? `${i.county} County` : "", "Texas"].filter(Boolean).join(", ") + (i.cause_number ? `, Cause No. ${i.cause_number}` : "");
  const pro = [i.professional_name, i.credentials, i.license_number ? `License ${i.license_number}` : ""].filter(Boolean).join(", ");
  const period = i.period_from || i.period_to ? `${fmt(i.period_from)} to ${fmt(i.period_to)}` : "";
  return [["Case name", <Or v={i.case_name} />], ["Court and cause number", <Or v={i.court || i.cause_number ? court : ""} />],
    ["Parents", <>Parent A: <Or v={i.parent_a_name} /> · Parent B: <Or v={i.parent_b_name} /></>], ["Children", <Or v={i.children} ph="Initials and ages only" />],
    ["Appointed professional", <Or v={pro} />], ["Role", <Or v={view.roleNames[i.role] || i.role} />], ["Appointment", <span className="pre"><Or v={i.appointment} /></span>], ["Scope of appointment", <span className="pre"><Or v={i.scope} /></span>],
    ["Period covered", <Or v={period} />], ["Report version", view.versionText],
    ["Release to", `Court and attorneys of record, as the appointment allows${i.release_to_parents ? "; both parents (the safety section is never released to parents)" : ""}`]];
}

export function ReportInfo({ view, editable, send }) {
  const [info, setInfo] = useState(view.report.info || {});
  const set = (k, v) => setInfo((s) => ({ ...s, [k]: v }));
  return (
    <section data-testid="lr-report-info">
      <h2>Report information</h2>
      {editable && <p>Fill in every field before release. A report missing the appointment details or the scope cannot be finalized.</p>}
      <table className="stack kv"><thead><tr><th>Field</th><th>Entry</th></tr></thead>
        <tbody>{infoRows(view).map(([k, v]) => <tr key={k}><td className="label">{k}</td><td data-label={k}>{v}</td></tr>)}</tbody></table>
      {editable && (
        <Editor id="info" title="Edit report information">
          <div className="grid2">
            {view.infoFields.map(([k, label]) => (
              <label className="f" key={k}>{label}
                {k === "role" ? (
                  <select value={info.role || ""} onChange={(e) => set("role", e.target.value)} data-testid="lr-info-role"><option value="">Choose…</option>{view.professionalRoles.map((r) => <option key={r} value={r}>{view.roleNames[r]}</option>)}</select>
                ) : k === "scope" || k === "appointment" ? (
                  <textarea value={info[k] || ""} onChange={(e) => set(k, e.target.value)} data-testid={`lr-info-${k}`} />
                ) : (
                  <input type={k.startsWith("period_") ? "date" : "text"} value={info[k] || ""} onChange={(e) => set(k, e.target.value)} data-testid={`lr-info-${k}`} />
                )}
              </label>
            ))}
          </div>
          <label className="check"><input type="checkbox" checked={!!info.release_to_parents} onChange={(e) => set("release_to_parents", e.target.checked)} data-testid="lr-info-release" /><span>The appointment allows releasing the final report to both parents.</span></label>
          <div className="actions"><button type="button" className="btn btn-navy btn-small" onClick={() => send({ action: "set_info", info }, "Report information saved.")} data-testid="lr-save-info">Save report information</button></div>
        </Editor>
      )}
    </section>
  );
}

export function Sources({ view }) {
  const r = view.report, p3 = r.part3 || {};
  const cell = (x) => `${x?.status || "Not completed"}${x?.date ? `, ${fmt(x.date)}` : ""}`;
  return (
    <section data-testid="lr-sources">
      <h2>Sources and completion</h2>
      <p>{view.text.sources}</p>
      <table className="stack kv"><thead><tr><th>Source</th><th>Parent A</th><th>Parent B</th><th>Notes</th></tr></thead>
        <tbody>
          {(r.sources || []).map((s) => <tr key={s.label}><td className="label">{s.label}</td><td data-label="Parent A">{cell(s.a)}</td><td data-label="Parent B">{cell(s.b)}</td><td data-label="Notes">{s.note}</td></tr>)}
          <tr><td className="label">Professional interviews</td><td data-label="Interviews" colSpan={2}><span className="pre"><Or v={p3.interviews} ph="See Part 3" /></span></td><td data-label="Notes">Recorded by the professional in Part 3</td></tr>
          <tr><td className="label">Other records reviewed</td><td data-label="Records" colSpan={2}><span className="pre"><Or v={p3.records_reviewed} ph="See Part 3" /></span></td><td data-label="Notes">Listed by the professional in Part 3</td></tr>
        </tbody></table>
      <p><strong>Never included:</strong></p>
      <ul className="bullets">{view.text.never_included.map((t) => <li key={t}>{t}</li>)}</ul>
    </section>
  );
}

export function Closing({ view }) {
  const att = view.report.attestation, i = view.report.info || {};
  const rows = [["Signature", att ? `Signed electronically by ${att.name}` : ""], ["Name and credentials", att ? [att.name, i.credentials].filter(Boolean).join(", ") : ""], ["License number", att ? i.license_number : ""], ["Date", att ? fmt(att.at) : ""]];
  return (
    <section data-testid="lr-closing">
      <h2>Limitations and attestation</h2>
      <p><strong>Limitations.</strong> {view.text.limitations}</p>
      <p><strong>Closing statement.</strong> {view.text.closing}</p>
      <p><strong>Professional's attestation.</strong> {view.text.attestation}</p>
      <table className="stack kv"><tbody>{rows.map(([k, v]) => <tr key={k}><td className="label">{k}</td><td data-label={k} style={{ height: 34 }} data-testid={`lr-att-${k.toLowerCase().split(" ")[0]}`}>{v}</td></tr>)}</tbody></table>
    </section>
  );
}
