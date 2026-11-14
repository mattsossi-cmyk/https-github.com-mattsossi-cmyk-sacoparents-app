import { Link } from "react-router-dom";
import { Mail, Plus, X } from "lucide-react";
import { Button } from "@/components/ui/button";

const STATE = { DRAFT: "Links not sent yet", INVITED: "Waiting for both parents", ONE_COMPLETE: "One parent complete — waiting for the other" };
const who = (p) => (p.completed ? "completed" : p.accepted ? "joined, not finished" : "not joined yet");

// The "box" behind the Invite Parents tile: every open case still waiting on a parent, with one-click access to each.
export function AwaitingParentsPanel({ cases, onClose }) {
  return (
    <section id="awaiting-parents" className="rounded-2xl border-2 border-brand-teal/50 bg-white p-5 sm:p-6" data-testid="awaiting-parents-panel" aria-label="Cases awaiting parents">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-2 text-xs font-bold uppercase tracking-widest text-teal-700"><Mail className="h-4 w-4" /> Invite Parents · {cases.length} awaiting</p>
          <p className="mt-1 text-sm text-muted-foreground">These cases are waiting on at least one parent. Open a case to resend a private link or message that parent — or open a new case.</p>
        </div>
        <div className="flex items-center gap-2">
          <Button size="sm" asChild className="bg-brand-teal text-white hover:bg-brand-teal/90" data-testid="awaiting-parents-new-case"><Link to="/joint/new"><Plus className="mr-1 h-4 w-4" /> Open a new case</Link></Button>
          <button type="button" onClick={onClose} className="rounded-md p-1.5 text-muted-foreground hover:bg-secondary" aria-label="Close" data-testid="awaiting-parents-close"><X className="h-4 w-4" /></button>
        </div>
      </div>
      {cases.length === 0 ? <p className="mt-4 text-sm text-muted-foreground" data-testid="awaiting-parents-empty">No case is waiting on a parent right now.</p> : (
        <ul className="mt-4 divide-y divide-border" data-testid="awaiting-parents-list">
          {cases.map((j) => (
            <li key={j.id} className="flex flex-wrap items-center justify-between gap-3 py-3" data-testid={`awaiting-parents-row-${j.id}`}>
              <div className="min-w-0">
                <p className="text-sm font-semibold">{j.case_code && <span className="mr-2 font-mono text-xs font-normal text-muted-foreground">{j.case_code}</span>}{j.child_name || "Case"} · {j.subject_label}{j.court && <span className="ml-2 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold uppercase text-amber-800">court-ordered</span>}</p>
                <p className="mt-0.5 text-xs text-muted-foreground" data-testid={`awaiting-parents-state-${j.id}`}>{STATE[j.case_status] || j.case_status} · {j.participants?.a?.name || "Parent A"}: {who(j.participants?.a || {})} · {j.participants?.b?.name || "Parent B"}: {who(j.participants?.b || {})}</p>
              </div>
              <div className="flex items-center gap-2">
                {j.court && <Button size="sm" variant="outline" asChild data-testid={`awaiting-parents-orders-${j.id}`}><Link to="/orders">Order & links</Link></Button>}
                <Button size="sm" asChild data-testid={`awaiting-parents-open-${j.id}`}><Link to={`/joint/${j.id}`}>Open case</Link></Button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
