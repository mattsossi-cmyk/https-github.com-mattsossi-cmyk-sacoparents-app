import { SHORT_NEEDS } from "./childNeedsShort";

const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");

function Pick({ q, value, onPick }) {
  const sel = q.multi ? value || [] : value;
  const toggle = (o) => onPick(q.multi ? (sel.includes(o) ? sel.filter((x) => x !== o) : [...sel, o]) : sel === o ? "" : o);
  return (
    <div className="flex flex-wrap gap-2">
      {q.options.map((o) => {
        const on = q.multi ? sel.includes(o) : sel === o;
        return (
          <button key={o} type="button" aria-pressed={on} onClick={() => toggle(o)} data-testid={`sj30-need-${q.id}-${slug(o)}`}
            className={`min-h-[44px] rounded-full border-[1.5px] px-3.5 text-left text-sm font-bold ${on ? "border-[#5B3FA0] bg-[#5B3FA0] text-white" : "border-[#D8D0EA] bg-white text-[#3E2A78]"}`}>
            {o}
          </button>
        );
      })}
    </div>
  );
}

// Short child-needs check for one area; every change goes back to the journey (saved with it).
export function JourneyChildNeeds({ area, value, onComplete }) {
  const v = value || {};
  const set = (id) => (x) => onComplete({ ...v, [id]: x });
  return (
    <div className="flex flex-col gap-3.5" data-testid={`sj30-need-form-${slug(area)}`}>
      {(SHORT_NEEDS[area] || []).map((q) => (
        <div key={q.id} className="flex flex-col gap-1.5">
          <label htmlFor={`sj30-${q.id}`} className="text-sm font-bold">
            {q.label} {q.text && <span className="font-normal text-[#5E5672]">(optional)</span>}
          </label>
          {q.text ? (
            <textarea id={`sj30-${q.id}`} rows={2} value={v[q.id] || ""} onChange={(e) => set(q.id)(e.target.value)} maxLength={500}
              data-testid={`sj30-need-${q.id}`} className="resize-y rounded-[10px] border border-[#D8D0EA] p-2.5 text-[15px]" />
          ) : (
            <Pick q={q} value={v[q.id]} onPick={set(q.id)} />
          )}
        </div>
      ))}
    </div>
  );
}
