import { useState } from "react";
import { fmt, LABEL, Or } from "./useLegalReport";
import { Editor } from "./ReportParts";

const Qa = ({ e }) => {
  const a = e.answer == null ? <span className="missing">{e.missing === "not_included" ? "Not included" : "No answer given"}</span> : e.answer;
  return <span className="qa"><span className="q">{e.question}</span> {a}</span>;
};

const srcText = (entries) => {
  const seen = [];
  (entries || []).forEach((e) => { if (e.source) { const t = e.source.label + (e.source.date ? `, ${fmt(e.source.date)}` : ""); if (!seen.includes(t)) seen.push(t); } });
  return seen.length ? seen.map((s, i) => <span key={i} style={{ display: "block" }}>{s}</span>) : <span className="missing">—</span>;
};

export function Part1Table({ role, view }) {
  const p1 = (view.report.part1 || {})[role] || {}, summ = (view.report.part1_summary || {})[role] || {};
  const col = `What ${LABEL[role]} reports`;
  return (
    <table className="stack" data-testid={`lr-part1-table-${role}`}><thead><tr><th style={{ width: "24%" }}>Topic</th><th>{col}</th><th style={{ width: "22%" }}>Source</th></tr></thead>
      <tbody>{view.topics.map((t) => <tr key={t.key}><td className="label">{t.label}</td><td data-label={col}>{summ[t.key] && <span className="summary">{summ[t.key]}</span>}{(p1[t.key] || []).map((e, i) => <Qa key={i} e={e} />)}</td><td data-label="Source">{srcText(p1[t.key])}</td></tr>)}</tbody></table>
  );
}

function SummaryEditor({ view, send }) {
  const [vals, setVals] = useState(() => ({ a: { ...(view.report.part1_summary?.a || {}) }, b: { ...(view.report.part1_summary?.b || {}) } }));
  const flags = view.wordingFlags || {};
  return (
    <Editor id="summaries" title="Write Part 1 summaries">
      <p className="small muted">Optional one-sentence summary per topic, shown above that parent's answers. Use "reports, states, describes, says, indicates"; avoid "claims, admits, alleges, insists, concedes".</p>
      {["a", "b"].map((p) => <div key={p}><h3>{LABEL[p]}</h3>{view.topics.map((t) => { const f = flags[`summary:${p}:${t.key}`]; return (
        <div key={t.key} style={{ marginBottom: 8 }}><label className="f">{t.label}<textarea value={vals[p][t.key] || ""} placeholder={`${LABEL[p]} reports …`} onChange={(e) => setVals((s) => ({ ...s, [p]: { ...s[p], [t.key]: e.target.value } }))} data-testid={`lr-summary-${p}-${t.key}`} /></label>
          <div className="actions"><button type="button" className="btn btn-ghost btn-small" onClick={() => send({ action: "set_summary", parent: p, topic: t.key, text: vals[p][t.key] || "" }, "Summary saved.")} data-testid={`lr-save-summary-${p}-${t.key}`}>Save summary</button>{f && <span className="flag">Wording check: avoid "{f.join('", "')}"</span>}</div></div>); })}</div>)}
    </Editor>
  );
}

export function Part1({ view, editable, send }) {
  const names = view.report.info || {};
  return (
    <section data-testid="lr-part1">
      <h2>Part 1: Parental Statements — What Each Parent Says</h2>
      <p>{view.text.part1_a}</p><p>{view.text.part1_b}</p>
      {["a", "b"].map((p) => <div key={p}><h3>{names[`parent_${p}_name`] || LABEL[p]} ({LABEL[p]}) — statements</h3><Part1Table role={p} view={view} /></div>)}
      <p>{view.text.part1_note}</p>
      {editable && <SummaryEditor view={view} send={send} />}
    </section>
  );
}

