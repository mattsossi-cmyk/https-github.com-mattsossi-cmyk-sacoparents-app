import React, { useState } from "react";
import { MessageCircle } from "lucide-react";

import { FIELDS } from "../../lib/parentStatement";
import { GuideChat } from "../../pages/portal/guide/GuideChat";
import { useGuideChat } from "../../pages/portal/guide/useGuideChat";

const STARTERS = [
  "What does each question mean?",
  "Suggest wording for what my child needs",
  "Help me word my commitment",
  "Make my answers more child-focused",
  "Make it shorter and clearer",
];

const cardText = (parent, values) =>
  FIELDS.filter((f) => values[f.key].trim())
    .map((f) => `${typeof f.label === "string" ? f.label : f.label[parent]}: ${values[f.key].trim()}`)
    .join("\n")
    .slice(0, 3800);

function Chat({ parent, values }) {
  const chat = useGuideChat("/journey-guide/foundation-card/chat", {
    section: `${parent}'s Foundation Statement`,
    card: cardText(parent, values),
  });
  return (
    <GuideChat
      chat={chat}
      tp={`fs-chat-${parent.toLowerCase()}`}
      title="Wording helper"
      greeting="Hi! I can explain any question on your card and suggest wording you can copy in. I only see this card's answers."
      starters={{ label: "Your statement", items: STARTERS }}
      voice
      voiceAutoSend
      listen
      compact
    />
  );
}

// AI wording helper for the parent's own card. The chat is saved to their account; card answers are not.
export function CardChat({ parent, values }) {
  const [open, setOpen] = useState(false);
  const id = parent.toLowerCase();
  return (
    <div className="fs-chat" data-testid={`fs-chat-wrap-${id}`}>
      <button type="button" className="fs-btn fs-chat-toggle" aria-expanded={open} onClick={() => setOpen((o) => !o)} data-testid={`fs-chat-toggle-${id}`}>
        <MessageCircle size={16} aria-hidden="true" /> {open ? "Close the wording helper" : "Get help with wording"}
      </button>
      {open && (
        <>
          <p className="fs-hint" data-testid={`fs-chat-privacy-${id}`}>
            Your card answers are sent with each question so the helper can suggest wording; they aren&rsquo;t saved. The chat is saved to your account and only you can see it. With Talk, your words are sent as soon as you stop talking.
          </p>
          <Chat parent={parent} values={values} />
        </>
      )}
    </div>
  );
}
