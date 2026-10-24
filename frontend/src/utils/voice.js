/**
 * voice.js — SA CoParents read-aloud voice
 *
 * Uses the voice built into the parent's phone or browser (free, nothing is
 * sent to any outside company). Picks the most natural professional woman's
 * voice the device has, at a calm pace.
 *
 *   import { speak, stopSpeaking } from '../utils/voice';
 *   speak('Welcome to your Self Journey.');
 *   stopSpeaking();
 *
 * Quick Exit must call stopSpeaking() so audio never keeps playing after exit.
 * Listen buttons use voiceFor() so the chosen voice is ready the moment they're tapped.
 */
// Best first. Names differ by device, so the list covers iPhone/Mac,
// Android/Chrome and Windows/Edge. The first one the device has is used.
const PREFERRED_VOICES = [
  // Windows / Edge natural voices
  'Microsoft Jenny Online (Natural)',
  'Microsoft Aria Online (Natural)',
  'Microsoft Michelle Online (Natural)',
  // iPhone / iPad / Mac
  'Ava (Premium)',
  'Ava (Enhanced)',
  'Samantha (Enhanced)',
  'Allison (Enhanced)',
  'Ava',
  'Samantha',
  'Allison',
  'Susan',
  // Android / Chrome
  'Google US English',
  'en-us-x-sfg-network',
  'en-us-x-tpf-network',
  'en-US-language',
  // Older Windows
  'Microsoft Zira',
  'Microsoft Zira Desktop',
];
const FEMALE_HINTS = /(female|woman|jenny|aria|michelle|ava|samantha|allison|susan|zira|victoria|karen|moira|tessa|serena|fiona)/i;
// Calm, clear, professional delivery
const RATE = 0.95; // 1 = normal speed
export const PITCH = 1.0;
let cachedVoice = null;
function supported() {
  return typeof window !== 'undefined' && 'speechSynthesis' in window;
}
function loadVoices() {
  return new Promise((resolve) => {
    if (!supported()) return resolve([]);
    const voices = window.speechSynthesis.getVoices();
    if (voices.length) return resolve(voices);
    // Some browsers load voices a moment later
    const done = () => resolve(window.speechSynthesis.getVoices());
    window.speechSynthesis.addEventListener('voiceschanged', done, { once: true });
    setTimeout(done, 1200);
  });
}
export function pickVoice(voices, lang = 'en-US') {
  const base = lang.split('-')[0].toLowerCase();
  const inLang = voices.filter((v) => (v.lang || '').toLowerCase().startsWith(base));
  for (const name of PREFERRED_VOICES) {
    const exact = inLang.find((v) => v.name === name);
    if (exact) return exact;
  }
  for (const name of PREFERRED_VOICES) {
    const close = inLang.find((v) => v.name.startsWith(name));
    if (close) return close;
  }
  // Any voice whose name suggests a woman's voice, preferring US English
  const female = inLang.filter((v) => FEMALE_HINTS.test(v.name));
  return (
    female.find((v) => v.lang === lang) ||
    female[0] ||
    inLang.find((v) => v.lang === lang) ||
    inLang[0] ||
    null
  );
}
// Same choice without waiting, so a tap can start speaking straight away (phones need that).
export function voiceFor(lang = 'en-US') {
  if (!supported()) return null;
  const base = lang.split('-')[0].toLowerCase();
  if (cachedVoice && cachedVoice.lang.toLowerCase().startsWith(base)) return cachedVoice;
  const v = pickVoice(window.speechSynthesis.getVoices(), lang);
  if (v) cachedVoice = v;
  return v;
}
// Warm up the voice list as soon as the app loads.
if (supported()) loadVoices().then((voices) => { if (!cachedVoice) cachedVoice = pickVoice(voices); });
export async function speak(text, { lang = 'en-US', onEnd } = {}) {
  if (!supported() || !text) return false;
  if (!cachedVoice || !cachedVoice.lang.toLowerCase().startsWith(lang.split('-')[0].toLowerCase())) {
    cachedVoice = pickVoice(await loadVoices(), lang);
  }
  stopSpeaking();
  const u = new SpeechSynthesisUtterance(text);
  if (cachedVoice) u.voice = cachedVoice;
  u.lang = cachedVoice ? cachedVoice.lang : lang;
  u.rate = RATE;
  u.pitch = PITCH;
  if (onEnd) {
    u.onend = onEnd;
    u.onerror = onEnd;
  }
  window.speechSynthesis.speak(u);
  return true;
}
export function stopSpeaking() {
  if (supported()) window.speechSynthesis.cancel();
}
// For testing: which voice will this device use?
export async function currentVoiceName(lang = 'en-US') {
  const v = pickVoice(await loadVoices(), lang);
  return v ? `${v.name} (${v.lang})` : 'device default';
}
