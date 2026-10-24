import { useEffect, useRef, useState } from 'react';

import { speedRate } from './voiceSpeed';

export const speechSupported = () =>
  typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;

// Stops any answer or page being read aloud (Quick Exit, closing the chat).
export const stopReading = () => {
  if (speechSupported()) window.speechSynthesis.cancel();
};

// Short sentence groups: some browsers stop long single utterances part-way.
function chunks(text) {
  const sentences = text.replace(/[→↗›‹]/g, '').match(/[^.!?\n]+[.!?]*\s*/g) || [text];
  const out = [];
  sentences.forEach((s) => {
    const last = out[out.length - 1];
    if (last && last.length + s.length < 220) out[out.length - 1] = last + s;
    else out.push(s);
  });
  return out.map((c) => c.trim()).filter(Boolean);
}

// Reads text aloud with the device's own voice. Nothing leaves the device; only plays when tapped.
// `segments` ([{ id, text }]) reads parts in order and reports the part being read through `onSegment(id)`
// (null when reading ends or stops).
export default function ListenButton({
  text, segments, onSegment, testid = 'listen-btn', label = 'Listen', stopLabel = 'Stop', ariaLabel = 'Listen to this answer',
  className = 'sj-listen', maxRate = Infinity,
}) {
  const [speaking, setSpeaking] = useState(false);
  const mine = useRef(null);

  const onSegmentRef = useRef(onSegment);
  onSegmentRef.current = onSegment;
  useEffect(() => () => {
    if (mine.current && window.speechSynthesis?.speaking) window.speechSynthesis.cancel();
    if (mine.current) onSegmentRef.current?.(null);
  }, []);

  // Quick Exit leaves with location.replace; stop the voice so nothing keeps talking on the way out.
  useEffect(() => {
    if (!speaking) return undefined;
    const stop = () => window.speechSynthesis.cancel();
    window.addEventListener('pagehide', stop);
    return () => window.removeEventListener('pagehide', stop);
  }, [speaking]);

  if (!speechSupported()) return null;

  const toggle = () => {
    window.speechSynthesis.cancel();
    if (speaking) return;
    const parts = (segments || [{ id: null, text }]).flatMap((seg) =>
      chunks(seg.text).map((c, i) => {
        const u = new SpeechSynthesisUtterance(c);
        u.lang = document.documentElement.lang || 'en-US';
        u.rate = Math.min(speedRate(), maxRate);
        if (i === 0 && onSegment) u.onstart = () => onSegment(seg.id);
        return u;
      }),
    );
    if (!parts.length) return;
    const done = () => {
      mine.current = null;
      setSpeaking(false);
      onSegment?.(null);
    };
    parts.forEach((u) => { u.onerror = done; });
    parts[parts.length - 1].onend = done;
    mine.current = parts[parts.length - 1];
    setSpeaking(true);
    parts.forEach((u) => window.speechSynthesis.speak(u));
  };

  return (
    <button
      type="button"
      className={`${className}${speaking ? ' is-on' : ''}`}
      onClick={toggle}
      aria-pressed={speaking}
      aria-label={speaking ? `${stopLabel} reading aloud` : ariaLabel}
      data-testid={testid}
      data-speaking={speaking ? 'true' : 'false'}
    >
      <span aria-hidden="true">{speaking ? '■' : '🔊'}</span> {speaking ? stopLabel : label}
    </button>
  );
}
