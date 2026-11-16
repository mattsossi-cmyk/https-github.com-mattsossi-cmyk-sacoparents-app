import { useState } from "react";
import { Counter, LABEL, useDraftText, words } from "./useLegalReport";
import { TopicStrip } from "./TopicStrip";

export function Section({ id, title, status, done, opened, send, children }) {
  const onToggle = (e) => { if (e.target.open && !opened.includes(id)) send({ action: "open_section", section: id }, ""); };
  return (
    <details className="sec" onToggle={onToggle} data-testid={`lr-sec-${id}`}>
      <summary><span style={{ display: "flex", alignItems: "center" }}><span className={`dot ${done ? "on" : ""}`} />{title}</span><span className="n">{status}</span></summary>
      <div className="secbody">{children}</div>
    </details>
  );
}

export function Text({ value, onSave, multi, max, placeholder, testId, rows }) {
  const d = useDraftText(value, onSave);
  const T = multi ? "textarea" : "input";
  return (
    <div>
      <T type={multi ? undefined : "text"} value={d.value} onChange={d.onChange} onBlur={d.onBlur} placeholder={placeholder} rows={rows} data-testid={testId} aria-label={placeholder} />
      {max ? <Counter n={words(d.value)} max={max} label={testId} /> : null}
    </div>
  );
}

export function Sources({ view, send }) {
  const sel = view.selections.sources || {};
  const toggle = (k, on) => send({ action: "set_selections", selections: { sources: { [k]: on } } });
  return (
    <>
      <p className="hint">Only court-selected sources can be included. A source not completed is never counted against a parent. "Reviewed by the professional" dates are recorded automatically from your review actions.</p>
      {view.sources.map((s) => (
        <label key={s.key} className={`ck ${s.selectable ? "" : "dis"}`} data-testid={`lr-src-${s.key}`}>
          <input type="checkbox" checked={!!sel[s.key]} disabled={!s.selectable} onChange={(e) => toggle(s.key, e.target.checked)} data-testid={`lr-src-ck-${s.key}`} />
          <span><b>{s.name}</b>{s.selectable ? "" : " — Not selected by the Court"}<br />
            <span className="hint">{s.joint ? s.joint : `Parent A: ${s.a} · Parent B: ${s.b}`} · {s.reviewed}</span></span>
        </label>
      ))}
    </>
  );
}

const PO = [["none", "None reported"], ["in_effect", "In effect"], ["pending", "Application pending"], ["expired", "Expired"]];
const SCR = { no_factors: "No factors identified", factors: "Safety factors identified — safeguards apply", incomplete: "Not completed by both parents" };