function RowCard({ t, row, view, send, onFlash }) {
  const [v, setV] = useState({ category: row.category, reason: row.override_reason || "", align: row.align || "", differ: row.differ || "", one_parent: row.one_parent || "" });
  const f = (view.wordingFlags || {})[`part2:${t.key}`];
  const save = async () => {
    if (v.category !== row.category) {
      if (v.category !== row.category_auto && !v.reason.trim()) { onFlash?.("Please give a reason for changing the category."); return; }
      const ok = await send({ action: "set_category", topic: t.key, category: v.category, reason: v.reason });
      if (!ok) return;
    }
    send({ action: "edit_row", topic: t.key, align: v.align, differ: v.differ, one_parent: v.one_parent }, `${t.label} saved and approved.`);
  };
  return (
    <div className="card" data-testid={`lr-row-card-${t.key}`}>
      <h3>{t.label} {row.draft ? <span className="pill draft">Draft</span> : <span className="pill approved">Approved</span>}</h3>
      <div className="grid2">
        <label className="f">Category<select value={v.category} onChange={(e) => setV({ ...v, category: e.target.value })} data-testid={`lr-cat-${t.key}`}>{Object.keys(view.categoryLabels).map((c) => <option key={c} value={c}>{view.categoryLabels[c]}{c === row.category_auto ? " (from the answers)" : ""}</option>)}</select></label>
        <label className="f">Reason, if changed<input type="text" value={v.reason} onChange={(e) => setV({ ...v, reason: e.target.value })} data-testid={`lr-reason-${t.key}`} /></label>
      </div>
      <label className="f">Where they align<textarea value={v.align} onChange={(e) => setV({ ...v, align: e.target.value })} data-testid={`lr-align-${t.key}`} /></label>
      <label className="f">Where they differ<textarea value={v.differ} onChange={(e) => setV({ ...v, differ: e.target.value })} data-testid={`lr-differ-${t.key}`} /></label>
      <label className="f">Only one parent's answer available<textarea value={v.one_parent} onChange={(e) => setV({ ...v, one_parent: e.target.value })} data-testid={`lr-one-${t.key}`} /></label>
      <div className="actions">
        {row.draft && <button type="button" className="btn btn-navy btn-small" onClick={() => send({ action: "approve_row", topic: t.key }, `${t.label} approved.`)} data-testid={`lr-approve-${t.key}`}>Approve as written</button>}
        <button type="button" className="btn btn-ghost btn-small" onClick={save} data-testid={`lr-save-row-${t.key}`}>Save changes{row.draft ? " and approve" : ""}</button>
        {f && <span className="flag">Wording check: avoid "{f.join('", "')}"</span>}
      </div>
    </div>
  );
}

export function Part2({ view, editable, send, isPro, onFlash }) {
  const cat = (c) => view.categoryLabels[c] || c;
  const p2 = view.report.part2 || {};
  return (
    <section data-testid="lr-part2">
      <h2>Part 2: Assessment Comparison — Where Parents Align and Differ</h2>
      <p>{view.text.part2_a}</p><p>{view.text.part2_b}</p>
      <h3>Categories</h3>
      <table className="stack kv"><thead><tr><th style={{ width: "22%" }}>Category</th><th>Use it when</th><th>Example</th></tr></thead><tbody>{view.categoryHelp.map((c) => <tr key={c[0]}><td className="label" style={{ width: "22%" }}>{cat(c[0])}</td><td data-label="Use it when">{c[1]}</td><td data-label="Example">{c[2]}</td></tr>)}</tbody></table>
      <h3>Comparison by topic</h3>
      <table className="stack" data-testid="lr-part2-table"><thead><tr><th style={{ width: "17%" }}>Topic</th><th style={{ width: "15%" }}>Category</th><th style={{ width: "24%" }}>Where they align</th><th style={{ width: "28%" }}>Where they differ</th><th style={{ width: "16%" }}>Sources</th></tr></thead>
        <tbody>{view.topics.map((t) => { const row = p2[t.key]; if (!row) return null; const differ = (row.differ || "") + (row.one_parent ? `${row.differ ? "\n" : ""}Not a disagreement — ${row.one_parent}` : ""); return (
          <tr key={t.key} data-testid={`lr-part2-row-${t.key}`}><td className="label">{t.label}</td>
            <td data-label="Category"><span className="pill cat">{cat(row.category)}</span>{isPro && <><br />{row.draft ? <span className="pill draft" data-testid={`lr-draft-pill-${t.key}`}>Draft — app-generated</span> : <span className="pill approved">Approved</span>}</>}{row.override_reason && <><br /><span className="small muted">Changed from "{cat(row.category_auto)}": {row.override_reason}</span></>}</td>
            <td data-label="Where they align" className="pre">{row.align || <span className="missing">—</span>}</td>
            <td data-label="Where they differ" className="pre">{differ || <span className="missing">None reported.</span>}</td>
            <td data-label="Sources">{row.sources || <span className="missing">—</span>}</td></tr>); })}</tbody></table>
      {isPro && <p className="small">{view.text.part2_draft}</p>}
      {editable && <Editor id="part2" title="Review and approve the comparison">{view.topics.map((t) => p2[t.key] && <RowCard key={t.key} t={t} row={p2[t.key]} view={view} send={send} onFlash={onFlash} />)}</Editor>}
    </section>
  );
}

