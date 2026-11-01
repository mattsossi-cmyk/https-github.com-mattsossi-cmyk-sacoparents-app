// SA CoParents — Self Journey (30-minute version), the founder's file wired into the app.
// Route: /self-journey (pages/selfJourney30/index.jsx passes the signed-in parent and the assessments).
//
// Plug in your existing assessments with the three optional props:
//   <SelfJourney
//     userId={currentUser.id}
//     SafetyAssessment={MySafetyCheck}            // must call props.onResult('clear' | 'concern')
//     CoParentingAssessment={MyCoParentingCheck}  // optional: props.onComplete(result)
//     ChildNeedsAssessment={MyFocusedCheck}       // receives props.area (e.g. "Medical needs") and props.onComplete(result)
//   />
// If a prop is missing, a labelled placeholder shows instead (the Safety one also shows test buttons).

import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useOwnFooterLink } from "../../lib/footerLink";

const API = `${process.env.REACT_APP_BACKEND_URL}/api/self-journey`;

// ---------- Content (edit copy and timings here) ----------
const STEPS = [
  { short: "Safety", kicker: "Start here", title: "Your Safety Comes First", min: 10, cta: "Begin My Self Journey →",
    intro: "Every family's situation is different. Before beginning your Self Journey, SA CoParents wants to help you determine whether this pathway is appropriate for your circumstances. The whole journey takes about {total} minutes, and you can save and stop anytime." },
  { short: "Situation", kicker: "Step 1 · Your situation", title: "Understanding Where You Are Today", min: 3, cta: "Continue to Self Assessment →",
    intro: "Mostly taps. There are no right answers, and what you share here carries into later steps." },
  { short: "Self", kicker: "Step 2 · About you", title: "Understanding Yourself as a Parent", min: 2, cta: "Explore My Co-Parenting Relationship →",
    intro: "Rate where you feel you are today. This is just for you, and you can revisit it anytime." },
  { short: "Co-parenting", kicker: "Step 3 · Your relationship", title: "Understanding Your Co-Parenting Relationship", min: 11, cta: "Identify My Child's Needs →",
    intro: "Look at how decisions, communication and boundaries work today, and what might work better." },
  { short: "Child", kicker: "Step 4 · Your child", title: "Understanding Your Child's Needs", min: 4, cta: "Create My Foundation Statement →",
    intro: "Shift the focus to your child. Tap the areas that apply, then open one or two now." },
  { short: "Foundation", kicker: "Step 5 · Your foundation", title: "Building Your Parenting Foundation", min: 5, cta: "Prepare for Mediation →",
    intro: "Name the principles that will guide your decisions. Three quick questions, then we draft it for you to edit." },
  { short: "Mediation", kicker: "Step 6 · Next conversations", title: "Preparing for Child-Focused Mediation", min: 4, cta: "View My Journey Summary →",
    intro: "We've started this from your earlier answers. Adjust anything that doesn't fit." },
  { short: "Summary", kicker: "Your journey", title: "Your SA CoParents Self Journey", min: 1, cta: "Save My Journey",
    intro: "Here is everything you have worked through. Review, edit any section, or download it to share." },
];
const LAST = STEPS.length - 1;
// Safety and Co-parenting are about 10 min each with today's full checks, 3 and 4 with the shorter ones (admin switches).
const stepMin = (i, config) => (i === 0 && config.branching_safety ? 3 : i === 3 && config.short_coparenting ? 4 : STEPS[i].min);
const sumMin = (from, config) => STEPS.slice(from).reduce((a, _p, k) => a + stepMin(from + k, config), 0);

const STAGES = [
  { id: "separated", label: "Just separated or divorcing", reco: [1, 2, 4] },
  { id: "planning", label: "Developing a parenting plan", reco: [4, 5, 6] },
  { id: "communication", label: "Communication is difficult", reco: [2, 3] },
  { id: "ongoing", label: "Managing an ongoing arrangement", reco: [4, 5] },
  { id: "highConflict", label: "Dealing with high conflict", reco: [3, 6] },
];

const CONCERNS = ["Schedule & handoffs", "Communication", "School", "Health", "Rules & discipline", "Money", "My child’s emotions", "Safety"];
const IMPROVE = ["Calmer handoffs", "Fewer arguments", "Consistent routines", "Clearer decisions", "More time with my child", "Better communication"];
const SELF_AREAS = ["Emotional readiness", "Communication confidence", "Parenting strengths", "Handling personal challenges", "Recognizing my child's needs", "Openness to different options"];
const CP_TOPICS = ["Schedule & handoffs", "Communication", "School", "Health", "Rules & discipline", "Money"];
const APPROACHES = [
  { id: "coop", name: "Working together", desc: "Shared decisions and regular communication." },
  { id: "parallel", name: "Parallel parenting", desc: "Each parent runs their own time, with minimal, structured contact." },
  { id: "unsure", name: "Not sure yet", desc: "That's okay. The assistant can help you think it through." },
];
const NEEDS = [
  { name: "Educational needs", desc: "School routines, learning support and staying on track across two homes." },
  { name: "Medical needs", desc: "Ongoing care, medications and how health decisions are shared." },
  { name: "Emotional & psychological needs", desc: "How your child is coping, and the stability and reassurance that help." },
  { name: "Developmental & special needs", desc: "Milestones, therapies and supports that need consistency." },
];
const VALUES = ["Stability", "Safety", "Honesty", "Respect", "Consistency", "Flexibility", "Education", "Connection"];
const ISSUES = ["Parenting schedule", "Holidays & breaks", "School decisions", "Medical decisions", "Communication rules", "Exchanges & transport", "Child expenses", "Moving or relocation"];
const FLEX = ["Schedule details", "Exchange times & places", "Holidays", "How we communicate", "Activities", "Not sure yet"];
// Step 1 concerns → Step 6 issues (answer once, reuse)
const ISSUE_MAP = {
  "Schedule & handoffs": ["Parenting schedule", "Exchanges & transport"],
  Communication: ["Communication rules"],
  School: ["School decisions"],
  Health: ["Medical decisions"],
  Money: ["Child expenses"],
};