export function SafetySec({ view, send }) {
  const f = view.selections.safety, L = view.locks || {};
  const [reason, setReason] = useState(view.screening_override?.reason || "");
  const set = (patch) => send({ action: "set_selections", selections: { safety: patch } });
  return (
    <>
      <div className="lockbox" data-testid="lr-safety-order">
        <b>Family violence / IPV as recorded in the Order of Referral § 3</b>{L.order ? " (read-only)" : " (no Order on file — set by the professional)"}
        {[["alleged", "One or both parties have alleged family violence or IPV"], ["noEvidence", "No evidence presented to the Court at referral"], ["notDetermined", "The Court has not determined whether FV / IPV occurred"]].map(([k, t]) => (
          <label key={k} className={`ck ${L.order ? "dis" : ""}`}><input type="checkbox" checked={!!f[k]} disabled={!!L.order} onChange={(e) => set({ [k]: e.target.checked })} data-testid={`lr-fv-${k}`} />{t}</label>
        ))}
      </div>
      <div className="row">
        <b>Protective order</b>
        <div className="inline">
          <select value={f.po} disabled={!!L.po} onChange={(e) => set({ po: e.target.value })} data-testid="lr-po">{PO.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select>
          {L.po && <span className="hint">Recorded on the Order — read-only.</span>}
        </div>
        {f.po !== "none" && <div className="two">
          <Text value={f.poCause} onSave={(v) => set({ poCause: v })} placeholder="Cause number" testId="lr-po-cause" />
          <Text value={f.poCourt} onSave={(v) => set({ poCourt: v })} placeholder="Court" testId="lr-po-court" />
          <Text value={f.poExpires} onSave={(v) => set({ poExpires: v })} placeholder="Expires (e.g. March 1, 2027)" testId="lr-po-expires" />
        </div>}
      </div>
      <div className="row">
        <label className="ck"><input type="checkbox" checked={!!f.stip} onChange={(e) => set({ stip: e.target.checked })} data-testid="lr-stip" /><span><b>Stipulation</b> of no family violence / IPV factors entered by the parties</span></label>
        {f.stip && <Text value={f.stipSource} onSave={(v) => set({ stipSource: v })} placeholder="Source of the stipulation (e.g. Agreed stipulation filed April 2, 2026)" testId="lr-stip-source" />}
        <p className="hint">A stipulation never turns safeguards off and never replaces your separate screening.</p>
      </div>
      <div className="lockbox" data-testid="lr-screening">
        <b>Your separate screening of each parent</b> (recorded automatically): {SCR[f.screening]} · {f.screenDates}
        {f.screening === "incomplete" && (
          <div style={{ marginTop: 6 }}>
            <p className="hint">Finalize is blocked while screening is not completed, unless you record an override reason (logged).</p>
            <textarea value={reason} onChange={(e) => setReason(e.target.value)} placeholder="Reason for finalizing without a completed screening" data-testid="lr-override-reason" />
            <button type="button" className="btn ghost small" onClick={() => send({ action: "screening_override", reason }, "Override recorded.")} data-testid="lr-override-btn">Record override</button>
            {view.screening_override?.reason && <p className="hint">Recorded {view.screening_override.at?.slice(0, 10)}: {view.screening_override.reason}</p>}
          </div>
        )}
      </div>
      <p className="hint">The report never names which party alleged, sought a protective order or disclosed anything, and never shows screening answers.</p>
    </>
  );
}

export function InfoSec({ view, send }) {
  const i = view.info || {};
  const set = (k) => (v) => send({ action: "set_info", info: { [k]: v } });
  return (
    <>
      <Text value={i.court} onSave={set("court")} placeholder="Court · Cause No." testId="lr-info-court" />
      <div className="two">
        <Text value={i.childLine} onSave={set("childLine")} placeholder="Child (initials and age, e.g. E.T., age 8)" testId="lr-info-child" />
        <Text value={i.childStage} onSave={set("childStage")} placeholder="Stage (e.g. school age)" testId="lr-info-stage" />
      </div>
      <Text value={i.professional} onSave={set("professional")} placeholder="Appointed professional line (name, credentials, license, appointed date)" testId="lr-info-pro" />
      <Text value={i.signerLine} onSave={set("signerLine")} placeholder="Name and credentials as signed" testId="lr-info-signer" />
      <Text value={i.scope} onSave={set("scope")} multi rows={2} placeholder="Scope of the appointment" testId="lr-info-scope" />
      <Text value={i.period} onSave={set("period")} placeholder="Period covered" testId="lr-info-period" />
      <p className="hint">Use the child's initials only, including inside quotes. Parent A is listed first by fixed rule.</p>
    </>
  );
}

export function Comparison({ view, send }) {
  const cats = Object.entries(view.menus.categories);
  const groups = view.sources.filter((s) => s.group && view.selections.sources[s.key]);
  const shown = view.rows.filter((r) => view.selections.sources[r.src]).map((r) => ({ key: r.key, label: r.topic, cat: r.category }));
  const jump = (t) => document.querySelector(`[data-testid="lr-row-${t.key}"]`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  return (
    <>
      <TopicStrip topics={shown} onPick={jump} testId="lr-topic-strip" />
      <p className="hint">Only questions both parents were asked in the same words are compared. Confirm every category; edit the summary in plain words (A: … B: …). Withholding an answer shows "Not included" and is logged.</p>
      {groups.map((g) => (
        <div key={g.key}>
          <p style={{ margin: "6px 0 4px", fontWeight: "bold", fontSize: 12 }}>{g.group}</p>
          {view.rows.filter((r) => r.src === g.key).map((r) => <RowEditor key={r.key} r={r} cats={cats} send={send} />)}
        </div>
      ))}
    </>
  );
}

function RowEditor({ r, cats, send }) {
  const set = (patch) => send({ action: "set_row", key: r.key, ...patch }, patch.confirmed ? "Category confirmed." : "Saved.");
  return (
    <div className="row" data-testid={`lr-row-${r.key}`}>
      <div className="inline" style={{ justifyContent: "space-between" }}>
        <b>{r.topic}</b>
        <label className="ck" style={{ alignItems: "center" }}><input type="checkbox" checked={r.confirmed} onChange={(e) => set({ confirmed: e.target.checked })} data-testid={`lr-row-confirm-${r.key}`} />{r.confirmed ? "Confirmed by professional" : "Confirm"}</label>
      </div>
      <div className="inline">
        <select value={r.category} onChange={(e) => set({ category: e.target.value, confirmed: false })} data-testid={`lr-row-cat-${r.key}`}>{cats.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select>
        {r.category !== r.category_auto && <span className="hint">Engine suggested: {cats.find(([k]) => k === r.category_auto)?.[1]}</span>}
      </div>
      <Text value={r.summary} onSave={(v) => set({ summary: v, confirmed: false })} multi rows={2} placeholder="Summary (A: … B: …)" testId={`lr-row-sum-${r.key}`} />
      <div className="inline hint">
        {["a", "b"].map((p) => <label key={p} className="ck" style={{ alignItems: "center" }}><input type="checkbox" checked={!!r.withheld?.[p]} onChange={(e) => send({ action: "withhold", key: r.key, parent: p, on: e.target.checked }, e.target.checked ? "Answer withheld (logged)." : "Answer restored.")} data-testid={`lr-row-withhold-${p}-${r.key}`} />Withhold {LABEL[p]}'s answer</label>)}
      </div>
    </div>
  );
}

const STATUSES = ["Open", "Not yet raised as an open issue", "Resolved"];

export function SummarySec({ view, send }) {
  const L = view.lists || {}, S = view.selections, c = view.counts, lim = view.limits;
  const save = (key, items) => send({ action: "set_lists", lists: { [key]: items } });
  const upd = (key, i, patch) => save(key, (L[key] || []).map((x, j) => (j === i ? { ...x, ...patch } : x)));
  const del = (key, i) => save(key, (L[key] || []).filter((_, j) => j !== i));
  return (
    <>
      <p className="hint">Exhibit A, page 1: the "Where the parents stand" box. Agree bullets (max {lim.agree}), conflict bullets (max {lim.conflicts}); whole box max {lim.box} words. Drafted from the confirmed comparison; write them in your own words.</p>
      <b>Where the parties agree <span className="hint">({c.agree} of {lim.agree} selected)</span></b>
      {(L.agree || []).map((a, i) => (
        <div key={i} className="row" data-testid={`lr-agree-${i}`}>
          <div className="inline"><label className="ck"><input type="checkbox" checked={!!a.on} onChange={(e) => upd("agree", i, { on: e.target.checked })} data-testid={`lr-agree-on-${i}`} /></label>
            <span style={{ flex: 1 }}><Text value={a.text} onSave={(v) => upd("agree", i, { text: v })} placeholder="Agreement" testId={`lr-agree-text-${i}`} /></span>
            <button type="button" className="btn ghost small" onClick={() => del("agree", i)} aria-label="Remove">×</button></div>
        </div>
      ))}
      <button type="button" className="btn ghost small" onClick={() => save("agree", [...(L.agree || []), { text: "", src: "coparenting", on: true }])} data-testid="lr-agree-add">+ Add agreement</button>
      <b>Where they ultimately conflict <span className="hint">({c.conflicts} of {lim.conflicts} selected)</span></b>
      {(L.conflicts || []).map((x, i) => (
        <div key={i} className="row" data-testid={`lr-conflict-${i}`}>
          <div className="inline"><label className="ck"><input type="checkbox" checked={!!x.on} onChange={(e) => upd("conflicts", i, { on: e.target.checked })} data-testid={`lr-conflict-on-${i}`} /></label>
            <span style={{ flex: 1 }}><Text value={x.issue} onSave={(v) => upd("conflicts", i, { issue: v })} placeholder="Issue (short, ends with a period)" testId={`lr-conflict-issue-${i}`} /></span>
            <select value={x.status} onChange={(e) => upd("conflicts", i, { status: e.target.value })} data-testid={`lr-conflict-status-${i}`}>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select>
            <button type="button" className="btn ghost small" onClick={() => del("conflicts", i)} aria-label="Remove">×</button></div>
          <Text value={x.text} onSave={(v) => upd("conflicts", i, { text: v })} placeholder="A vs B (first names, e.g. Robin wants …; Jamie wants …)" testId={`lr-conflict-text-${i}`} />
        </div>
      ))}
      <button type="button" className="btn ghost small" onClick={() => save("conflicts", [...(L.conflicts || []), { issue: "", text: "", status: "Open", src: "coparenting", on: true }])} data-testid="lr-conflict-add">+ Add conflict</button>
      <Text value={S.nature} onSave={(v) => send({ action: "set_selections", selections: { nature: v } })} placeholder="Nature of the conflicts (e.g. These conflicts are about method, not goals.)" testId="lr-nature" />
      <Text value={S.safetyStatement} onSave={(v) => send({ action: "set_selections", selections: { safetyStatement: v } })} placeholder="Required safety statement (e.g. No safety concern was raised.)" testId="lr-safety-statement" />
      <Counter n={c.box} max={lim.box} label="box" />
    </>
  );
}
