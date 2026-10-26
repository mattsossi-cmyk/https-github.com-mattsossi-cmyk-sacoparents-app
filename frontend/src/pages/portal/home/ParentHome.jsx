import React, { useEffect, useMemo, useRef } from "react";
import { useNavigate } from "react-router-dom";
import confetti from "canvas-confetti";
import { toast } from "sonner";

import ParentDashboard, { buildSteps } from "../../../components/parentDashboard/ParentDashboard";
import { useCaseSettings } from "../../../lib/useCaseSettings";
import { finishedOn } from "../../../components/caseSettings/FamilyCheckinCard";
import { ThanksNote } from "../../../components/caseSettings/FamilyCheckinNotes";
import { useCheckinThanks } from "../../../lib/useCheckinThanks";
import { useAccessLogLink } from "../../../lib/useCheckinLink";
import { useCalmMode } from "../../../lib/useCalmMode";
import { useDashboardData } from "./useDashboardData";
import { useDashboardCelebrations } from "./useDashboardCelebrations";
import { WeeklyWinNote } from "./WeeklyWinNote";
import { AssessmentsRow } from "./AssessmentsRow";
import { readJourneyDone } from "../../SelfJourney";

const NEW_SELF_ASSESSMENT = "/assessment/self-assessment";

const PATH_PROP = { court_ordered: "court", self_journey: "self", mediation_prep: "mediation" };
// Dashboard step -> court-code "requested" key. Only the Self-Assessment is requestable.
const REQUESTED_KEY = { selfAssessment: "self" };
const IMAGES = {
  selfAssessment: "/images/sa-self-assessment-640.webp",
  communication: "/images/comm-builder-art-640.webp",
  courtChecklist: "/images/court-journey-640.webp",
};
const OPEN = {
  self: "/dashboard?open=self-assessment",
  comm: "/communication-builder",
  court: "/dashboard?open=court",
};

const hasDraft = (d) => !!d && (d.started || Object.keys(d.answers || {}).length > 0);

function stepStatus({ checkinDone, saHistory, saLocalDone, data, biffCount }) {
  const prepAny = Object.values(data.prep?.completed || {}).some(Boolean);
  const c = data.checklist;
  return {
    prepAny,
    status: {
      checkin: checkinDone ? "done" : "unknown",
      selfAssessment: saHistory.history.length || saLocalDone ? "done" : hasDraft(data.draft) ? "in_progress" : "todo",
      communication: biffCount > 0 ? "done" : "todo",
      order: data.agreements.length ? "done" : prepAny ? "in_progress" : "todo",
      courtChecklist: c?.total && c.done >= c.total ? "done" : c?.done > 0 ? "in_progress" : "todo",
    },
  };
}

const burst = () => {
  if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
  try {
    confetti({ particleCount: 60, spread: 70, startVelocity: 35, origin: { x: 0.5, y: 0.75 }, colors: ["#7c3aed", "#2563eb", "#10b981", "#f59e0b"], ticks: 150, scalar: 0.9 });
  } catch {
    /* best-effort */
  }
};

// Parent home: wires ParentDashboard to real step status, links, celebrations and the weekly note.
export function ParentHome({ user, saHistory, biffCount, biffReady, actions, builderPath, afterSteps }) {
  const navigate = useNavigate();
  const path = PATH_PROP[user?.journey_path] || null;
  const data = useDashboardData(user?.user_id, path === "court");
  const settings = useCaseSettings();
  const checkinDone = settings?.setup_complete === true;
  const [thanks, closeThanks] = useCheckinThanks(checkinDone);
  const celebrations = useDashboardCelebrations(user?.user_id);
  // Court Ordered parents keep the saved Self-Assessment; everyone else gets the new on-screen one.
  const court = path === "court";
  const saLocalDone = !court && readJourneyDone().includes("self-assessment");
  const { status, prepAny } = stepStatus({ checkinDone, saHistory, saLocalDone, data, biffCount });
  const whoHasLooked = useAccessLogLink();
  const { calm } = useCalmMode();

  const links = useMemo(
    () => ({
      checkin: "/safety-first",
      selfAssessment: court ? OPEN.self : NEW_SELF_ASSESSMENT,
      communication: OPEN.comm,
      order: prepAny ? "/summary" : "/prep/child-goals",
      courtChecklist: OPEN.court,
      whoCanSee: "/who-can-see-my-information",
      whoHasLooked,
      privacy: "/privacy-notice",
      getHelp: "/help",
    }),
    [prepAny, whoHasLooked, court]
  );
  const steps = buildSteps(path, status, links);
  const requested = new Set([...(data.requested?.keys || []), ...(data.requested?.professional_keys || [])]);
  const open = steps.filter((s) => s.id !== "checkin" && s.status !== "done");
  const nextId = (open.find((s) => requested.has(REQUESTED_KEY[s.id])) || open[0])?.id || null;

  const ready = !!user && data.ready && data.ok && saHistory.loaded && biffReady && celebrations.steps !== undefined;
  const doneKeys = steps.filter((s) => s.id !== "checkin" && s.status === "done").map((s) => s.id);
  const handled = useRef(null);
  useEffect(() => {
    const sig = doneKeys.join(",");
    if (!ready || handled.current === sig) return;
    handled.current = sig;
    if (celebrations.steps === null) {
      celebrations.record(doneKeys, true);
      return;
    }
    const fresh = doneKeys.filter((k) => !celebrations.steps[k]);
    if (!fresh.length) return;
    if (!calm) burst();
    toast.success("Step done", {
      description: steps.filter((s) => fresh.includes(s.id)).map((s) => s.title).join(", "),
      className: calm ? "calm-toast" : undefined,
    });
    celebrations.record(fresh, false);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, doneKeys.join(",")]);

  const onNavigate = (href) => {
    const action = { [OPEN.self]: actions.openSelfAssessment, [OPEN.comm]: actions.openCommBuilder, [OPEN.court]: actions.openCourt, [builderPath]: actions.openBuilder }[href];
    if (action) action();
    else navigate(href);
  };

  return (
    <ParentDashboard
      embedded
      checkinCard
      checkinDoneOn={checkinDone ? finishedOn(settings.setup_completed_on) : null}
      checkinNote={thanks ? <ThanksNote testid="pd-checkin" onClose={closeThanks} /> : null}
      parentName={user?.name ? user.name.split(" ")[0] : null}
      path={path}
      status={status}
      links={links}
      onNavigate={onNavigate}
      images={IMAGES}
      nextId={nextId}
      extras={{ order: { label: "Parallel Parenting Option Builder", href: builderPath } }}
      belowNext={
        <>
          <WeeklyWinNote steps={steps} celebrated={celebrations.steps} />
          <AssessmentsRow />
        </>
      }
      afterSteps={afterSteps}
    />
  );
}
