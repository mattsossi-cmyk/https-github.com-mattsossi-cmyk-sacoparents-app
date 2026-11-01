// Which branching safety-check questions a parent sees, from the rules the server sends
// (GET /api/self-journey/safety-check/questions). The server works out the tier; this only picks the next screen.

export const flagOf = (q, v) => {
  if ((q.red_on || []).includes(v)) return "red";
  if ((q.amber_on || []).includes(v)) return "amber";
  if ((q.history_on || []).includes(v)) return "history";
  if (v === "skip" && q.red_weighted) return "skipped_red";
  return "";
};

const raises = (q, v) => ["red", "amber", "skipped_red"].includes(flagOf(q, v));

// Core for everyone; a follow-up section once its core question gets anything but "No";
// Context once any answer so far is Amber or Red, or a Red-weighted question was skipped.
export function visibleIds(set, answers) {
  const byId = Object.fromEntries(set.questions.map((q) => [q.id, q]));
  const out = [];
  set.questions.forEach((q) => {
    let shown = true;
    if (q.section === "context") shown = out.some((id) => raises(byId[id], answers[id]));
    else if (q.section !== "core") {
      const opener = answers[set.openers[q.section]];
      shown = opener !== undefined && opener !== "no";
    }
    if (shown) out.push(q.id);
  });
  return out;
}

// E2 (safe contact) is asked of anyone with an Amber or Red answer.
export const needsContact = (set, answers) => {
  const byId = Object.fromEntries(set.questions.map((q) => [q.id, q]));
  return visibleIds(set, answers).some((id) => raises(byId[id], answers[id]));
};

export const onlyVisible = (set, answers) =>
  Object.fromEntries(visibleIds(set, answers).filter((id) => answers[id] !== undefined).map((id) => [id, answers[id]]));
