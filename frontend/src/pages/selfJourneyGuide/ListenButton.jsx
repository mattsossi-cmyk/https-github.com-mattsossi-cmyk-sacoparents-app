import { useEffect, useRef, useState } from 'react';
import { Square, Volume2 } from 'lucide-react';

import { PITCH, voiceFor } from '../../utils/voice';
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
    if (speaking) {
      // Some browsers don't report the cancel, so reset here.
      mine.current = null;
      setSpeaking(false);
      onSegment?.(null);
      return;
    }
    const lang = document.documentElement.lang || 'en-US';
    const voice = voiceFor(lang);
    const parts = (segments || [{ id: null, text }]).flatMap((seg) =>
      chunks(seg.text).map((c, i) => {
        const u = new SpeechSynthesisUtterance(c);
        if (voice) u.voice = voice;
        u.lang = voice ? voice.lang : lang;
        u.rate = Math.min(speedRate(), maxRate);
        u.pitch = PITCH;
        if (i === 0 && onSegment) u.onstart = () => onSegment(seg.id);
        return u;
      }),
    );
    if (!parts.length) return;
    const done = () => {
      if (mine.current !== last) return;
      mine.current = null;
      setSpeaking(false);
      onSegment?.(null);
    };
    const last = parts[parts.length - 1];
    parts.forEach((u) => { u.onerror = done; });
    last.onend = done;
    mine.current = last;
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
      {speaking ? <Square size={14} aria-hidden="true" /> : <Volume2 size={16} aria-hidden="true" />} {speaking ? stopLabel : label}
    </button>
  );
}
