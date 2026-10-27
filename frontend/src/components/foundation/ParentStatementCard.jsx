import React, { useEffect, useState } from "react";

import { EMPTY, FIELDS, buildStatement, hasInput, printStatement } from "../../lib/parentStatement";
import { addReady } from "../../lib/parentStatementReady";
import { useSavedCard } from "../../lib/useSavedCard";
import { CardSaveShare } from "./CardSaveShare";
import ListenButton from "../../pages/selfJourneyGuide/ListenButton";
import { CardChat } from "./CardChat";
import { ReadyAnswers } from "./ReadyAnswers";

const label = (f, parent) => (typeof f.label === "string" ? f.label : f.label[parent]);

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    Object.assign(ta.style, { position: "fixed", opacity: "0" });
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  }
}

function useFlash() {
  const [flash, setFlash] = useState({});
  const show = (action, text) => {
    setFlash((f) => ({ ...f, [action]: text }));
    setTimeout(() => setFlash((f) => ({ ...f, [action]: null })), 1800);
  };
  return [flash, show];
}

// One parent's private statement card. Answers are saved to their own account only when they tap Save.
export function ParentStatementCard({ parent }) {
  const [values, setValues] = useState(EMPTY);
  const card = useSavedCard(setValues);
  const [flash, show] = useFlash();
  const id = parent.toLowerCase();
  const filled = hasInput(values);
  const text = buildStatement(parent, values);

  useEffect(() => {
    const wipe = () => setValues(EMPTY);
    window.addEventListener("pagehide", wipe);
    return () => window.removeEventListener("pagehide", wipe);
  }, []);

  const act = async (action) => {
    if (!filled) return show(action, "Add answers first");
    if (action === "copy") return show(action, (await copyText(text)) ? "Copied" : "Copy failed");
    if (!printStatement(parent, text)) show(action, "Allow pop-ups to print");
  };
  const clear = async () => {
    const msg = card.hasSaved ? "Clear this statement? Your saved copy will be deleted too. This cannot be undone." : "Clear this statement? This cannot be undone.";
    if ((filled || card.hasSaved) && !window.confirm(msg)) return;
    setValues(EMPTY);
    if (!card.hasSaved) return;
    try {
      await card.remove();
    } catch {
      show("clear", "Couldn't delete the saved copy");
    }
  };

  return (
    <article className="fs-card" data-parent={parent} data-testid={`fs-card-${id}`} aria-labelledby={`fs-${id}-title`}>
      <div className="fs-card-head">
        <span className={`fs-badge fs-badge-${id}`} aria-hidden="true">{parent[0]}</span>
        <h3 id={`fs-${id}-title`}>{parent}&rsquo;s Foundation Statement</h3>
      </div>
      <form className="fs-form" autoComplete="off" onSubmit={(e) => e.preventDefault()}>
        {FIELDS.map((f) => {
          const props = {
            value: values[f.key],
            onChange: (e) => setValues((v) => ({ ...v, [f.key]: e.target.value })),
            placeholder: f.ph[parent],
            maxLength: f.max || 400,
            "data-testid": `fs-field-${id}-${f.key}`,
          };
          return (
            <div key={f.key} className="fs-field">
              <label>
                {label(f, parent)}
                {f.input ? <input type="text" {...props} /> : <textarea rows={2} {...props} />}
                {f.hint && <span className="fs-hint">{f.hint}</span>}
              </label>
              <ReadyAnswers field={f.key} parent={parent} onAdd={(t) => setValues((v) => ({ ...v, [f.key]: addReady(v[f.key], t, f.max || 400) }))} />
            </div>
          );
        })}
      </form>
      <div className="fs-preview" aria-live="polite">
        <p className="fs-preview-label">Preview</p>
        <blockquote className={`fs-output ${filled ? "" : "fs-empty"}`} data-testid={`fs-preview-${id}`}>
          {filled ? text : "Start answering the prompts above and your statement will appear here."}
        </blockquote>
        {filled && <ListenButton text={text} testid={`fs-listen-${id}`} label="Listen to my statement" ariaLabel="Listen to your statement" className="fs-btn fs-listen" />}
      </div>
      <div className="fs-actions">
        <button type="button" className="fs-btn fs-btn-primary" onClick={() => act("copy")} data-testid={`fs-copy-${id}`}>
          {flash.copy || "Copy statement"}
        </button>
        <button type="button" className="fs-btn" onClick={() => act("print")} data-testid={`fs-print-${id}`}>
          {flash.print || "Print / Save PDF"}
        </button>
        <button type="button" className="fs-btn fs-btn-ghost" onClick={clear} data-testid={`fs-clear-${id}`}>
          {flash.clear || "Clear"}
        </button>
      </div>
      <CardSaveShare parent={parent} values={values} filled={filled} card={card} />
      <CardChat parent={parent} values={values} />
    </article>
  );
}