// Every parent sees the same path label whatever their safety result, so a glance at the screen reveals nothing.
const PATH_NAME = "Your path: structured co-parenting";
const LEVELS = {
  cooperative: { name: PATH_NAME, cp: "Shared decisions and joint planning can work well for your family. Use this page to plan together.", med: "Mediation can help you turn shared decisions into a written parenting plan.", boundary: "Agree on how and when you'll communicate, and keep it about your child." },
  difficult: { name: PATH_NAME, cp: "Short, structured written messages and clear agreements can keep things calmer. Focus on one topic at a time.", med: "A mediator can keep discussions structured. Write your key points down beforehand so you stay focused.", boundary: "Written messages, one topic at a time, with an agreed reply window." },
  high: { name: PATH_NAME, cp: "Keep communication brief, factual and in writing. Parallel parenting lets each home run on its own routines with less contact.", med: "Ask about separate-room (shuttle) mediation or a mediator experienced with high-conflict cases.", boundary: "Brief, factual, written-only contact through a co-parenting app." },
  safety: { name: PATH_NAME, cp: "This page focuses on parallel parenting and structured, written tools that need little direct contact.", med: "Formats to ask a professional about include separate-room mediation and attorney-assisted negotiation.", boundary: "Contact through protected or third-party channels only." },
};

const DONE_MSGS = ["", "You took a first step by naming what matters most to you and your child.", "You took a positive step toward understanding yourself as a parent.", "You've mapped out how co-parenting works today. That's not easy.", "You put your child's needs at the center of your planning.", "You named the principles that will guide your decisions.", "You're better prepared for the conversations ahead."];

const EMPTY = {
  step: 0, max: 0, safety: "none", stage: null, approach: null, ratings: {}, tags: {}, text: {},
  openNeed: null, draft: "", approved: false,
};

// ---------- Small building blocks ----------
const cx = (...c) => c.filter(Boolean).join(" ");
const slug = (t) => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");

function Chips({ options, selected, onToggle, testid }) {
  return (
    <div className="flex flex-wrap gap-2">
      {options.map((o) => {
        const on = selected.includes(o);
        return (
          <button key={o} type="button" aria-pressed={on} onClick={() => onToggle(o)} data-testid={`${testid}-${slug(o)}`}
            className={cx("min-h-[44px] px-3.5 rounded-full text-sm font-bold border-[1.5px]",
              on ? "bg-[#5B3FA0] text-white border-[#5B3FA0]" : "bg-white text-[#3E2A78] border-[#D8D0EA]")}>
            {o}
          </button>
        );
      })}
    </div>
  );
}

function Group({ legend, hint, optional, children }) {
  return (
    <fieldset className="flex flex-col gap-1.5 border-0 p-0 m-0 min-w-0">
      <legend className="p-0 mb-0.5 font-bold text-sm">
        {legend} {optional && <span className="font-normal text-[#5E5672]">(optional)</span>}
      </legend>
      {hint && <div className="text-xs text-[#5E5672]">{hint}</div>}
      {children}
    </fieldset>
  );
}

function TextBox({ id, label, optional, value, onChange, rows = 2, single }) {
  const cls = "border border-[#D8D0EA] rounded-[10px] p-2.5 text-[15px]";
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="font-bold text-sm">
        {label} {optional && <span className="font-normal text-[#5E5672]">(optional)</span>}
      </label>
      {single
        ? <input id={id} data-testid={`sj30-text-${id}`} value={value} onChange={(e) => onChange(e.target.value)} className={cx(cls, "min-h-[44px]")} />
        : <textarea id={id} data-testid={`sj30-text-${id}`} rows={rows} value={value} onChange={(e) => onChange(e.target.value)} className={cx(cls, "resize-y")} />}
    </div>
  );
}

function Note({ warn, title, children, testid }) {
  return (
    <div data-testid={testid} className={cx("rounded-xl p-3 text-sm leading-relaxed mb-4",
      warn ? "bg-[#FFF4E5] border border-[#F3D7A8] text-[#5C3A00]" : "bg-[#F7F4FD] text-[#4A4358]")}>
      {title && <div className="font-extrabold mb-0.5">{title}</div>}
      <div>{children}</div>
    </div>
  );
}

function Placeholder({ children }) {
  return (
    <div className="border-[1.5px] border-dashed border-[#C9BDE8] rounded-[10px] bg-[#F7F4FD] py-5 px-3 text-center text-[13px] text-[#5E5672]">
      {children}
    </div>
  );
}

