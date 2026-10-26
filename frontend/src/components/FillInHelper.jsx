import React, { useEffect, useRef, useState } from "react";
import { MessageCircle, RotateCcw } from "lucide-react";
import { FILL_IN_TOPICS } from "../data/fillInHelpData";

const GREETING = "Hi! Tap a topic, then a question, and I'll explain how to fill in that part. Please use your children's initials, not their names.";
const STEP_IDS = new Set(["communication", "transitions", "decisions", "information", "routines", "differences", "school", "medical", "safety"]);

// Tap-a-question helper. Answers are built in; nothing is typed, sent or saved.
export function FillInHelper({ topicIds = null, testid = "fill-in-helper", compact = false, greeting = GREETING }) {
  const topics = topicIds
    ? topicIds.map((id) => FILL_IN_TOPICS.find((t) => t.id === id))
    : FILL_IN_TOPICS.filter((t) => t.id !== "app" && !STEP_IDS.has(t.id));
  const [topicId, setTopicId] = useState(topics[0].id);
  const [chat, setChat] = useState([]);
  const endRef = useRef(null);
  const topic = topics.find((t) => t.id === topicId);

  useEffect(() => {
    if (chat.length) endRef.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [chat]);

  const ask = (item) => setChat((c) => [...c, { q: item.q, a: item.a }]);

  return (
    <section className={`rounded-2xl border border-[#D6CFE8] bg-white flex flex-col ${compact ? "" : "min-h-[420px]"}`} data-testid={testid}>
      <header className="flex items-center gap-3 px-4 py-3 border-b border-[#EEEAF5]">
        <div className="w-9 h-9 rounded-xl grid place-items-center bg-[#F5F1FB] text-[#3D1A78] shrink-0">
          <MessageCircle size={18} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="font-serif text-base text-[#1A1330] leading-tight">Fill-in helper</div>
          <p className="text-[0.7rem] text-[#4B4567]">Ready-made answers. Nothing you tap is saved or sent.</p>
        </div>
        {chat.length > 0 && (
          <button
            type="button"
            onClick={() => setChat([])}
            className="inline-flex items-center gap-1 text-xs font-semibold text-[#3D1A78] rounded-full px-2.5 py-1.5 hover:bg-[#F5F1FB] transition-colors"
            data-testid="fill-in-helper-reset"
          >
            <RotateCcw size={12} /> Start over
          </button>
        )}
      </header>

      <div className={`flex-1 overflow-y-auto px-4 py-3 space-y-3 ${compact ? "max-h-[260px]" : "max-h-[360px]"}`} aria-live="polite" data-testid={`${testid}-chat`}>
        <Bubble from="helper" text={greeting} testid={`${testid}-greeting`} />
        {chat.map((m, i) => (
          <React.Fragment key={i}>
            <Bubble from="parent" text={m.q} testid={`fill-in-helper-q-${i}`} />
            <Bubble from="helper" text={m.a} testid={`fill-in-helper-a-${i}`} />
          </React.Fragment>
        ))}
        <div ref={endRef} />
      </div>

      <div className="border-t border-[#EEEAF5] px-4 py-3 space-y-2">
        <div className={`flex flex-wrap gap-1.5 ${topics.length < 2 ? "hidden" : ""}`} role="tablist" aria-label="Topics">
          {topics.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={t.id === topicId}
              onClick={() => setTopicId(t.id)}
              className={`shrink-0 rounded-full px-3 py-1.5 text-xs font-semibold border transition-colors ${
                t.id === topicId ? "bg-[#3D1A78] text-white border-[#3D1A78]" : "bg-white text-[#3D1A78] border-[#D6CFE8] hover:bg-[#F5F1FB]"
              }`}
              data-testid={`fill-in-helper-topic-${t.id}`}
            >
              {t.label}
            </button>
          ))}
        </div>
        <div className="flex flex-col gap-1.5" data-testid="fill-in-helper-questions">
          {topic.questions.map((item, i) => (
            <button
              key={item.q}
              type="button"
              onClick={() => ask(item)}
              className="text-left text-sm rounded-xl border border-[#E5E0EE] px-3 py-2 text-[#1A1330] hover:border-[#3D1A78] hover:bg-[#FAF8FD] transition-colors"
              data-testid={`fill-in-helper-question-${topic.id}-${i}`}
            >
              {item.q}
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}

function Bubble({ from, text, testid }) {
  const mine = from === "parent";
  return (
    <div className={`flex ${mine ? "justify-end" : "justify-start"}`}>
      <p
        className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
          mine ? "bg-[#3D1A78] text-white rounded-br-sm" : "bg-[#F5F1FB] text-[#1A1330] rounded-bl-sm"
        }`}
        data-testid={testid}
      >
        {text}
      </p>
    </div>
  );
}
