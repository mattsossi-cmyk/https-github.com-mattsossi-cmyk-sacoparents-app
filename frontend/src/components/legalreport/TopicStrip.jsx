// Small colour strip: one segment per compared topic, coloured by the confirmed category (same palette as Exhibit A).
export const CAT = {
  aligned: { label: "Aligned", bg: "#e3f1e8", fg: "#1f6b3a", bar: "#4f9d6b" },
  partly_aligned: { label: "Partly aligned", bg: "#fff3dc", fg: "#8a5a00", bar: "#e0b04a" },
  different: { label: "Different", bg: "#fde8e6", fg: "#8a1c12", bar: "#d9695e" },
  one_parent: { label: "One parent answered", bg: "#eef0f5", fg: "#4a5060", bar: "#aab0c0" },
  neither: { label: "Neither answered", bg: "#eef0f5", fg: "#4a5060", bar: "#aab0c0" },
};
const BY_LABEL = Object.fromEntries(Object.entries(CAT).map(([k, v]) => [v.label, k]));
export const catKey = (t) => (t?.cat && CAT[t.cat] ? t.cat : BY_LABEL[t?.category] || "neither");

export function CatPill({ cat, label, testId }) {
  const c = CAT[cat] || CAT.neither;
  return <span className="pillrow" style={{ background: c.bg, color: c.fg, borderColor: c.bar }} data-testid={testId}>{label || c.label}</span>;
}

export function TopicStrip({ topics = [], onPick, testId = "topic-strip" }) {
  if (!topics.length) return null;
  const counts = {};
  topics.forEach((t) => { const k = catKey(t); counts[k] = (counts[k] || 0) + 1; });
  const order = ["aligned", "partly_aligned", "different", "one_parent", "neither"];
  return (
    <div className="tstrip" data-testid={testId} role="img" aria-label={`Topic comparison: ${order.filter((k) => counts[k]).map((k) => `${counts[k]} ${CAT[k].label.toLowerCase()}`).join(", ")}`}>
      <div className="tstrip-bar">
        {topics.map((t, i) => { const k = catKey(t); const label = t.label || t.topic; return (
          <button type="button" key={t.key || i} className="tstrip-seg" style={{ background: CAT[k].bar }} title={`${label} — ${CAT[k].label}`} aria-label={`${label}: ${CAT[k].label}`} onClick={onPick ? () => onPick(t) : undefined} data-testid={`${testId}-seg-${t.key || i}`} />
        ); })}
      </div>
      <div className="tstrip-legend">
        {order.filter((k) => k !== "neither" || counts[k]).map((k) => <span key={k} data-testid={`${testId}-count-${k}`}><i style={{ background: CAT[k].bar }} />{counts[k] || 0} {CAT[k].label.toLowerCase()}</span>)}
      </div>
    </div>
  );
}
