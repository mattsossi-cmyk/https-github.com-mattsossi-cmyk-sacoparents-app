// The paper pages exactly as the PDF prints them: server-generated HTML (already escaped) in fixed US-Letter boxes.
export function Preview({ pages, metas, fits, css }) {
  const all = [...(pages?.report || []), ...(pages?.exhibit || [])];
  return (
    <div className="preview" data-testid="lr-preview">
      <style>{css}</style>
      {all.map((html, i) => (
        <div className="paper" key={i} data-testid={`lr-page-${i + 1}`}>
          <div className="phead"><span>{metas?.[i]?.left}</span><b>{metas?.[i]?.title}</b><span>{metas?.[i]?.right}</span></div>
          <div className={`pagebox ${fits?.[i] > 100 ? "overflow" : ""}`}><div className="r" dangerouslySetInnerHTML={{ __html: html }} /></div>
          <div className="pfoot">{metas?.[i]?.foot}</div>
        </div>
      ))}
    </div>
  );
}

const NAMES = ["Report p.1", "Report p.2", "Report p.3", "Report p.4", "Exhibit A p.1", "Exhibit A p.2"];

export function FitBar({ fits }) {
  return <div className="fitbar" data-testid="lr-fitbar">{(fits || []).map((f, i) => <span key={i} className={`fit ${f > 100 ? "over" : ""}`} data-testid={`lr-fit-${i + 1}`}>{NAMES[i]}: {f}%</span>)}</div>;
}
