import { Switch } from "../../components/ui/switch";
import { ReasonAction } from "./ReasonAction";
import { ReviewNotes } from "./ReviewNotes";
import { ShortCheckPreview } from "./ShortCheckPreview";
import { TestAlertButton } from "./TestAlertButton";
import { day } from "./SafetyCards";

const FLAG_STYLE = { red: "bg-[#FDECEC] text-[#9B1C1C]", amber: "bg-[#FFF4E5] text-[#8A4B00]", skipped_red: "bg-[#FFF4E5] text-[#8A4B00]", history: "bg-[#EEF2F7] text-[#3B4A5E]" };
const FLAG_LABEL = { red: "Red", amber: "Amber", skipped_red: "Skipped (red question)", history: "History" };
const DAY_MS = 24 * 60 * 60 * 1000;

// How long a review has waited, and whether it's past 24 hours.
export function waited(iso, now = Date.now()) {
  const ms = Math.max(0, now - new Date(iso).getTime());
  const mins = Math.floor(ms / 60000);
  const label = mins < 60 ? `${mins} min` : mins < 1440 ? `${Math.floor(mins / 60)} h` : `${Math.floor(mins / 1440)} d ${Math.floor((mins % 1440) / 60)} h`;
  return { label, over: ms > DAY_MS };
}

export function Answers({ items }) {
  return (
    <ul className="mt-2 space-y-1 text-sm">
      {items.map((it) => (
        <li key={it.id} className="flex flex-wrap gap-x-2">
          <span className="text-[#4B4567]">{it.id}. {it.question}</span>
          <span className="font-semibold text-[#1A1330]">{it.answer}</span>
          {it.flag && <span className={`rounded-full px-2 text-xs font-semibold ${FLAG_STYLE[it.flag]}`}>{FLAG_LABEL[it.flag]}</span>}
        </li>
      ))}
    </ul>
  );
}

function Contact({ c }) {
  const bits = [c.channel, c.best_times && `best times: ${c.best_times}`, c.voicemail === true ? "voicemail OK" : c.voicemail === false ? "no voicemail" : null].filter(Boolean);
  return <div className="mt-2 text-sm"><span className="font-semibold">Safe contact:</span> {bits.length ? bits.join(" · ") : "not given"}</div>;
}

export function ReviewsCard({ reviews, onDecide, onNote }) {
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="admin-safety-reviews">
      <h2 className="font-serif text-2xl text-[#1A1330]">Safety check reviews</h2>
      <p className="mt-1 text-sm text-[#4B4567]">
        Amber results wait here. Until you decide, the parent&rsquo;s screens are exactly the same as any parent with no concerns. Red results are already on the safety pathway; mark them reviewed once followed up. Answers are saved only for amber and red. Anything waiting more than 24 hours is highlighted.
      </p>
      <div className="mt-4 divide-y divide-[#EEE9F5]">
        {reviews.length === 0 && <p className="py-3 text-sm text-[#6E6787]" data-testid="admin-safety-reviews-empty">Nothing waiting for review.</p>}
        {reviews.map((r) => {
          const w = waited(r.created_at);
          return (
          <div key={r.review_id} className={`py-4 ${w.over ? "border-l-4 !border-l-[#D98E04] bg-[#FFF8EC] pl-3 pr-2" : ""}`}
            data-testid={`admin-safety-review-${r.review_id}`} data-overdue={w.over ? "true" : "false"}>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${FLAG_STYLE[r.tier]}`}>{r.tier === "red" ? "Red · on safety pathway" : "Amber · waiting for review"}</span>
              <span className="font-semibold text-[#1A1330]">{r.name || "Parent"}</span>
              <span className="text-sm text-[#6E6787]">{r.email} · {day(r.created_at)}</span>
              <span data-testid={`admin-safety-review-waiting-${r.review_id}`}
                className={w.over ? "rounded-full bg-[#FBE3BF] px-2 py-0.5 text-xs font-bold text-[#8A4B00]" : "text-xs text-[#6E6787]"}>
                {w.over ? `Waiting ${w.label} · over 24 hours` : `Waiting ${w.label}`}
              </span>
              {r.escalated_at && (
                <span className="text-xs font-semibold text-[#8A4B00]" data-testid={`admin-safety-review-escalated-${r.review_id}`}>
                  Second alert sent {day(r.escalated_at)}
                </span>
              )}
            </div>
            {r.combo_red && <div className="mt-1 text-xs font-semibold text-[#9B1C1C]">Red because of three or more recent amber answers (the weapon question counts as one) with a weapon or a recent separation.</div>}
            <Answers items={r.items} />
            {r.note && <div className="mt-2 text-sm"><span className="font-semibold">Anything else:</span> &ldquo;{r.note}&rdquo;</div>}
            <Contact c={r.contact} />
            <div className="mt-3 flex flex-wrap gap-2">
              {r.status === "pending" ? (
                <>
                  <ReasonAction label="Move to safety pathway" confirmLabel="Move and hold their cases" testid={`admin-safety-move-${r.review_id}`}
                    hint="Your review note (required, kept in the log)" onConfirm={(n) => onDecide(r.review_id, "moved", n)} />
                  <ReasonAction label="Keep standard path" confirmLabel="Keep standard path" testid={`admin-safety-keep-${r.review_id}`}
                    hint="Your review note (required, kept in the log)" onConfirm={(n) => onDecide(r.review_id, "kept", n)} />
                </>
              ) : (
                <ReasonAction label="Mark reviewed" confirmLabel="Mark reviewed" testid={`admin-safety-reviewed-${r.review_id}`}
                  hint="How was this followed up? (required, kept in the log)" onConfirm={(n) => onDecide(r.review_id, "reviewed", n)} />
              )}
            </div>
            <ReviewNotes review={r} onNote={onNote} />
          </div>
          );
        })}
      </div>
    </section>
  );
}

const SETTINGS = [
  ["branching_safety", "Branching safety check", "On: parents answer 10 core questions and only the follow-ups their answers open (about 3 minutes). Off: today's 36 questions."],
  ["short_coparenting", "Short co-parenting check", "On: 10 questions inside the Self Journey (about 4 minutes; parents answer at least 8). Off: today's full 67-question assessment."],
  ["review_emails", "Email reviewers about new reviews", "On: every named reviewer gets \u201cA safety review is waiting.\u201d when a new amber or red result arrives. If a red result is still waiting after 24 hours, backup reviewers (or you, if there's no backup) get one second alert. The emails have no names, answers or details."],
];

export function SettingsCard({ settings, onChange }) {
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="admin-safety-settings">
      <h2 className="font-serif text-2xl text-[#1A1330]">Self Journey settings</h2>
      <div className="mt-3 divide-y divide-[#EEE9F5]">
        {SETTINGS.map(([key, label, desc]) => (
          <div key={key} className="py-3">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="font-semibold text-[#1A1330]">{label}</div>
                <div className="text-sm text-[#4B4567]">{desc}</div>
              </div>
              <Switch checked={!!settings[key]} onCheckedChange={(v) => onChange(key, v)} data-testid={`admin-safety-setting-${key}`} aria-label={label} />
            </div>
            {key === "short_coparenting" && <ShortCheckPreview />}
            {key === "review_emails" && <TestAlertButton />}
          </div>
        ))}
      </div>
    </section>
  );
}