export function Safety({ view, editable, send }) {
  const items = view.report.safety || [];
  const [notes, setNotes] = useState(() => Object.fromEntries(items.map((s) => [s.id, s.note || ""])));
  return (
    <section className="no-print" data-testid="lr-safety">
      <h2>Safety and protective concerns (professional only)</h2>
      <p>{view.text.safety_a}</p>
      <ul className="bullets">{view.text.safety_bullets.map((b) => { const [lead, ...rest] = b.split(": "); return <li key={b}><strong>{lead}:</strong> {rest.join(": ")}</li>; })}</ul>
      <table className="stack"><thead><tr><th>Concerns</th><th>Topic</th><th>Date</th><th>Professional's note</th></tr></thead>
        <tbody>{items.length === 0 ? <tr><td colSpan={4} className="missing">No safety items are recorded on this case.</td></tr> : items.map((s) => (
          <tr key={s.id} data-testid={`lr-safety-${s.id}`}><td className="label">{s.raised_by ? LABEL[s.raised_by] : "Case"}</td><td data-label="Topic">{s.topic}</td><td data-label="Date">{fmt(s.date)}</td>
            <td data-label="Professional's note">{editable ? <><textarea value={notes[s.id] || ""} onChange={(e) => setNotes({ ...notes, [s.id]: e.target.value })} data-testid={`lr-safety-note-${s.id}`} /><button type="button" className="btn btn-ghost btn-small no-print" style={{ marginTop: 6 }} onClick={() => send({ action: "add_safety_note", id: s.id, note: notes[s.id] || "" }, "Note saved.")} data-testid={`lr-save-safety-${s.id}`}>Save note</button></> : <span className="pre"><Or v={s.note} ph="—" /></span>}</td></tr>))}</tbody></table>
      <p>{view.text.safety_911}</p>
    </section>
  );
}

export function Part3({ view, editable, send }) {
  const [p3, setP3] = useState(view.report.part3 || {});
  const set = (k, v) => setP3((s) => ({ ...s, [k]: v }));
  return (
    <section data-testid="lr-part3">
      <h2>Part 3: Professional Findings — What the Professional Concludes</h2>
      <p>{view.text.part3}</p>
      {editable ? (
        <>
          <p className="small muted no-print">Everything in Part 3, including its safety field, goes wherever the final report is released{view.report.info?.release_to_parents ? ", including to both parents." : "."} The separate safety section is never released to parents or printed.</p>
          <h3>Methods</h3>
          {view.part3Methods.map(([k, lbl]) => <label className="f" key={k}>{lbl}<textarea value={p3[k] || ""} onChange={(e) => set(k, e.target.value)} data-testid={`lr-p3-${k}`} /></label>)}
          {view.part3Sections.map(([k, lbl]) => { const f = (view.wordingFlags || {})[`part3:${k}`]; return <div key={k}><h3>{lbl}</h3><textarea value={p3[k] || ""} onChange={(e) => set(k, e.target.value)} aria-label={lbl} data-testid={`lr-p3-${k}`} />{f && <span className="flag" data-testid={`lr-p3-flag-${k}`}>Wording check: avoid "{f.join('", "')}" — use Parent A / Parent B and reporting verbs.</span>}</div>; })}
          <div className="actions no-print"><button type="button" className="btn btn-navy btn-small" onClick={() => send({ action: "set_part3", part3: p3 }, "Part 3 saved.")} data-testid="lr-save-part3">Save Part 3</button></div>
        </>
      ) : (
        <>
          <h3>Methods</h3>
          <ul className="bullets">{view.part3Methods.map(([k, lbl]) => <li key={k}><strong>{lbl}:</strong> <span className="pre"><Or v={p3[k]} ph="Not completed" /></span></li>)}</ul>
          {view.part3Sections.map(([k, lbl]) => <div key={k}><h3>{lbl}</h3><p className="pre" data-testid={`lr-p3-read-${k}`}><Or v={p3[k]} ph="Not completed" /></p></div>)}
        </>
      )}
    </section>
  );
}
