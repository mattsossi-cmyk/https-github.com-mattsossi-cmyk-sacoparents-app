import { useEffect, useRef, useState } from "react";
import { Loader2, Mic, Square } from "lucide-react";
import { toast } from "sonner";

import { api } from "../../lib/api";
import { stopSpeaking } from "../../utils/voice";

const MAX_SECONDS = 120;
const TYPES = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/aac"];
const SIZES = { sm: "h-10 min-w-[40px]", md: "h-11 min-w-[44px]" };
const LOOKS = {
  idle: "border-[#D9D1EA] bg-white text-[#3D1A78] hover:bg-[#F5F2FA]",
  recording: "border-[#B42318] bg-[#B42318] text-white",
  working: "border-[#D9D1EA] bg-white text-[#3D1A78] opacity-70",
};

const canRecord = () => typeof window !== "undefined" && !!window.MediaRecorder && !!navigator.mediaDevices?.getUserMedia;
const pickType = () => TYPES.find((t) => window.MediaRecorder.isTypeSupported?.(t)) || "";
const extFor = (type) => (type.includes("mp4") || type.includes("aac") ? "mp4" : "webm");
// Shown at the top so it never covers the box the parent is asked to check.
const TOP = { position: "top-center" };
const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

// Adds spoken words to what's already in the box, within the box's length limit.
export const addSpoken = (prev, text, max) => (prev.trim() ? `${prev.trim()} ${text}` : text).slice(0, max);

function release(r) {
  if (!r) return;
  r.unwatch?.();
  if (r.recorder.state !== "inactive") r.recorder.stop();
  r.stream.getTracks().forEach((t) => t.stop());
}

// Calls onSilence once the parent has spoken and then stayed quiet for QUIET_MS.
const QUIET_MS = 1500;
function watchSilence(stream, onSilence) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return () => {};
  const ctx = new Ctx();
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(analyser);
  const buf = new Uint8Array(analyser.fftSize);
  let heard = false;
  let quietSince = null;
  const id = setInterval(() => {
    analyser.getByteTimeDomainData(buf);
    const rms = Math.sqrt(buf.reduce((sum, v) => sum + ((v - 128) / 128) ** 2, 0) / buf.length);
    const now = Date.now();
    if (rms > 0.04) {
      heard = true;
      quietSince = null;
    } else if (heard) {
      quietSince = quietSince ?? now;
      if (now - quietSince > QUIET_MS) onSilence();
    }
  }, 100);
  return () => {
    clearInterval(id);
    ctx.close().catch(() => {});
  };
}

// Voice typing: records a short clip, turns it into words and puts them in the box to check before sending.
// With `autoSend`, recording stops when the parent stops talking and the words are sent straight away.
// The recording is sent only for transcription and is never saved.
export function VoiceTypeButton({ guard, onText, testid, disabled = false, size = "md", label = "", className = "", autoSend = false }) {
  const [state, setState] = useState("idle");
  const [seconds, setSeconds] = useState(0);
  const rec = useRef(null);
  const dropped = useRef(false);
  // The recording ends after later renders; always hand the words to the latest box contents.
  const onTextRef = useRef(onText);
  onTextRef.current = onText;

  useEffect(() => () => {
    dropped.current = true;
    release(rec.current);
  }, []);

  useEffect(() => {
    if (state !== "recording") return undefined;
    const tick = setInterval(() => setSeconds((s) => s + 1), 1000);
    const leave = () => {
      dropped.current = true;
      release(rec.current);
    };
    window.addEventListener("pagehide", leave);
    return () => {
      clearInterval(tick);
      window.removeEventListener("pagehide", leave);
    };
  }, [state]);

  useEffect(() => {
    if (seconds >= MAX_SECONDS) rec.current?.recorder.stop();
  }, [seconds]);

  if (!canRecord()) return null;

  const upload = async (blob, type) => {
    setState("working");
    const form = new FormData();
    form.append("audio", blob, `voice.${extFor(type)}`);
    try {
      const { data } = await api.post("/voice/transcribe", form);
      if (data.text) {
        onTextRef.current(data.text);
        if (!autoSend) toast("Check the words, then send when you're ready.", TOP);
      } else {
        toast("We didn't catch any words. Please try again.", TOP);
      }
    } catch (err) {
      toast.error(err?.response?.data?.detail || "We couldn't turn that into words. Please try again or type instead.", TOP);
    } finally {
      setState("idle");
    }
  };

  const start = async (e) => {
    if (guard.locked) {
      guard.openNotice(e.currentTarget, guard.feature);
      return;
    }
    stopSpeaking();
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      toast.error("Please allow the microphone to use voice typing, or type instead.", TOP);
      return;
    }
    const type = pickType();
    const recorder = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
    const parts = [];
    recorder.ondataavailable = (ev) => ev.data.size && parts.push(ev.data);
    recorder.onstop = () => {
      rec.current?.unwatch?.();
      stream.getTracks().forEach((t) => t.stop());
      rec.current = null;
      if (dropped.current) return;
      const kind = recorder.mimeType || type || "audio/webm";
      upload(new Blob(parts, { type: kind }), kind);
    };
    dropped.current = false;
    const unwatch = autoSend ? watchSilence(stream, () => recorder.state === "recording" && recorder.stop()) : null;
    rec.current = { recorder, stream, unwatch };
    recorder.start();
    setSeconds(0);
    setState("recording");
  };

  const onClick = (e) => (state === "recording" ? rec.current?.recorder.stop() : start(e));
  const recording = state === "recording";
  const aria = recording ? "Stop recording and turn it into words" : state === "working" ? "Turning your words into text" : "Speak instead of typing";

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled || state === "working"}
      aria-label={aria}
      aria-pressed={recording}
      title={aria}
      data-testid={testid}
      data-state={state}
      className={`shrink-0 inline-flex items-center justify-center gap-1.5 rounded-full border px-2.5 text-sm font-semibold transition-colors disabled:cursor-not-allowed ${SIZES[size]} ${LOOKS[state]} ${className}`}
    >
      {state === "working" ? (
        <Loader2 size={16} className="animate-spin" aria-hidden="true" />
      ) : recording ? (
        <Square size={14} fill="currentColor" aria-hidden="true" />
      ) : (
        <Mic size={17} aria-hidden="true" />
      )}
      {recording ? (
        <span data-testid={`${testid}-timer`}>{clock(seconds)}</span>
      ) : (
        label && <span>{state === "working" ? "Listening…" : label}</span>
      )}
      <span className="sr-only" role="status">
        {recording ? (autoSend ? "Recording. Stop talking to send, or tap to stop." : "Recording. Tap again to stop.") : state === "working" ? "Turning your words into text." : ""}
      </span>
    </button>
  );
}
