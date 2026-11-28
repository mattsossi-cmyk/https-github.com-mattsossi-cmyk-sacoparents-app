// Builds the readable "Your SA CoParents information" page from GET /api/me/information.
const LABELS = {
  agreements: "Agreements",
  foundation_builder: "Foundation Statement",
  foundation_statements: "Your Foundation Statement (Mother's or Father's version)",
  foundation_cards: "Foundation Statement card",
  my_foundation: "Your Foundation Statement and your Co-Parenting Agreement",
  foundation_shares: "Proposals you shared for your Co-Parenting Agreement",
  notifications: "In-app updates",
  preview_submissions: "Preview test sends (no content)",
  foundation_card_guide_chats: "Foundation Statement wording helper chats",
  foundation_align_shares: "Foundation Statement sharing with SA CoParents Align",
  journal_entries: "Journal",
  child_goals: "Goals for your child",
  portal_state: "Dashboard saved work (including saved Communication Builder messages)",
  privacy_consents: "Privacy consent records",
  legal_acknowledgments: "Legal acknowledgements",
  phi_access_log: "Record of who opened or exported your information",
  self_journey_guide_chats: "Journey Guide chats",
  safety_assessments: "Safety assessments",
  align_links: "SA CoParents Align link",
};

const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const title = (k) => LABELS[k] || k.replace(/[_.]/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const label = (k) => k.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());

function value(v) {
  if (v === null || v === undefined || v === "") return '<span class="muted">—</span>';
  if (Array.isArray(v)) return v.length ? `<ol>${v.map((x) => `<li>${value(x)}</li>`).join("")}</ol>` : '<span class="muted">none</span>';
  if (typeof v === "object") return table(v);
  return esc(v).replace(/\n/g, "<br>");
}

const table = (o) => `<table>${Object.entries(o).map(([k, v]) => `<tr><th>${esc(label(k))}</th><td>${value(v)}</td></tr>`).join("")}</table>`;

export function myInfoHtml(data) {
  const when = new Date(data.exported_at).toLocaleString();
  const parts = Object.entries(data.sections).map(
    ([k, rows]) => `<section><h2>${esc(title(k))} <small>(${rows.length})</small></h2>${rows.map((r) => `<div class="rec">${table(r)}</div>`).join("")}</section>`
  );
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Your SA CoParents information</title><style>
body{font:15px/1.5 Georgia,serif;color:#1A1330;max-width:860px;margin:0 auto;padding:24px}h1{font-size:28px;margin:0 0 4px}
h2{font-size:19px;border-bottom:2px solid #E5E0EE;padding-bottom:4px;margin-top:32px}small,.muted{color:#6E6787;font-weight:normal}
.note{background:#F1ECFA;border-radius:10px;padding:12px 14px;font-size:14px}.rec{border:1px solid #E5E0EE;border-radius:10px;padding:8px;margin:10px 0;break-inside:avoid}
table{border-collapse:collapse;width:100%}th{text-align:left;vertical-align:top;width:32%;padding:4px 8px;color:#4B4567;font-weight:600;font-size:13px}
td{padding:4px 8px;word-break:break-word}td table th{width:40%}ol{margin:0;padding-left:20px}@media print{body{padding:0}}
</style></head><body>
<h1>Your SA CoParents information</h1><p class="muted">Downloaded ${esc(when)}</p>
<p class="note">This is a copy of what your SA CoParents account holds. Sign-in details, codes and anything stored encrypted are left out, and so are shared records that also hold your co-parent&#39;s information (you can see those in the app), except your Co-Parenting Agreement, which you both can see. Assessment answers that were never saved aren&#39;t here because we never had them. To keep it, print it or choose &ldquo;Save as PDF&rdquo;. On a shared device, delete this file from Downloads when you&#39;re done.</p>
<section><h2>Your account</h2><div class="rec">${table(data.account)}</div></section>
${parts.join("\n")}
</body></html>`;
}
