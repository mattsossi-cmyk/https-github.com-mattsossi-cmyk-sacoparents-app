import { Text } from "./BuilderA";
import { Counter } from "./useLegalReport";

export function FindingsSec({ view, send }) {
  const f = view.selections.findings || {}, c = view.counts, lim = view.limits;
  const set = (k) => (v) => send({ action: "set_selections", selections: { findings: { [k]: v } } });
  return (
    <>
      <p className="hint">Report page 2. Written only by you, within the scope of the appointment; {lim.findings} words in total. Name the Foundation Statement and the Co-Parenting Agreement when they were selected. Observations and options — never custody recommendations.</p>
      <Text value={f.obs} onSave={set("obs")} multi rows={3} placeholder="Observations" testId="lr-f-obs" />
      <Text value={f.con} onSave={set("con")} multi rows={3} placeholder="Conclusions" testId="lr-f-con" />
      <Text value={f.safety} onSave={set("safety")} multi rows={2} placeholder="Safety and protective concerns" testId="lr-f-safety" />
      <Text value={f.limits} onSave={set("limits")} multi rows={2} placeholder="Limits" testId="lr-f-limits" />
      <Counter n={c.findings} max={lim.findings} label="findings" />
    </>
  );
}

export function OptionsSec({ view, send }) {
  const S = view.selections, M = view.menus, lim = view.limits;
  const setOpt = (k, patch) => send({ action: "set_selections", selections: { options: { [k]: { ...(S.options[k] || {}), ...patch } } } });
  const set = (patch) => send({ action: "set_selections", selections: patch });
  return (
    <>
      <p className="hint">Options, not directions. Set a view for each option and a "Why" of {lim.note} words at most. "Not proposed" options fold into one row; "Leave out of report" removes the option entirely.</p>
      {M.options.map((o) => {
        const v = S.options[o.key] || { view: "not_proposed", note: "" };
        return (
          <div key={o.key} className="optrow" data-testid={`lr-opt-${o.key}`}>
            <div className="top"><b>{o.name}</b>
              <select value={v.view} onChange={(e) => setOpt(o.key, { view: e.target.value })} data-testid={`lr-opt-view-${o.key}`}>{M.views.map(([k, t]) => <option key={k} value={k}>{t}</option>)}</select></div>
            <span className="hint">{o.what}{o.fvLine ? " Safety line added automatically in a safety case." : ""}</span>
            {v.view !== "omit" && <Text value={v.note} onSave={(t) => setOpt(o.key, { note: t })} placeholder="Why (25 words max)" max={lim.note} testId={`lr-opt-note-${o.key}`} />}
          </div>
        );
      })}
      <div className="row">
        <b>Communication methods</b>
        <label className="ck"><input type="checkbox" checked={!!S.biff} onChange={(e) => set({ biff: e.target.checked })} data-testid="lr-biff" /><span><b>BIFF Response®</b> for relaying information (schedules, updates, logistics): Brief, Informative, Friendly, Firm. Prints the trademark line.</span></label>
        <label className="ck"><input type="checkbox" checked={!!S.clear} onChange={(e) => set({ clear: e.target.checked })} data-testid="lr-clear" /><span><b>CLEAR</b> (SA CoParents) for back-and-forth: Concise · Listener-adapted · Essential · Appropriate · Relevant.</span></label>
        {(S.biff || S.clear) && <Text value={S.methodsNote} onSave={(v) => set({ methodsNote: v })} multi rows={2} placeholder="Why these methods (the parents' main friction)" testId="lr-methods-note" />}
        <label className="ck"><input type="checkbox" checked={!!S.builder} onChange={(e) => set({ builder: e.target.checked })} data-testid="lr-builder" /><span><b>SA Communication Builder</b> — optional, off by default; always printed as "Optional". What a parent writes in it is never reviewed or reported.</span></label>
      </div>
    </>
  );
}

export function ResourcesSec({ view, send }) {
  const S = view.selections, M = view.menus;
  const set = (patch) => send({ action: "set_selections", selections: patch });
  return (
    <>
      <p className="hint">Report page 3, up to 5 rows. Listings are not endorsements. The safety resources line always prints. County court services the Court already knows are never listed.</p>
      {M.resources.map((r) => <label key={r.key} className="ck"><input type="checkbox" checked={!!S.resources?.[r.key]} onChange={(e) => set({ resources: { [r.key]: e.target.checked } })} data-testid={`lr-res-${r.key}`} /><span><b>{r.name}</b>{r.roster ? " (roster)" : ""}{r.forText ? ` — ${r.forText}` : ""}{r.contact ? ` · ${r.contact}` : ""}{r.verified_on ? <span className="hint"> · verified {r.verified_on}</span> : null}</span></label>)}
      <div className="row">
        <b>SA CoParents resources <span className="hint">(free only; off by default; printed as one row "offered free by the company that operates this platform; optional, never required")</span></b>
        {M.platform.map((p) => <label key={p.key} className="ck"><input type="checkbox" checked={!!S.platform?.[p.key]} onChange={(e) => set({ platform: { [p.key]: e.target.checked } })} data-testid={`lr-plat-${p.key}`} />{p.name} (free)</label>)}
      </div>
    </>
  );
}

