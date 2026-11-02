import { Switch } from "../../components/ui/switch";
import { ReasonAction } from "./ReasonAction";
import { ShortCheckPreview } from "./ShortCheckPreview";
import { day } from "./SafetyCards";

const FLAG_STYLE = { red: "bg-[#FDECEC] text-[#9B1C1C]", amber: "bg-[#FFF4E5] text-[#8A4B00]", skipped_red: "bg-[#FFF4E5] text-[#8A4B00]", history: "bg-[#EEF2F7] text-[#3B4A5E]" };
const FLAG_LABEL = { red: "Red", amber: "Amber", skipped_red: "Skipped (red question)", history: "History" };

function Answers({ items }) {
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

export function ReviewsCard({ reviews, onDecide }) {
  return (
    <section className="rounded-2xl border border-[#E5E0EE] bg-white p-5" data-testid="admin-safety-reviews">
      <h2 className="font-serif text-2xl text-[#1A1330]">Safety check reviews</h2>
      <p className="mt-1 text-sm text-[#4B4567]">
        Amber results wait here. Until you decide, the parent&rsquo;s screens are exactly the same as any parent with no concerns. Red results are already on the safety pathway; mark them reviewed once followed up. Answers are saved only for amber and red.
      </p>
      <div className="mt-4 divide-y divide-[#EEE9F5]">
        {reviews.length === 0 && <p className="py-3 text-sm text-[#6E6787]" data-testid="admin-safety-reviews-empty">Nothing waiting for review.</p>}
        {reviews.map((r) => (
          <div key={r.review_id} className="py-4" data-testid={`admin-safety-review-${r.review_id}`}>
            <div className="flex flex-wrap items-center gap-2">
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${FLAG_STYLE[r.tier]}`}>{r.tier === "red" ? "Red · on safety pathway" : "Amber · waiting for review"}</span>
              <span className="font-semibold text-[#1A1330]">{r.name || "Parent"}</span>
              <span className="text-sm text-[#6E6787]">{r.email} · {day(r.created_at)}</span>
            </div>
            {r.combo_red && <div className="mt-1 text-xs font-semibold text-[#9B1C1C]">Red because of three or more recent amber answers (not counting the weapon question) with a weapon or a recent separation.</div>}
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
          </div>
        ))}
      </div>
    </section>
  );
}

const SETTINGS = [
  ["branching_safety", "Branching safety check", "On: parents answer 10 core questions and only the follow-ups their answers open (about 3 minutes). Off: today's 36 questions."],
  ["short_coparenting", "Short co-parenting check", "On: 10 questions inside the Self Journey (about 4 minutes; parents answer at least 8). Off: today's full 67-question assessment."],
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
          </div>
        ))}
      </div>
    </section>
  );
}