// ---------- Main component ----------
export default function SelfJourney({ userId, preview = false, authHeaders = {}, SafetyAssessment, CoParentingAssessment, ChildNeedsAssessment }) {
  // preview: a demo (guest) visitor can look through every step read-only; nothing is saved.
  // authHeaders stays empty here: the app signs parents in with a cookie, sent by credentials: "include".
  const navigate = useNavigate();
  useOwnFooterLink(); // the journey shows its own privacy links, so the page itself never scrolls
  const [s, setS] = useState(EMPTY);
  const [loaded, setLoaded] = useState(!userId);
  const [locked, setLocked] = useState(false); // on the safety pathway (own flag or a Safety Hold), never who or why
  const [config, setConfig] = useState({});
  // The "already set up" note only for parents locked when the page opened, so a fresh result's close screen never changes.
  const [lockedAtLoad, setLockedAtLoad] = useState(false);
  const [toast, setToast] = useState("");
  const [celebrate, setCelebrate] = useState(0);
  const toastTimer = useRef(null);
  const contentRef = useRef(null);

  const patch = (p) => setS((prev) => ({ ...prev, ...p }));
  const flash = (msg) => {
    setToast(msg);
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(""), 2600);
  };

  // Load saved progress
  useEffect(() => {
    if (!userId) return;
    fetch(`${API}/${encodeURIComponent(userId)}`, { credentials: "include", headers: authHeaders })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data && data.state) setS({ ...EMPTY, ...data.state });
        if (data) { setLocked(!!data.locked); setLockedAtLoad(!!data.locked); setConfig(data.config || {}); }
      })
      .catch(() => {})
      .finally(() => setLoaded(true));
  }, [userId]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = async (silent) => {
    if (preview) { if (!silent) flash("This is a preview, so nothing is saved. Sign in to keep your answers."); return; }
    if (!userId) { if (!silent) flash("Progress saved on this device only (no user signed in)."); return; }
    try {
      const r = await fetch(`${API}/${encodeURIComponent(userId)}`, {
        method: "PUT", credentials: "include",
        headers: { "Content-Type": "application/json", ...authHeaders },
        body: JSON.stringify({ state: s }),
      });
      if (r.ok) {
        const d = await r.json();
        setLocked(!!d.locked);
        if (d.state && d.state.safety !== s.safety) patch({ safety: d.state.safety });
      }
      if (!silent) flash(r.ok ? "Progress saved. You can pick up right here anytime." : "Couldn't save just now. Please try again.");
    } catch { if (!silent) flash("Couldn't save just now. Please try again."); }
  };

  // Autosave when the step changes
  const firstRun = useRef(true);
  useEffect(() => {
    if (firstRun.current || !loaded) { firstRun.current = false; return; }
    save(true);
    if (contentRef.current) contentRef.current.scrollTop = 0;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [s.step]);

  // The safety result is kept on the account as soon as the check is finished.
  useEffect(() => {
    if (loaded && s.safety !== "none") save(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [s.safety]);

  // Typed and tapped answers are saved shortly after the parent stops, so closing the tab loses nothing.
  useEffect(() => {
    if (!loaded) return undefined;
    const t = setTimeout(() => save(true), 1500);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [s.text, s.tags, s.ratings, s.needResults, s.draft, s.approved, s.approach, s.stage, s.openNeed, s.safetyLater]);

  // ----- Derived values -----
  const step = s.step;
  const pg = STEPS[step];
  // "review" = an amber result waiting for a reviewer: the safety pathway until they decide.
  const concern = s.safety === "concern" || s.safety === "review" || locked;
  const stage = STAGES.find((x) => x.id === s.stage) || null;
  const level = concern ? "safety" : s.stage === "highConflict" ? "high" : s.stage === "communication" ? "difficult" : "cooperative";
  const L = LEVELS[level];
  const tags = (k) => s.tags[k] || [];
  const text = (k) => s.text[k] || "";
  const setText = (k) => (v) => patch({ text: { ...s.text, [k]: v } });

  const toggleTag = (k, fallback = [], cap = 0) => (label) => {
    const cur = [...(s.tags[k] || fallback)];
    const at = cur.indexOf(label);
    if (at === -1) { if (cap && cur.length >= cap) cur.shift(); cur.push(label); } else cur.splice(at, 1);
    patch({ tags: { ...s.tags, [k]: cur } });
  };

  const m1Default = useMemo(() => {
    const out = [];
    (s.tags.q2 || []).forEach((c) => (ISSUE_MAP[c] || []).forEach((x) => { if (!out.includes(x)) out.push(x); }));
    return out;
  }, [s.tags.q2]);
  const m1Sel = s.tags.m1 || m1Default;

  const approaches = concern || level === "high" ? APPROACHES.filter((a) => a.id !== "coop") : APPROACHES;
  const needSel = NEEDS.filter((n) => tags("cn").includes(n.name));

  const minsLeft = s.max >= LAST ? 0 : sumMin(s.max, config);
  const pgMin = stepMin(step, config);
  const pct = Math.round((Math.min(s.max, LAST) / LAST) * 100);
  const filled = (k) => !!(text(k).trim() || tags(k).length);

  let countLabel = "";
  if (step === 1) countLabel = `${(s.stage ? 1 : 0) + ["q2", "q3", "q4"].filter(filled).length} of 4 answered · all optional`;
  if (step === 2) countLabel = `${Object.keys(s.ratings).length} of 6 rated · all optional`;
  if (step === 6) countLabel = `${(m1Sel.length ? 1 : 0) + ["m4", "m2", "m5"].filter(filled).length} of 4 answered · all optional`;

  const canNext = step !== 0 || preview || locked || s.safety !== "none";
  let cta = pg.cta;
  if (preview && step === LAST) cta = "Sign in to start my journey →";

  const goTo = (i) => { if (i <= s.max) { setCelebrate(0); patch({ step: i }); } };
  const next = () => {
    if (!canNext) return;
    if (step === LAST) {
      if (preview) { window.location.assign("/login?redirect=%2Fself-journey"); return; }
      save(false); flash("Your Self Journey is saved."); return;
    }
    const n = step + 1;
    setCelebrate(step >= 1 && !preview ? step : 0);
    patch({ step: n, max: Math.max(s.max, n) });
  };
  const back = () => { if (step > 0) { setCelebrate(0); patch({ step: step - 1 }); } };

  // Quick exit: replace history so Back doesn't return here
  const quickExit = (e) => { e.preventDefault(); window.location.replace("https://weather.com"); };

  const makeDraft = () => {
    const vals = tags("fv");
    const parts = [];
    parts.push(`As a parent, my focus is on ${text("f1").trim() || "what my child needs most"}.`);
    if (vals.length) parts.push(`The values that guide my decisions are ${vals.join(", ").toLowerCase()}.`);
    if (tags("q4").length) parts.push(`I want to work toward ${tags("q4").join(", ").toLowerCase()}.`);
    if (text("f4").trim()) parts.push(`One commitment within my control: ${text("f4").trim()}.`);
    parts.push("I will keep my child's wellbeing at the center of every decision.");
    patch({ draft: parts.join(" ").replace(/\.\./g, "."), approved: false });
  };

  // Summary: which sections have any answer yet (index 4, Foundation, uses its draft / approval).
  const started = [
    !!(s.stage || tags("q2").length || tags("q4").length || filled("q3")),
    Object.keys(s.ratings).length > 0,
    !!(s.approach || s.cpResult || tags("cpA").length || tags("cpD").length),
    tags("cn").length > 0,
    false,
    !!(m1Sel.length || ["m4", "m2", "m5"].some(filled)),
  ];
  const sections = ["Parenting Situation Overview", "Self Assessment Reflections", "Co-Parenting Relationship", "Child's Identified Needs", "Foundation Statement", "Mediation Preparation & Options", "Next Steps & Available Resources"];

  if (!loaded) return <div data-testid="sj30-loading" className="p-6 text-[#5E5672]">Loading your journey…</div>;

  return (
    <div data-testid="sj30-root" className="relative mx-auto flex h-[100dvh] max-w-[480px] flex-col overflow-hidden bg-white print:h-auto print:overflow-visible font-['Nunito_Sans',system-ui,sans-serif] text-[#221C30]">
      {/* Header */}
      <header className="print:hidden flex items-center justify-between gap-2 border-b border-[#ECE7F6] py-2 pl-4 pr-3">
        <a href="/" className="flex min-h-[44px] items-center gap-2 font-extrabold text-[15px] text-[#3E2A78] no-underline" aria-label="SA CoParents home">
          <span aria-hidden="true" className="flex h-8 w-8 items-center justify-center rounded-full border-[3px] border-[#5B3FA0] text-[11px] font-extrabold text-[#5B3FA0]">SA</span>
          SA CoParents
        </a>
        <div className="flex items-center gap-1">
          {preview
            ? <a href="/login?redirect=%2Fself-journey" data-testid="sj30-preview-signin" className="inline-flex min-h-[44px] items-center px-1.5 text-sm font-bold text-[#5B3FA0] no-underline">Sign in</a>
            : <button type="button" onClick={() => save(false)} data-testid="sj30-save" className="min-h-[44px] px-1.5 text-sm font-bold text-[#5B3FA0]">Save</button>}
          <a href="https://weather.com" onClick={quickExit} data-testid="sj30-quick-exit" className="inline-flex min-h-[44px] items-center rounded-[10px] bg-[#221C30] px-3 text-sm font-extrabold text-white no-underline hover:bg-black">✕ Quick exit</a>
        </div>
      </header>

      {/* Progress */}
      <div className="px-4 pb-2 pt-2.5">
        <div className="mb-1 flex items-baseline justify-between text-[13px]">
          <span data-testid="sj30-step-label" className="font-bold text-[#3E2A78]">{step === 0 ? "Before you begin" : `Step ${step} of ${LAST} · ${pg.short}`}</span>
          <span data-testid="sj30-progress-pct" className="font-extrabold text-[#1D6B40]">{pct}% complete</span>
        </div>
        <div className="grid grid-cols-8 gap-1">
          {STEPS.map((p, i) => (
            <button key={p.short} type="button" onClick={() => goTo(i)} data-testid={`sj30-progress-step-${i}`}
              aria-label={`Step ${i + 1} of ${STEPS.length}: ${p.short}${i > s.max ? " (not yet reached)" : ""}`}
              className="h-6 py-[9px]">
              <span className={cx("block h-1.5 w-full rounded", i === step ? "bg-[#5B3FA0]" : i <= s.max ? "bg-[#B9A8E0]" : "bg-[#E6E1EF]")} />
            </button>
          ))}
        </div>
        <div className="flex justify-between gap-2 text-xs text-[#5E5672]">
          <span data-testid="sj30-page-minutes">{step === LAST ? "Review your journey" : `This page: about ${pgMin} min`}</span>
          <span data-testid="sj30-mins-left">{minsLeft ? `About ${minsLeft} min left overall` : "All steps done"}</span>
        </div>
      </div>

      {/* Content */}
      <main ref={contentRef} className="flex-1 overflow-y-auto px-4 pb-28 pt-2 print:overflow-visible print:pb-0">
        {celebrate > 0 && (
          <div role="status" data-testid="sj30-celebrate" className="my-2 flex items-start gap-3 rounded-[14px] border border-[#CFE6D8] bg-[#EEF7F1] py-3 pl-3.5 pr-1 text-[#1F4D33]">
            <span aria-hidden="true" className="mt-0.5 flex h-7 w-7 flex-none items-center justify-center rounded-full bg-[#1D7A47] text-white">✓</span>
            <div className="flex-1">
              <div className="text-[15px] font-extrabold">Step {celebrate} complete</div>
              <div className="mt-0.5 text-sm leading-snug">{DONE_MSGS[celebrate]}</div>
              <div className="mt-1 text-[13px] text-[#2F5D43]">{step === LAST ? "Now: review your journey" : `Now: ${pg.title} · about ${pgMin} min`}</div>
            </div>
            <button type="button" aria-label="Dismiss" onClick={() => setCelebrate(0)} data-testid="sj30-celebrate-dismiss" className="-mt-2 h-11 w-11 flex-none">✕</button>
          </div>
        )}

        {preview && (
          <div role="note" data-testid="sj30-preview-banner" className="my-2 rounded-[14px] border border-[#E3DCF3] bg-[#F7F4FD] p-3.5 text-[13px] leading-snug text-[#4A4358]">
            <div className="text-sm font-extrabold text-[#221C30]">This is a preview</div>
            You can look through every step, but nothing can be filled in or saved. Sign in to take the safety check and start your own journey.
            <a href="/login?redirect=%2Fself-journey" data-testid="sj30-preview-banner-signin" className="mt-2 flex min-h-[44px] items-center justify-center rounded-xl bg-[#5B3FA0] text-sm font-extrabold text-white no-underline">Sign in or create a free account</a>
          </div>
        )}

        <fieldset disabled={preview} data-testid="sj30-steps" className="m-0 min-w-0 border-0 p-0">
        <div className="mt-1.5 flex flex-wrap items-center gap-2">
          <div className="text-xs font-extrabold uppercase tracking-[0.08em] text-[#5B3FA0]">{pg.kicker}</div>
          {stage && stage.reco.includes(step) && (
            <span className="rounded-xl bg-[#EEF7F1] px-2.5 py-0.5 text-xs font-extrabold text-[#1D6B40]">Recommended for you</span>
          )}
        </div>
        <h1 data-testid="sj30-title" className="mb-2.5 mt-1.5 font-['Lora',Georgia,serif] text-[26px] font-semibold leading-tight">{pg.title}</h1>
        <p className="mb-4 text-[15px] leading-relaxed text-[#4A4358]">
          {preview && step === LAST ? "Once you're signed in, everything you work through comes together here, ready to download or share with a professional." : pg.intro.replace("{total}", sumMin(0, config))}
        </p>
        {countLabel && <div className="-mt-2.5 mb-4 text-[13px] font-bold text-[#3E2A78]">{countLabel}</div>}

        {/* 0 · SAFETY */}
        {step === 0 && (
          <>
            {preview ? (
              <Note title="Sign in to take the safety check" testid="sj30-safety-signin">
                The safety check is private to your account, so it needs you to be signed in. In this preview you can still look at the other steps.
                <a href="/login?redirect=%2Fself-journey" data-testid="sj30-safety-signin-link" className="mt-2 block font-extrabold text-[#5B3FA0] underline">Sign in to take it</a>
              </Note>
            ) : lockedAtLoad && s.safety === "none" ? (
              <Note title={PATH_NAME} testid="sj30-safety-locked">
                This step is already set up for your account. You can go straight to Step 1.
              </Note>
            ) : (
            <div className="flex flex-col gap-2.5 rounded-[14px] border border-[#E3DCF3] p-4">
              <div className="text-[15px] font-extrabold">Family Violence &amp; Communication Safety Assessment</div>
              {SafetyAssessment
                ? <SafetyAssessment status={s.safety} config={config} later={!!s.safetyLater} onLater={() => patch({ safetyLater: true })}
                    onResult={(r) => patch({ safety: r, safetyLater: false, approach: r !== "clear" && s.approach === "coop" ? null : s.approach })} />
                : <>
                    <Placeholder>[Existing safety assessment embeds here]</Placeholder>
                    <div className="mt-2 text-xs font-bold text-[#5E5672]">TEST ONLY — SIMULATE A RESULT</div>
                    <div className="flex gap-2">
                      {[["clear", "No concerns identified"], ["concern", "Concerns identified"]].map(([v, l]) => (
                        <button key={v} type="button" data-testid={`sj30-safety-sim-${v}`} onClick={() => patch({ safety: v, approach: v === "concern" && s.approach === "coop" ? null : s.approach })}
                          className={cx("min-h-[44px] flex-1 rounded-xl border-[1.5px] px-2.5 py-2 text-sm font-bold",
                            s.safety === v ? "border-[#5B3FA0] bg-[#5B3FA0] text-white" : "border-[#D8D0EA] bg-white text-[#3E2A78]")}>{l}</button>
                      ))}
                    </div>
                  </>}
            </div>
            )}
            {!preview && (locked || s.safety !== "none") && (
              <div data-testid="sj30-safety-resources" className="mt-3.5 flex flex-col gap-2 rounded-xl border border-[#E3DCF3] bg-[#F7F4FD] p-3.5 text-sm leading-relaxed text-[#4A4358]">
                <div className="font-extrabold text-[#221C30]">{PATH_NAME}</div>
                <div>You&rsquo;re ready to begin. If anything changes, you can come back to this step at any time.</div>
                <div className="border-t border-[#E3DCF3] pt-2 font-bold text-[#221C30]">Help is always here</div>
                <div>If you are in immediate danger, call 911.</div>
                <div>National Domestic Violence Hotline: <a href="tel:18007997233" className="font-bold text-[#3E2A78]">1-800-799-7233</a> or text START to 88788.</div>
                <div>Family Violence Prevention Services (San Antonio, 24/7): <a href="tel:2107338810" className="font-bold text-[#3E2A78]">210-733-8810</a></div>
                <div>Bexar County Family Justice Center: <a href="tel:2106310100" className="font-bold text-[#3E2A78]">210-631-0100</a></div>
              </div>
            )}
          </>
        )}

        {/* 1 · SITUATION */}
        {step === 1 && (
          <div className="flex flex-col gap-5">
            <div className="rounded-[10px] bg-[#F7F4FD] px-3 py-2.5 text-[13px] text-[#5E5672]">All questions are optional. Share only what you're comfortable with.</div>
            <Group legend="Where are you right now?" hint="We'll highlight the steps most helpful for you. Every step stays open.">
              {STAGES.map((x) => (
                <button key={x.id} type="button" aria-pressed={s.stage === x.id} data-testid={`sj30-stage-${x.id}`}
                  onClick={() => patch({ stage: x.id, approach: x.id === "highConflict" && s.approach === "coop" ? null : s.approach })}
                  className={cx("min-h-[48px] rounded-xl px-3.5 py-2.5 text-left text-sm font-bold",
                    s.stage === x.id ? "border-2 border-[#5B3FA0] bg-[#F3EFFB]" : "border-[1.5px] border-[#D8D0EA] bg-white")}>{x.label}</button>
              ))}
            </Group>
            <Group legend="What concerns are most important to you?" hint="Tap any that apply">
              <Chips options={CONCERNS} selected={tags("q2")} onToggle={toggleTag("q2")} testid="sj30-q2" />
            </Group>
            <TextBox id="q3" single optional label="One thing that's working well for your child" value={text("q3")} onChange={setText("q3")} />
            <Group legend="What would you like to improve?" hint="Tap any that apply">
              <Chips options={IMPROVE} selected={tags("q4")} onToggle={toggleTag("q4")} testid="sj30-q4" />
            </Group>
          </div>
        )}

        {/* 2 · SELF */}
        {step === 2 && (
          <>
            <div className="flex flex-col gap-3.5">
              {SELF_AREAS.map((name, ai) => (
                <div key={name} className="rounded-xl border border-[#ECE7F6] p-3">
                  <div className="mb-2 text-sm font-bold">{name}</div>
                  <div className="grid grid-cols-5 gap-1.5">
                    {[1, 2, 3, 4, 5].map((n) => {
                      const on = s.ratings[ai] === n;
                      return (
                        <button key={n} type="button" aria-label={`${name}: ${n} of 5`} aria-pressed={on} data-testid={`sj30-rating-${ai}-${n}`}
                          onClick={() => patch({ ratings: { ...s.ratings, [ai]: n } })}
                          className={cx("min-h-[44px] rounded-[10px] border-[1.5px] text-[15px] font-extrabold",
                            on ? "border-[#5B3FA0] bg-[#5B3FA0] text-white" : "border-[#D8D0EA] bg-white text-[#3E2A78]")}>{n}</button>
                      );
                    })}
                  </div>
                  <div className="mt-1 flex justify-between text-[11px] text-[#5E5672]"><span>Still growing</span><span>A real strength</span></div>
                </div>
              ))}
            </div>
            <div className="mt-3.5 text-[13px] leading-relaxed text-[#5E5672]">This is a personal reflection, not a diagnosis. Your answers are saved with today's date so you can see how you grow.</div>
          </>
        )}

        {/* 3 · CO-PARENTING */}
        {step === 3 && (
          <>
            <Note title={L.name} testid="sj30-cp-note">{L.cp}</Note>
            <div className="mb-4">
              {CoParentingAssessment
                ? <CoParentingAssessment concern={concern} config={config} done={!!s.cpResult} onComplete={(r) => patch({ cpResult: r })} />
                : <Placeholder>[Existing Co-Parenting Assessment embeds here]</Placeholder>}
            </div>
            <div className="mb-2 text-sm font-bold">Which approach feels closest to right for now?</div>
            <div className="mb-4 flex flex-col gap-2">
              {approaches.map((a) => (
                <button key={a.id} type="button" aria-pressed={s.approach === a.id} onClick={() => patch({ approach: a.id })} data-testid={`sj30-approach-${a.id}`}
                  className={cx("min-h-[56px] rounded-xl px-3.5 py-3 text-left",
                    s.approach === a.id ? "border-2 border-[#5B3FA0] bg-[#F3EFFB]" : "border-[1.5px] border-[#D8D0EA] bg-white")}>
                  <span className="block text-sm font-extrabold">{a.name}</span>
                  <span className="mt-0.5 block text-[13px] text-[#5E5672]">{a.desc}</span>
                </button>
              ))}
            </div>
            <div className="flex flex-col gap-4">
              <Group legend="Where do you already agree?" optional><Chips options={CP_TOPICS} selected={tags("cpA")} onToggle={toggleTag("cpA")} testid="sj30-cpA" /></Group>
              <Group legend="Where do you disagree most?" optional><Chips options={CP_TOPICS} selected={tags("cpD")} onToggle={toggleTag("cpD")} testid="sj30-cpD" /></Group>
            </div>
          </>
        )}

        {/* 4 · CHILD NEEDS */}
        {step === 4 && (
          <>
            <div className="mb-4">
              <Group legend="Which areas apply to your child?" hint="Tap any that apply">
                <Chips options={NEEDS.map((n) => n.name)} selected={tags("cn")} onToggle={toggleTag("cn")} testid="sj30-cn" />
              </Group>
            </div>
            {needSel.length === 0 && (
              <div className="rounded-[10px] bg-[#F7F4FD] p-3 text-sm text-[#5E5672]">Nothing selected yet. If none apply right now, you can continue.</div>
            )}
            <div className="flex flex-col gap-2.5">
              {needSel.map((n, i) => {
                const open = s.openNeed === n.name;
                return (
                  <div key={n.name} className="overflow-hidden rounded-xl border border-[#E3DCF3]">
                    <button type="button" aria-expanded={open} onClick={() => patch({ openNeed: open ? null : n.name })} data-testid={`sj30-need-${slug(n.name)}`}
                      className="flex min-h-[56px] w-full items-center justify-between gap-2.5 bg-white px-3.5 py-3 text-left">
                      <span>
                        <span className="block text-[15px] font-extrabold">{n.name}</span>
                        <span className="mt-0.5 block text-xs text-[#5E5672]">{open ? "In progress" : i < 2 ? "Do now · about 2 min" : "Saved for later · optional"}</span>
                      </span>
                      <span aria-hidden="true" className={cx("text-[#5B3FA0] transition-transform", open && "rotate-180")}>▾</span>
                    </button>
                    {open && (
                      <div className="flex flex-col gap-2.5 px-3.5 pb-3.5">
                        <div className="text-sm leading-relaxed text-[#4A4358]">{n.desc}</div>
                        {ChildNeedsAssessment
                          ? <ChildNeedsAssessment area={n.name} value={(s.needResults || {})[n.name]}
                              onComplete={(r) => setS((prev) => ({ ...prev, needResults: { ...(prev.needResults || {}), [n.name]: r } }))} />
                          : <Placeholder>[Existing focused assessment embeds here]</Placeholder>}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
            <div className="mt-3.5 text-[13px] leading-relaxed text-[#5E5672]">Do one or two now. Any others stay saved for later, so this step stays short. You don't need to include names, school details or medical records here.</div>
          </>
        )}

        {/* 5 · FOUNDATION */}
        {step === 5 && (
          <div className="flex flex-col gap-3.5">
            <TextBox id="f1" label="What does your child need most from you?" value={text("f1")} onChange={setText("f1")} />
            <Group legend="Which values matter most to you?" hint="Tap up to three">
              <Chips options={VALUES} selected={tags("fv")} onToggle={toggleTag("fv", [], 3)} testid="sj30-fv" />
            </Group>
            <TextBox id="f4" label="One commitment within your control" value={text("f4")} onChange={setText("f4")} />
            <div className="text-[13px] leading-relaxed text-[#5E5672]">Your draft also uses what you shared in earlier steps, so you won't have to repeat yourself.</div>
            {!s.draft ? (
              <button type="button" onClick={makeDraft} data-testid="sj30-draft-make" className="min-h-[48px] w-full rounded-xl border-[1.5px] border-[#5B3FA0] bg-white text-[15px] font-extrabold text-[#5B3FA0]">Draft my Foundation Statement</button>
            ) : (
              <div className="flex flex-col gap-2.5 rounded-[14px] border border-[#E3DCF3] bg-[#FBFAFE] p-3.5">
                <label htmlFor="draft" className="text-sm font-extrabold">Your draft — edit any word</label>
                <textarea id="draft" data-testid="sj30-draft-text" rows={6} value={s.draft} onChange={(e) => patch({ draft: e.target.value, approved: false })}
                  className="resize-y rounded-[10px] border border-[#D8D0EA] p-2.5 font-['Lora',Georgia,serif] text-[15px] leading-relaxed" />
                <button type="button" onClick={() => patch({ approved: !s.approved })} data-testid="sj30-draft-approve"
                  className={cx("min-h-[48px] rounded-xl border-[1.5px] text-[15px] font-extrabold",
                    s.approved ? "border-[#1D7A47] bg-[#EEF7F1] text-[#1D6B40]" : "border-[#5B3FA0] bg-[#5B3FA0] text-white")}>
                  {s.approved ? "Approved ✓  (tap to keep editing)" : "I approve this statement"}
                </button>
                <button type="button" onClick={makeDraft} data-testid="sj30-draft-redraft" className="min-h-[44px] text-sm font-bold text-[#5B3FA0]">Redraft from my answers</button>
              </div>
            )}
          </div>
        )}

        {/* 6 · MEDIATION */}
        {step === 6 && (
          <>
            <Note title={L.name} testid="sj30-med-note">{L.med}</Note>
            <div className="flex flex-col gap-3.5">
              <Group legend="Issues to address" hint={!s.tags.m1 && m1Default.length ? "Prefilled from your Step 1 concerns. Tap to change." : "Tap any that apply"}>
                <Chips options={ISSUES} selected={m1Sel} onToggle={toggleTag("m1", m1Default)} testid="sj30-m1" />
              </Group>
              <Group legend="Where can you be flexible?" optional>
                <Chips options={FLEX} selected={tags("m4")} onToggle={toggleTag("m4")} testid="sj30-m4" />
              </Group>
              <TextBox id="m2" label="Your biggest concern for your child" value={text("m2")} onChange={setText("m2")} />
              <TextBox id="m5" optional label="Questions for a mediator or professional" value={text("m5")} onChange={setText("m5")} />
              <Note title="Communication safeguards" testid="sj30-boundary-note">Based on your path: {L.boundary}</Note>
            </div>
          </>
        )}

        {/* 7 · SUMMARY */}
        {step === 7 && (
          <>
            <div className="flex flex-col overflow-hidden rounded-[14px] border border-[#E3DCF3]">
              {sections.map((name, i) => {
                const status = i === 4 ? (s.approved ? "Approved by you" : s.draft ? "Draft — needs your approval" : "Not started yet")
                  : i === 6 ? "Personalized to your answers" : started[i] ? "Completed" : "Not started yet";
                return (
                  <div key={name} className="flex items-center justify-between gap-2.5 border-b border-[#ECE7F6] px-3.5 py-2.5">
                    <div>
                      <div className="text-sm font-bold">{name}</div>
                      <div className="mt-0.5 text-xs text-[#5E5672]">{status}</div>
                    </div>
                    {i < 6 && <button type="button" aria-label={`Edit ${name}`} onClick={() => goTo(i + 1)} data-testid={`sj30-summary-edit-${i}`} className="min-h-[44px] min-w-[52px] text-sm font-extrabold text-[#5B3FA0]">Edit</button>}
                  </div>
                );
              })}
            </div>
            <div className="mt-4 flex items-center justify-between gap-2.5 rounded-[14px] border border-[#E3DCF3] py-3 pl-3.5 pr-2">
              <div>
                <div className="text-sm font-extrabold">Your path</div>
                <div className="mt-0.5 text-[13px] text-[#4A4358]">{stage ? stage.label : "Not chosen yet"}</div>
                <div className="mt-0.5 text-xs text-[#5E5672]">{L.name}</div>
              </div>
              <button type="button" aria-label="Change your path" onClick={() => goTo(1)} data-testid="sj30-summary-change-path" className="min-h-[44px] min-w-[64px] text-sm font-extrabold text-[#5B3FA0]">Change</button>
            </div>
            <div className="mt-4 flex gap-2">
              <button type="button" onClick={() => window.print()} data-testid="sj30-download-pdf" className="min-h-[48px] flex-1 rounded-xl border-[1.5px] border-[#5B3FA0] bg-white text-sm font-extrabold text-[#5B3FA0]">Download PDF</button>
              <button type="button" onClick={() => navigate("/share/professional")} data-testid="sj30-share-professional" className="min-h-[48px] flex-1 rounded-xl border-[1.5px] border-[#5B3FA0] bg-white text-sm font-extrabold text-[#5B3FA0]">Share with a professional</button>
            </div>
          </>
        )}
        </fieldset>
        <div className="mt-8 flex flex-wrap justify-center gap-x-3 gap-y-1 text-xs text-[#5E5672] print:hidden" data-testid="sj30-privacy-links">
          <a href="/privacy-notice" className="font-semibold text-[#5B3FA0] underline">Privacy Notice</a>
          <a href="/who-can-see-my-information" className="font-semibold text-[#5B3FA0] underline">Who can see my information</a>
          <a href="/help" className="font-semibold text-[#5B3FA0] underline">Get help</a>
        </div>
      </main>

      {/* Footer */}
      <footer className="print:hidden absolute inset-x-0 bottom-0 flex gap-2.5 border-t border-[#ECE7F6] bg-white px-4 pb-4 pt-3">
        <button type="button" onClick={back} disabled={step === 0} data-testid="sj30-back"
          className={cx("min-h-[52px] rounded-[14px] border-[1.5px] border-[#D8D0EA] bg-white px-4 text-[15px] font-extrabold", step === 0 ? "text-[#B3ADBF]" : "text-[#3E2A78]")}>Back</button>
        <button type="button" onClick={next} disabled={!canNext} data-testid="sj30-next"
          className={cx("min-h-[52px] flex-1 rounded-[14px] px-3.5 text-[15px] font-extrabold text-white", canNext ? "bg-[#1D7A47]" : "cursor-not-allowed bg-[#9BBFA9]")}>{cta}</button>
      </footer>

      {toast && (
        <div role="status" data-testid="sj30-toast" className="absolute inset-x-4 top-16 rounded-xl bg-[#221C30] px-3.5 py-3 text-sm leading-snug text-white shadow-lg">{toast}</div>
      )}
    </div>
  );
}