export function ChildSec({ view, send }) {
  const S = view.selections, lim = view.limits, b = S.briefs || {};
  const set = (patch) => send({ action: "set_selections", selections: patch });
  return (
    <>
      <p className="hint">Report page 3: a {lim.child}-word paragraph about the child. Exhibit A: {lim.brief} words per parent and for the child. A parent's entry may include one quote from that parent's approved Foundation Statement. Initials only, including inside quotes.</p>
      <Text value={S.child} onSave={(v) => set({ child: v })} multi rows={3} placeholder="The child (60 words)" max={lim.child} testId="lr-child" />
      <Text value={b.A} onSave={(v) => set({ briefs: { A: v } })} multi rows={3} placeholder="Parent A, in brief (70 words)" max={lim.brief} testId="lr-brief-a" />
      <Text value={b.B} onSave={(v) => set({ briefs: { B: v } })} multi rows={3} placeholder="Parent B, in brief (70 words)" max={lim.brief} testId="lr-brief-b" />
      <Text value={b.child} onSave={(v) => set({ briefs: { child: v } })} multi rows={3} placeholder="The child, in brief (70 words)" max={lim.brief} testId="lr-brief-child" />
    </>
  );
}

const STEPS = ["1 · Written proposal", "2 · Structured exchange", "3 · Facilitator or professional session", "4 · Mediation", "5 · The Court"];

export function IssuesSec({ view, send }) {
  const L = view.lists || {}, c = view.counts, lim = view.limits, recs = view.records || [];
  const saveIssues = (items) => send({ action: "set_lists", lists: { issues: items } });
  const upd = (i, patch) => saveIssues((L.issues || []).map((x, j) => (j === i ? { ...x, ...patch } : x)));
  const saveRecs = (items) => send({ action: "set_records", records: items });
  const updRec = (i, patch) => saveRecs(recs.map((x, j) => (j === i ? { ...x, ...patch } : x)));
  return (
    <>
      <b>Open issues <span className="hint">({c.issues} of {lim.issues} selected) — report page 4; Co-Parenting Agreement items are tagged "(Co-Parenting Agreement provision)"</span></b>
      {(L.issues || []).map((x, i) => (
        <div key={i} className="row" data-testid={`lr-issue-${i}`}>
          <div className="inline"><label className="ck"><input type="checkbox" checked={!!x.on} onChange={(e) => upd(i, { on: e.target.checked })} data-testid={`lr-issue-on-${i}`} /></label>
            <span style={{ flex: 1 }}><Text value={x.issue} onSave={(v) => upd(i, { issue: v })} placeholder="Open issue" testId={`lr-issue-text-${i}`} /></span>
            <select value={x.step} onChange={(e) => upd(i, { step: e.target.value })} data-testid={`lr-issue-step-${i}`}>{STEPS.map((s) => <option key={s}>{s}</option>)}</select>
            <button type="button" className="btn ghost small" onClick={() => saveIssues((L.issues || []).filter((_, j) => j !== i))} aria-label="Remove">×</button></div>
          <Text value={x.next} onSave={(v) => upd(i, { next: v })} placeholder="Next action and date" testId={`lr-issue-next-${i}`} />
        </div>
      ))}
      <button type="button" className="btn ghost small" onClick={() => saveIssues([...(L.issues || []), { issue: "", step: STEPS[0], next: "", on: true }])} data-testid="lr-issue-add">+ Add open issue</button>
      <b>Interviews and records <span className="hint">(report page 1)</span></b>
      {recs.map((r, i) => (
        <div key={i} className="row" data-testid={`lr-rec-${i}`}>
          <div className="inline"><span style={{ flex: 1 }}><Text value={r.item} onSave={(v) => updRec(i, { item: v })} placeholder="Item (e.g. Interview: Parent A)" testId={`lr-rec-item-${i}`} /></span>
            <button type="button" className="btn ghost small" onClick={() => saveRecs(recs.filter((_, j) => j !== i))} aria-label="Remove">×</button></div>
          <div className="two"><Text value={r.detail} onSave={(v) => updRec(i, { detail: v })} placeholder="Detail" testId={`lr-rec-detail-${i}`} /><Text value={r.reviewed} onSave={(v) => updRec(i, { reviewed: v })} placeholder="Reviewed (date)" testId={`lr-rec-reviewed-${i}`} /></div>
        </div>
      ))}
      <button type="button" className="btn ghost small" onClick={() => saveRecs([...recs, { item: "", detail: "", reviewed: "" }])} data-testid="lr-rec-add">+ Add interview or record</button>
      <Text value={view.not_available_extra} onSave={(v) => send({ action: "set_records", not_available_extra: v })} placeholder="Also not available (sources not completed are listed automatically)" testId="lr-not-available" />
    </>
  );
}
