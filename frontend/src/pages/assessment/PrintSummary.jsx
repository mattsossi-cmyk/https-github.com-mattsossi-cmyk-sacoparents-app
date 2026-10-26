import { createPortal } from 'react-dom';
import { SCALES } from '../../data/assessmentData';

const CSS = `
#amt-print-sheet { display: none; }
@media print {
  @page { margin: 16mm 14mm; }
  body > *:not(#amt-print-sheet) { display: none !important; }
  #amt-print-sheet { display: block; color: #111; font-family: Georgia, 'Times New Roman', serif; font-size: 11.5pt; line-height: 1.45; }
  #amt-print-sheet h1 { font-family: Georgia, 'Times New Roman', serif !important; font-size: 20pt; margin: 0 0 4pt; color: #3D1A78; }
  #amt-print-sheet h2 { font-family: Georgia, 'Times New Roman', serif !important; font-size: 13pt; margin: 14pt 0 4pt; color: #3D1A78; border-bottom: 1px solid #C9BEDF; padding-bottom: 2pt; }
  #amt-print-sheet .eyebrow { font-family: Arial, sans-serif; font-size: 9pt; letter-spacing: .08em; text-transform: uppercase; color: #555; margin: 0 0 6pt; }
  #amt-print-sheet .meta { display: flex; gap: 24pt; margin: 8pt 0 10pt; font-family: Arial, sans-serif; font-size: 10.5pt; }
  #amt-print-sheet .meta span { flex: 1; border-bottom: 1px solid #888; padding-bottom: 2pt; }
  #amt-print-sheet .row { margin: 0 0 6pt; break-inside: avoid; }
  #amt-print-sheet .row strong { display: block; }
  #amt-print-sheet .empty { color: #666; font-style: italic; margin: 0; }
  #amt-print-sheet .notice { border: 1px solid #C9BEDF; padding: 6pt 8pt; margin: 8pt 0; }
  #amt-print-sheet ol { margin: 0; padding-left: 18pt; }
  #amt-print-sheet li { margin: 0 0 4pt; break-inside: avoid; }
  #amt-print-sheet .answer { font-family: Arial, sans-serif; font-weight: bold; }
  #amt-print-sheet .lines div { border-bottom: 1px solid #999; height: 20pt; }
  #amt-print-sheet footer { margin-top: 14pt; font-family: Arial, sans-serif; font-size: 8.5pt; color: #555; border-top: 1px solid #C9BEDF; padding-top: 6pt; }
}
`;

// Names the "Save as PDF" file, then opens the print dialog. Nothing leaves the phone.
export function printSummary(title) {
  const old = document.title;
  document.title = `SA CoParents - ${title} summary`;
  const restore = () => {
    document.title = old;
    window.removeEventListener('afterprint', restore);
  };
  window.addEventListener('afterprint', restore);
  window.print();
}

function Group({ title, rows, field }) {
  return (
    <section>
      <h2>{title}</h2>
      {rows.length ? (
        rows.map((r) => (
          <div className="row" key={r.id}>
            <strong>{r.name}</strong>
            {r[field]}
          </div>
        ))
      ) : (
        <p className="empty">Nothing in this group.</p>
      )}
    </section>
  );
}

function answerText(q, a) {
  if (typeof a === 'number') return SCALES[q.scale || 'freq'][a];
  return a || 'Skipped';
}

// Print-only page for mediation; hidden on screen. Answers print only when the parent ticks the box.
export function PrintSummary({ assessment, answers, results, withAnswers }) {
  const date = new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' });
  return createPortal(
    <div id="amt-print-sheet" data-testid="assessment-print-sheet" data-with-answers={withAnswers ? 'true' : 'false'}>
      <style>{CSS}</style>
      <p className="eyebrow">SA CoParents · Self Journey · Summary for mediation</p>
      <h1>{assessment.title}</h1>
      <div className="meta">
        <span>Parent name:</span>
        <span>Date: {date}</span>
      </div>
      <p>This shows where things are going well and where small steps could help. It is not a grade, a score or a diagnosis.</p>
      {assessment.notice && <p className="notice">{assessment.notice}</p>}
      <Group title="What’s going well" rows={results.strengths} field="strong" />
      <Group title="On your way" rows={results.middle} field="grow" />
      <Group title="Areas to work on" rows={results.grow} field="grow" />
      {withAnswers && (
        <section data-testid="assessment-print-answers">
          <h2>Every question and my answer</h2>
          <ol>
            {assessment.questions.map((q, i) => (
              <li key={q.text}>
                {q.text} <span className="answer">{answerText(q, answers[i])}</span>
              </li>
            ))}
          </ol>
        </section>
      )}
      <section className="lines">
        <h2>Notes</h2>
        <div />
        <div />
        <div />
      </section>
      <footer>
        Printed by the parent from their own screen. SA CoParents did not save these answers and did not send them to the
        other parent. For education and planning only; not legal, medical or mental health advice.
      </footer>
    </div>,
    document.body
  );
}
