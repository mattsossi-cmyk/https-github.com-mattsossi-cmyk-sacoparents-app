// Mom & Dad Foundation Statements: prompts and the sentence builder (saving lives in useSavedCard.js).
const OTHER = { Mom: "their dad", Dad: "their mom" };

export const PARENTS = ["Mom", "Dad"];
export const TITLE = { Mom: "Mother’s Foundation Statement", Dad: "Father’s Foundation Statement" };

export const FIELDS = [
  { key: "child", label: "Child's initials", input: true, max: 80, hint: "Initials only, not full names.", ph: { Mom: "e.g., A. and L.", Dad: "e.g., A. and L." } },
  { key: "needs", label: "What my child needs most right now", ph: { Mom: "e.g., stability, a predictable schedule, and to know both parents love them", Dad: "e.g., stability, a predictable schedule, and to know both parents love them" } },
  { key: "values", label: "The values I want to pass on", ph: { Mom: "e.g., kindness, honesty, curiosity, faith", Dad: "e.g., hard work, respect, humor, responsibility" } },
  { key: "commit", label: "My commitment as a parent", ph: { Mom: "e.g., to be on time, keep my word, and stay calm in front of the kids", Dad: "e.g., to be present at school events and keep home a safe, calm place" } },
  { key: "wellness", label: "How I will support my child's emotional wellness, including therapy or the school counselor", ph: { Mom: "e.g., keep the school counselor in the loop and start therapy if their doctor recommends it", Dad: "e.g., share counselor updates with their mom and never ask what was said in a session" } },
  { key: "classes", label: "Classes, support groups and events I will go to", ph: { Mom: "e.g., a co-parenting class, a parent support group, and their games and recitals", Dad: "e.g., a parenting program for fathers, and their school events and games" } },
  { key: "support", label: { Mom: "How I will support my child's relationship with their dad", Dad: "How I will support my child's relationship with their mom" }, ph: { Mom: "e.g., speak respectfully about him and encourage calls and visits", Dad: "e.g., speak respectfully about her and encourage calls and visits" } },
  { key: "communicate", label: "How I will communicate when we disagree", ph: { Mom: "e.g., brief, informative, friendly, and firm; never through the kids", Dad: "e.g., brief, informative, friendly, and firm; never through the kids" } },
];

export const EMPTY = Object.fromEntries(FIELDS.map((f) => [f.key, ""]));

const clean = (s = "") => s.trim().replace(/[.\s]+$/, "");

export const hasInput = (values) => Object.values(values).some((v) => v.trim() !== "");

export function buildStatement(parent, values) {
  const v = Object.fromEntries(Object.entries(values).map(([k, x]) => [k, clean(x)]));
  const child = values.child.trim() || "my child";
  const parts = [`As ${child}'s ${parent.toLowerCase()}, my first priority is ${child}'s well-being.`];
  if (v.needs) parts.push(`Right now, ${child} needs ${v.needs}.`);
  if (v.values) parts.push(`The values I want to pass on are ${v.values}.`);
  if (v.commit) parts.push(`I commit ${v.commit.replace(/^to\s+/i, "to ")}.`);
  if (v.wellness) parts.push(`To support ${child}'s emotional wellness, I will ${v.wellness.replace(/^(i will|to)\s+/i, "")}.`);
  if (v.classes) parts.push(`I will take part in ${v.classes.replace(/^(i will\s+)?(take part in|go to|attend)\s+/i, "")}.`);
  if (v.support) parts.push(`I will support ${child}'s relationship with ${OTHER[parent]} by ${v.support.replace(/^by\s+/i, "")}.`);
  if (v.communicate) parts.push(`When we disagree, I will communicate in a way that is ${v.communicate}.`);
  parts.push(`I will keep ${child} out of adult conflict and keep their needs at the center of every decision.`);
  return parts.join(" ");
}

const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// Opens a print-ready page; the parent can print it or save it as a PDF.
export function printStatement(parent, text) {
  const w = window.open("", "_blank");
  if (!w) return false;
  const date = new Date().toLocaleDateString();
  w.document.write(
    `<!doctype html><html><head><meta charset="utf-8"><title>${TITLE[parent]}</title>` +
      "<style>body{font-family:Georgia,serif;max-width:680px;margin:48px auto;padding:0 24px;color:#1E1A2B;line-height:1.7}" +
      "h1{color:#3D1A78;font-size:26px;margin-bottom:4px}.meta{color:#5F5A6E;font-size:14px;margin-bottom:28px}" +
      "blockquote{margin:0;padding:18px 22px;border-left:5px solid #3D1A78;background:#F1ECFA;font-size:18px}" +
      ".sig{margin-top:56px;display:flex;gap:40px}.sig div{flex:1;border-top:1px solid #999;padding-top:6px;font-size:13px;color:#5F5A6E}" +
      "footer{margin-top:40px;font-size:12px;color:#888}</style></head><body>" +
      `<h1>${TITLE[parent]}</h1>` +
      `<p class="meta">SA CoParents · sacoparentsapp.online · ${date}</p>` +
      `<blockquote>${escapeHtml(text)}</blockquote>` +
      '<div class="sig"><div>Signature</div><div>Date</div></div>' +
      "<footer>SA CoParents provides general information, not legal, medical or mental-health advice.</footer>" +
      "</body></html>"
  );
  w.document.close();
  w.focus();
  setTimeout(() => w.print(), 250);
  return true;
}
