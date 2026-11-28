import React, { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AppShell from "../components/AppShell";
import WizardLayout from "../components/WizardLayout";
import SafetyAlert from "../components/SafetyAlert";
import { api } from "../lib/api";
import { toast } from "sonner";
import { logError } from "../lib/logger";
import WatchFirstVideo from "../components/WatchFirstVideo";
import { detectSafetyConcern } from "../lib/safety";
import { ShieldAlert } from "lucide-react";
import { useCheckinLink } from "../lib/useCheckinLink";
import { AbuseReportingNote } from "../components/privacy/AbuseReportingNote";

const ALIGN_SITE = process.env.REACT_APP_ALIGN_SITE_URL;

// The fixed list of concerns shown to every parent. Add new items here and the
// Issues page + Priority page auto-pick them up.
export const ISSUE_TYPES = [
  {
    id: "communication_conflict",
    label: "Poor communication or constant conflict",
    placeholder: "What does the communication or conflict look like in your day-to-day?",
  },
  {
    id: "badmouthing",
    label: "Badmouthing the other parent to the child",
    placeholder: "What has your child heard or witnessed?",
  },
  {
    id: "plan_breaches",
    label: "Not following the parenting plan",
    placeholder: "Which parts of the plan are not being followed?",
  },
  {
    id: "child_as_messenger",
    label: "Using the child as a messenger or weapon",
    placeholder: "How is your child being placed in the middle?",
  },
  {
    id: "inconsistent_parenting",
    label: "Inconsistent parenting and discipline",
    placeholder: "Where are the inconsistencies between households?",
  },
  {
    id: "refusing_cooperation",
    label: "Refusing to cooperate on major decisions",
    placeholder: "Which decisions (school, medical, religion, activities) are stuck?",
  },
  {
    id: "adult_conflict_exposure",
    label: "Exposing the child to adult conflict",
    placeholder: "When and how is your child exposed to adult arguments?",
  },
  {
    id: "unreliability",
    label: "Unreliability with schedules, pickups, or visitation",
    placeholder: "What patterns of unreliability have you noticed?",
  },
  {
    id: "emotional_manipulation",
    label: "Emotional manipulation or alienating behaviors",
    placeholder: "What manipulative or alienating behaviors are you seeing?",
  },
];

// Safety concerns are not typed here: the safety step is the in-app Safety First check-in (never saved).
function SafetyStepCard() {
  const checkin = useCheckinLink(ALIGN_SITE);
  return (
    <div className="rounded-2xl border border-[#C28771]/30 bg-[#C28771]/5 p-5" data-testid="issue-safety-step-card">
      <div className="flex items-start gap-3 mb-2">
        <div className="w-7 h-7 rounded-full bg-[#C28771]/15 text-[#9A5D47] grid place-items-center mt-0.5 shrink-0">
          <ShieldAlert size={14} />
        </div>
        <div className="font-serif text-lg text-[#1A1330] leading-snug">Concerns about your child&apos;s emotional or physical safety</div>
      </div>
      <p className="text-sm text-[#4B4567] mb-3">
        Safety questions belong in the private Safety First check-in, which is never saved. Please don&apos;t type safety details here.
        If your child is in immediate danger, call 911.
      </p>
      <AbuseReportingNote testid="issue-safety-abuse-note" className="mb-3" />
      <div className="flex flex-wrap gap-2">
        <Link to="/safety-first" data-testid="issue-safety-checkin-link"
              className="inline-flex items-center rounded-full bg-[#3D1A78] px-4 py-2 text-sm font-semibold text-white hover:bg-[#2A0F5F]">
          Open Safety First
        </Link>
        {checkin && checkin !== ALIGN_SITE && (
          <a href={checkin} target="_blank" rel="noopener noreferrer" data-testid="issue-safety-align-link"
             className="inline-flex items-center rounded-full border border-[#3D1A78]/30 px-4 py-2 text-sm font-semibold text-[#3D1A78] hover:bg-white">
            Use my case code on SA CoParents Align<span className="sr-only"> (opens in a new tab)</span>
          </a>
        )}
        <Link to="/help" data-testid="issue-safety-help-link"
              className="inline-flex items-center rounded-full border border-[#3D1A78]/30 px-4 py-2 text-sm font-semibold text-[#3D1A78] hover:bg-white">
          Get help
        </Link>
      </div>
    </div>
  );
}

function IssueRow({ id, label, placeholder, value, onChange }) {
  return (
    <div className="rounded-2xl border border-transparent bg-[#EFE9F9] p-5 transition-colors" data-testid={`issue-${id}`}>
      <div className="flex items-start gap-3 mb-2">
        <div className="font-serif text-lg text-[#1A1330] leading-snug">{label}</div>
      </div>
      <textarea
        rows={3}
        className="input-soft resize-none"
        placeholder={placeholder}
        value={value || ""}
        onChange={(e) => onChange(e.target.value)}
        data-testid={`issue-${id}-textarea`}
      />
    </div>
  );
}

export default function IssuesConcerns() {
  const navigate = useNavigate();
  const [completed, setCompleted] = useState({});
  const [items, setItems] = useState({}); // { issue_id: note }
  const [other, setOther] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api
      .get("/mediation/prep")
      .then((r) => {
        setCompleted(r.data?.completed || {});
        const existing = r.data?.issues;
        if (existing?.items) setItems(existing.items);
        if (existing?.other) setOther(existing.other);
      })
      .catch((err) => logError("Failed to load prep:", err));
  }, []);

  const updateItem = (id, val) => setItems((prev) => ({ ...prev, [id]: val }));

  // Combine all free-text entries and check for crisis/support signals.
  // "danger" wins over "support". Memoised so we don't re-scan on every render.
  const safetyLevel = useMemo(() => {
    const combined = [other, ...Object.values(items || {})].filter(Boolean).join(" \n ");
    return detectSafetyConcern(combined);
  }, [items, other]);

  const [safetyDismissed, setSafetyDismissed] = useState(false);
  const showSafety = safetyLevel && !safetyDismissed;

  const onNext = async () => {
    setSaving(true);
    try {
      await api.put("/mediation/issues", { items, other });
      toast.success("Concerns noted.");
      navigate("/prep/priority");
    } catch (err) {
      logError("Save issues failed:", err);
      toast.error("Could not save. Please try again.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <WizardLayout
        currentKey="issues"
        eyebrow="Step 2 of 5"
        title="Name the concerns — without escalating them."
        description="For each item that applies to you, briefly note what you've experienced. Leave any item blank if it doesn't apply. Short, factual notes work best, and remember to strive to be objective about these issues."
        completed={completed}
        saving={saving}
        onNext={onNext}
      >
        <div className="space-y-3">
          <WatchFirstVideo
            videoSrc="/videos/issues-reflection.mp4"
            subtitle="Name your concerns — watch before you begin"
            testid="issues-watch"
          />
          {showSafety && (
            <SafetyAlert
              level={safetyLevel}
              onDismiss={() => setSafetyDismissed(true)}
            />
          )}

          <div className="rounded-2xl bg-[#EFE9F9] border border-[#3D1A78]/15 p-4 sm:p-5 flex gap-3" data-testid="issues-objective-tip">
            <div className="w-8 h-8 rounded-full bg-white grid place-items-center text-[#3D1A78] shrink-0 mt-0.5">
              <ShieldAlert size={14} />
            </div>
            <div className="text-[0.8125rem] sm:text-sm text-[#4B4567] leading-relaxed">
              <strong className="text-[#1A1330]">A gentle reminder.</strong>{" "}
              The mediator will read what you write. Short, factual notes —
              <em> "Pickup was 40 minutes late on May 3"</em> — land far better than
              feelings-first phrasing. Strive to be objective. You're describing
              <strong> what happened</strong>, not making a case.
            </div>
          </div>
          {ISSUE_TYPES.map((it) => (
            <IssueRow
              key={it.id}
              {...it}
              value={items[it.id]}
              onChange={(v) => updateItem(it.id, v)}
            />
          ))}
          <SafetyStepCard />

          <div className="rounded-2xl bg-[#EFE9F9] p-5">
            <div className="font-serif text-lg text-[#1A1330] mb-2">
              Anything else on your mind
            </div>
            <p className="text-xs text-[#4B4567] mb-3">
              Use this space for anything not covered above.
            </p>
            <textarea
              rows={4}
              className="input-soft resize-none"
              placeholder="Add your own concerns, observations, or context here."
              value={other}
              onChange={(e) => setOther(e.target.value)}
              data-testid="issue-other-textarea"
            />
          </div>
        </div>
      </WizardLayout>
    </AppShell>
  );
}
