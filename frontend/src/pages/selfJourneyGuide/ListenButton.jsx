import { useEffect, useRef, useState } from 'react';
import { Square, Volume2 } from 'lucide-react';

import { PITCH, voiceFor } from '../../utils/voice';
import { speedRate } from './voiceSpeed';

const API = `${process.env.REACT_APP_BACKEND_URL}/api/read-aloud/speak`;

export const speechSupported = () =>
  typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window;

// The Shimmer voice being played (only one at a time across the app).
let current = null;

// Stops any answer or page being read aloud (Quick Exit, closing the chat).
export const stopReading = () => {
  if (speechSupported()) window.speechSynthesis.cancel();
  current?.stop();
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

const fetchAudio = (text) =>
  fetch(API, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: text.slice(0, 1500) }) })
    .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`read aloud ${r.status}`))))
    .then((b) => URL.createObjectURL(b));

// Plays parts in the Shimmer voice, fetching the next part while one plays. Calls onPart(id) as each starts, and
// onDone(index of the part that failed, or null).
function playCloud(parts, rate, onPart, onDone) {
  let stopped = false;
  const audio = new Audio();
  const urls = [];
  const end = (failedAt) => {
    if (stopped) return;
    stopped = true;
    audio.pause();
    urls.forEach((u) => u && URL.revokeObjectURL(u));
    if (current === handle) current = null;
    onDone(failedAt);
  };
  const handle = { stop: () => end(null) };
  current?.stop();
  current = handle;
  const pending = parts.map(() => null);
  const load = (i) => {
    if (i < parts.length && !pending[i]) pending[i] = fetchAudio(parts[i].text).then((u) => (urls[i] = u));
    return pending[i];
  };
  const play = async (i) => {
    if (stopped) return;
    if (i >= parts.length) { end(null); return; }
    try {
      const url = await load(i);
      load(i + 1)?.catch(() => {});
      if (stopped) return;
      audio.src = url;
      audio.playbackRate = rate;
      onPart(parts[i].id);
      audio.onended = () => play(i + 1);
      await audio.play();
    } catch {
      end(i);
    }
  };
  play(0);
  return handle.stop;
}

// Reads text aloud. Default: the device's own voice (nothing leaves the device). With `cloud`, the Shimmer voice from
// the server, for public page text and guide answers only (never a private statement); falls back to the device voice.
// `segments` ([{ id, text }]) reads parts in order and reports the part being read through `onSegment(id)`
// (null when reading ends or stops).
export default function ListenButton({
  text, segments, onSegment, testid = 'listen-btn', label = 'Listen', stopLabel = 'Stop', ariaLabel = 'Listen to this answer',
  className = 'sj-listen', maxRate = Infinity, cloud = false,
}) {
  const [speaking, setSpeaking] = useState(false);
  const mine = useRef(null);
  const cloudStop = useRef(null);

  const onSegmentRef = useRef(onSegment);
  onSegmentRef.current = onSegment;
  useEffect(() => () => {
    if (mine.current && window.speechSynthesis?.speaking) window.speechSynthesis.cancel();
    cloudStop.current?.();
    if (mine.current || cloudStop.current) onSegmentRef.current?.(null);
  }, []);

  // Quick Exit leaves with location.replace; stop the voice so nothing keeps talking on the way out.
  useEffect(() => {
    if (!speaking) return undefined;
    window.addEventListener('pagehide', stopReading);
    return () => window.removeEventListener('pagehide', stopReading);
  }, [speaking]);

  if (!speechSupported() && !cloud) return null;

  const finish = () => {
    mine.current = null;
    cloudStop.current = null;
    setSpeaking(false);
    onSegment?.(null);
  };

  const speakDevice = (segs = segments || [{ id: null, text }]) => {
    if (!speechSupported()) return finish();
    const lang = document.documentElement.lang || 'en-US';
    const voice = voiceFor(lang);
    const parts = segs.flatMap((seg) =>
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
    if (!parts.length) return finish();
    const last = parts[parts.length - 1];
    const done = () => { if (mine.current === last) finish(); };
    parts.forEach((u) => { u.onerror = done; });
    last.onend = done;
    mine.current = last;
    parts.forEach((u) => window.speechSynthesis.speak(u));
  };

  const toggle = () => {
    const wasSpeaking = speaking;
    stopReading();
    if (wasSpeaking) {
      // Some browsers don't report the cancel, so reset here.
      finish();
      return;
    }
    setSpeaking(true);
    if (!cloud) return speakDevice();
    const parts = (segments || [{ id: null, text }]).filter((s) => s.text && s.text.trim());
    if (!parts.length) return finish();
    // If the Shimmer voice fails, the device voice reads the rest.
    cloudStop.current = playCloud(parts, Math.min(speedRate(), maxRate), (id) => onSegment?.(id),
      (failedAt) => { cloudStop.current = null; if (failedAt === null) finish(); else speakDevice(parts.slice(failedAt)); });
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
      data-voice={cloud ? 'shimmer' : 'device'}
    >
      {speaking ? <Square size={14} aria-hidden="true" /> : <Volume2 size={16} aria-hidden="true" />} {speaking ? stopLabel : label}
    </button>
  );
}
