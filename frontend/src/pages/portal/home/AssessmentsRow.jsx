import { Link } from "react-router-dom";
import { ClipboardList, HeartPulse, School, Shield, Smile, Split, Users } from "lucide-react";

import { ASSESSMENTS } from "../../../data/assessmentData";

const ROW = [
  { id: "self-assessment", Icon: ClipboardList },
  { id: "safety-first", Icon: Shield, name: "Safety First check-in", href: "/safety-first", alert: true },
  { id: "parallel-parenting", Icon: Split },
  { id: "coparenting", Icon: Users },
  { id: "medical", Icon: HeartPulse },
  { id: "educational", Icon: School },
  { id: "psychological", Icon: Smile },
];

// Every assessment, right after the dashboard's intro boxes. All of them work only on the parent's screen.
export function AssessmentsRow() {
  return (
    <section className="pd-section" aria-labelledby="pd-assessments-title" data-testid="pd-assessments">
      <h2 id="pd-assessments-title" className="pd-h2">
        Assessments
      </h2>
      <ul className="grid grid-cols-2 gap-2.5">
        {ROW.map(({ id, Icon, name, href, alert }) => (
          <li key={id}>
            <Link
              to={href || `/assessment/${id}`}
              data-testid={`pd-assessment-${id}`}
              className={`flex h-full min-h-[56px] items-center gap-2 rounded-2xl border bg-white px-3 py-2.5 text-sm font-bold text-[#3D1A78] transition-colors hover:bg-[#F4EFFB] ${
                alert ? "border-[#F3B8B2]" : "border-[#E2DAF0]"
              }`}
            >
              <Icon size={18} aria-hidden="true" className={alert ? "shrink-0 text-[#B42318]" : "shrink-0"} />
              <span>{name || ASSESSMENTS[id].title}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
