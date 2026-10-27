import { useEffect, useMemo, useState } from 'react';
import Disclaimer from '../components/Disclaimer';
import { FAVOURITES_KEY, clearPrivateMarks } from '../lib/privateMarks';
/**
 * CommunicationBuilder — SA CoParents
 *
 * Four tools for calm, child-focused messages to the other parent:
 *   1. Write a message (BIFF: Brief, Informative, Friendly, Firm)
 *   2. Templates for common topics
 *   3. Check my tone
 *   4. Reply to a message I received
 *
 * PRIVACY: everything runs on the parent's own phone. No AI, no server.
 * Nothing typed here is saved, shown to anyone else, or sent anywhere.
 * Text disappears on refresh, on leaving, or with Quick Exit.
 * The parent copies the finished message and sends it themselves.
 */
const PURPLE = '#3D1A78';
const PURPLE_LIGHT = '#F4EFFB';
const RED = '#B42318';
const RED_LIGHT = '#FEF3F2';
const AMBER = '#8A5300';
const AMBER_LIGHT = '#FFF6E5';
const GREEN = '#1E6B45';
const GREEN_LIGHT = '#ECF8F1';
const GRAY = '#6B6480';
const EXIT_URL = 'https://www.google.com/search?q=weather';
// ───────────────────────────── TONE RULES (edit here) ─────────────────────────────
// Each rule: what to look for, why it can escalate, and a calmer alternative.
const TONE_RULES = [
  { re: /\byou (always|never)\b/gi, label: 'Always / never', why: 'Absolutes sound like an attack and invite an argument.', fix: 'Describe the one specific time instead.' },
  { re: /\b(your fault|because of you|thanks to you|you made me)\b/gi, label: 'Blame', why: 'Blame puts the other parent on the defensive.', fix: 'Say what happened and what you need now.' },
  { re: /\bas (usual|always)\b|\btypical\b|\bonce again\b|\bagain\?/gi, label: 'Old grievances', why: 'Bringing up the past reopens old fights.', fix: 'Stick to this one situation.' },
  { re: /\b(obviously|clearly|whatever|nice try|good luck with that|if you say so|sure you did)\b/gi, label: 'Sarcasm', why: 'Sarcasm reads as contempt in writing.', fix: 'Say it plainly, or leave it out.' },
  { re: /\b(idiot|stupid|crazy|psycho|pathetic|loser|liar|selfish|useless|deadbeat|narcissist|lazy|disgusting|joke)\b/gi, label: 'Name-calling', why: 'Insults end cooperation and can be used against you in court.', fix: 'Remove it. Describe the behavior, not the person.' },
  { re: /\b(you need to|you have to|you better|you must)\b/gi, label: 'Commands', why: 'Orders make people resist.', fix: 'Try "Could you…" or "Please let me know if…".' },
  { re: /\b(you should|if you were a (good|real))\b/gi, label: 'Lecturing', why: 'Advice about their parenting usually isn’t heard.', fix: 'Focus on the child’s needs and the plan.' },
  { re: /\b(or else|you'?ll regret|you'?ll be sorry|see you in court|i'?ll take you to court|i'?ll call my lawyer)\b/gi, label: 'Threats', why: 'Threats escalate fast, even when you mean them.', fix: 'If needed, say calmly: "I will follow the court order."' },
  { re: /\b(tell your (mom|mother|dad|father)|ask your (mom|mother|dad|father)|let your (mom|mother|dad|father) know)\b/gi, label: 'Child as messenger', why: 'Children shouldn’t carry messages between parents.', fix: 'Send it to the other parent directly.' },
  { re: /\b(i can'?t believe|how dare you|unbelievable|ridiculous|are you serious|what is wrong with you)\b/gi, label: 'Heated reaction', why: 'Emotional reactions shift focus away from the child.', fix: 'Wait a while, then write only the facts.' },
  { re: /!{2,}|\?{2,}|\?!|!\?/g, label: 'Extra punctuation', why: '"!!" or "?!" reads as shouting.', fix: 'Use one period or question mark.' },
];
const CAPS_RE = /\b[A-Z]{4,}\b/g; // shouting
const CAPS_OK = new Set(['BIFF', 'ASAP', 'FYI', 'PTA', 'IEP', 'TEXT', 'START']);
const BRIEF_WORDS = 100;
// Words in a RECEIVED message that suggest danger → show the safety box
const THREAT_RE = /\b(kill|hurt|harm|beat|shoot|stab)\s+(you|u|yourself)\b|\byou('| wi)ll (regret|pay|be sorry)\b|\bnever see (the kids|them|your (kids|children|son|daughter))\b|\bwatch your back\b|\bi know where you\b|\b(gun|knife|weapon)\b/i;
// ───────────────────────────── TEMPLATES (edit here) ─────────────────────────────
// Words in [square brackets] become fill-in boxes.
const TEMPLATES = [
  { cat: 'Schedule', title: 'Request a schedule change', text: 'Hi, I’d like to ask about a change to the schedule. Could [child] stay with me on [day/date] instead of [usual day]? In return, I can offer [trade]. Please let me know by [date] if that works. Thank you.' },
  { cat: 'Schedule', title: 'Holiday plan', text: 'Hi, I’m planning for [holiday]. Under our schedule, [child] is with [parent] from [start] to [end]. I plan to [brief plan]. Please let me know by [date] if you see it differently.' },
  { cat: 'Pickups', title: 'Pickup / drop-off time', text: 'Hi, confirming pickup for [child] on [day] at [time] at [place]. Please let me know if anything changes.' },
  { cat: 'Pickups', title: 'Running late', text: 'Hi, I’m running about [minutes] minutes late for the [pickup/drop-off] today. I’ll be there by [time]. Sorry for the change.' },
  { cat: 'Health', title: 'Medical appointment', text: 'Hi, [child] has a [type] appointment on [date] at [time]. [Brief result or reason, if any]. You’re welcome to attend or call the office for details.' },
  { cat: 'Health', title: 'Child is sick', text: 'Hi, [child] is feeling sick with [symptoms]. I’ve [given/done]. I’ll update you by [time]. Their medicine will go with them at the exchange.' },
  { cat: 'School', title: 'School event or update', text: 'Hi, sharing a school update: [event/update] on [date] at [time]. [Anything needed from parents]. I’ll be there and you’re welcome too.' },
  { cat: 'School', title: 'Homework or grades', text: 'Hi, I noticed [child] is [brief fact, e.g. missing two math assignments]. I’m helping with it on my time by [plan]. Would you be open to doing the same on your time?' },
  { cat: 'Expenses', title: 'Share a cost', text: 'Hi, [child]’s [item/activity] cost $[amount] (receipt attached). Under our agreement, your share is $[share]. Please send it by [date] through [method]. Thank you.' },
  { cat: 'Activities', title: 'New activity', text: 'Hi, [child] is interested in [activity]. It meets [days/times] and costs about $[amount]. Would you be open to it? Please let me know by [date].' },
];
// BIFF building blocks
const OPENERS = [
  'Hi,',
  'Thanks for letting me know.',
  'Thanks for your message.',
  'I understand this matters to you.',
  'I hope your week is going well.',
];
const CLOSERS = [
  'Please let me know by [date].',
  'Unless I hear otherwise, I’ll plan on this.',
  'Thank you.',
  'Thanks for working on this with me.',
];
// Ends a sentence with punctuation so joined parts read naturally.
const sentence = (s) => {
  const t = s.trim();
  return !t || /[.!?…:]$/.test(t) ? t : `${t}.`;
};
const fillCloser = (closer, by) => {
  const date = by.trim().replace(/[.!?]+$/, '');
  return date ? closer.replace('[date]', date) : closer.replace(' by [date]', '');
};
const REPLY_OPENERS = [
  'Thanks for your message.',
  'Thanks for letting me know about this.',
  'I understand you’re concerned about this.',
  'I hear that you’re frustrated.',
];
// ───────────────────────────── HELPERS ─────────────────────────────
export function checkTone(text) {
  const flags = [];
  if (!text || !text.trim()) return { flags, words: 0, level: 'empty' };
  TONE_RULES.forEach((r) => {
    const found = text.match(r.re);
    if (found) flags.push({ label: r.label, why: r.why, fix: r.fix, found: [...new Set(found.map((f) => f.trim()))] });
  });
  const caps = (text.match(CAPS_RE) || []).filter((w) => !CAPS_OK.has(w));
  if (caps.length) flags.push({ label: 'ALL CAPS', why: 'Capital letters read as shouting.', fix: 'Use normal capitals.', found: [...new Set(caps)] });
  const words = text.trim().split(/\s+/).length;
  if (words > BRIEF_WORDS) flags.push({ label: 'Long message', why: `${words} words. Long messages give more to argue with.`, fix: `Aim for under ${BRIEF_WORDS} words: one topic, facts only.`, found: [] });
  const serious = flags.filter((f) => ['Name-calling', 'Threats', 'Blame', 'Sarcasm'].includes(f.label)).length;
  const level = flags.length === 0 ? 'calm' : serious > 0 || flags.length >= 3 ? 'escalate' : 'warm';
  return { flags, words, level };
}
export function findQuestions(text) {
  return (text || '')
    .replace(/\s+/g, ' ')
    .split(/(?<=[.!?])\s+/)
    .map((s) => s.trim())
    .filter((s) => /\?$/.test(s) && s.length > 3)
    .map((s) => s.replace(/\?{2,}|\?!|!\?/g, '?'));
}
export function findDates(text) {
  const re = /\b(mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(today|tomorrow|tonight|this weekend|next week)\b|\b\d{1,2}(:\d{2})?\s?(am|pm)\b|\b\d{1,2}\/\d{1,2}(\/\d{2,4})?\b|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}\b/gi;
  return [...new Set((text || '').match(re) || [])];
}
function placeholders(text) {
  return [...new Set((text.match(/\[[^\]]+\]/g) || []).map((p) => p.slice(1, -1)))];
}
function fillTemplate(text, values) {
  return text.replace(/\[([^\]]+)\]/g, (m, key) => (values[key] && values[key].trim() ? values[key].trim() : m));
}
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/(^-|-$)/g, '');
function quickExit() {
  clearPrivateMarks();
  try { window.speechSynthesis?.cancel(); } catch {}
  window.location.replace(EXIT_URL);
}
// ───────────────────────────── PAGE ─────────────────────────────
const TABS = [
  { id: 'write', label: 'Write', long: 'Write a message' },
  { id: 'templates', label: 'Templates', long: 'Templates' },
  { id: 'tone', label: 'Tone check', long: 'Check my tone' },
  { id: 'reply', label: 'Reply', long: 'Reply to a message' },
];
export default function CommunicationBuilder() {
  const [tab, setTab] = useState('write');
  const [draft, setDraft] = useState(''); // final message in "Write"
  useEffect(() => {
    let last = 0;
    const onKey = (e) => {
      if (e.key !== 'Escape') return;
      const now = Date.now();
      if (now - last < 800) quickExit();
      last = now;
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  const useTemplate = (text) => {
    setDraft(text);
    setTab('write');
    window.scrollTo(0, 0);
  };
  return (
    <div style={st.page} data-testid="cbx-page">
      <header style={st.header}>
        <span style={st.brand}>SA CoParent Communication Builder</span>
        <button type="button" onClick={quickExit} style={st.exitBtn} aria-label="Quick exit: leave this site now" data-testid="cbx-quick-exit">
          Quick Exit ✕
        </button>
      </header>
      <div style={st.helpBar} role="note" data-testid="cbx-help-bar">
        In danger? <a href="tel:911" style={st.helpLink}>Call 911</a> · DV{' '}
        <a href="tel:18007997233" style={st.helpLink}>1-800-799-7233</a> · Text START to 88788 ·{' '}
        <a href="tel:988" style={st.helpLink}>988 Suicide &amp; Crisis Lifeline</a>
      </div>
      <main style={st.main}>
        <h1 style={st.h1} data-testid="cbx-title">Communication Builder</h1>
        <p style={st.lead}>Write calm, child-focused messages: Brief, Informative, Friendly and Firm.</p>
        <div style={st.privacy} data-testid="cbx-privacy">
          <strong>🔒 Private on your phone.</strong> Nothing you type here is saved, shown to anyone, or
          sent anywhere. When you're done, tap <em>Copy</em> and send it yourself. Refreshing clears everything.
        </div>
        <nav style={st.tabs} role="tablist" aria-label="Communication tools">
          {TABS.map((t) => (
            <button
              key={t.id}
              type="button"
              role="tab"
              aria-selected={tab === t.id}
              onClick={() => setTab(t.id)}
              style={{ ...st.tab, ...(tab === t.id ? st.tabOn : null) }}
              data-testid={`cbx-tab-${t.id}`}
            >
              {t.label}
            </button>
          ))}
        </nav>
        {tab === 'write' && <WriteTool draft={draft} setDraft={setDraft} />}
        {tab === 'templates' && <TemplatesTool onUse={useTemplate} />}
        {tab === 'tone' && <ToneTool />}
        {tab === 'reply' && <ReplyTool />}
      </main>
      <footer style={st.footer}>
        <Disclaimer />
      </footer>
    </div>
  );
}
// ───────────────────────────── 1. WRITE (BIFF) ─────────────────────────────
function WriteTool({ draft, setDraft }) {
  const [opener, setOpener] = useState(OPENERS[0]);
  const [topic, setTopic] = useState('');
  const [facts, setFacts] = useState('');
  const [ask, setAsk] = useState('');
  const [closer, setCloser] = useState(CLOSERS[0]);
  const [by, setBy] = useState('');
  const build = () => {
    const parts = [
      opener,
      [sentence(topic), sentence(facts)].filter(Boolean).join(' '),
      ask.trim() && (/[?.!]$/.test(ask.trim()) ? ask.trim() : `${ask.trim()}?`),
      fillCloser(closer, by),
    ].filter(Boolean);
    setDraft(parts.join('\n\n'));
  };
  return (
    <div data-testid="cbx-write">
      <Step n="1" title="Friendly opening" hint="Start polite, even if you don't feel it.">
        <Chips options={OPENERS} value={opener} onChange={setOpener} testid="cbx-opener" />
      </Step>
      <Step n="2" title="Brief: what is this about?" hint="One topic per message.">
        <input
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="e.g. I’m writing about pickup this Friday."
          style={st.input}
          data-testid="cbx-topic"
        />
      </Step>
      <Step n="3" title="Informative: just the facts" hint="Who, what, when, where. No opinions or history.">
        <textarea
          value={facts}
          onChange={(e) => setFacts(e.target.value)}
          placeholder="e.g. Soccer ends at 6:30, so I can pick up at the field at 6:45 instead of 6:00."
          rows={3}
          style={st.textarea}
          data-testid="cbx-facts"
        />
      </Step>
      <Step n="4" title="Firm: what do you need?" hint="A clear yes/no question or the next step.">
        <input
          value={ask}
          onChange={(e) => setAsk(e.target.value)}
          placeholder="e.g. Does 6:45 at the field work for you?"
          style={st.input}
          data-testid="cbx-ask"
        />
        <div style={{ marginTop: 10 }}>
          <Chips options={CLOSERS} value={closer} onChange={setCloser} testid="cbx-closer" />
        </div>
        {closer.includes('[date]') && (
          <input
            value={by}
            onChange={(e) => setBy(e.target.value)}
            placeholder="Respond by… e.g. Thursday at noon"
            style={{ ...st.input, marginTop: 8 }}
            data-testid="cbx-by"
          />
        )}
      </Step>
      <button type="button" onClick={build} style={st.primaryBtn} data-testid="cbx-build">
        Build my message ↓
      </button>
      <MessageBox
        title="Your message"
        value={draft}
        onChange={setDraft}
        placeholder="Build your message above, pick a template, or type here."
        testid="cbx-message"
      />
    </div>
  );
}
// ───────────────────────────── 2. TEMPLATES ─────────────────────────────
const FAV_CAT = '★ Favourites';
function readFavs() {
  try {
    const saved = JSON.parse(localStorage.getItem(FAVOURITES_KEY));
    return Array.isArray(saved) ? saved.filter((t) => TEMPLATES.some((x) => x.title === t)) : [];
  } catch {
    return [];
  }
}
function TemplatesTool({ onUse }) {
  const [favs, setFavs] = useState(readFavs);
  const cats = [...(favs.length ? [FAV_CAT] : []), ...new Set(TEMPLATES.map((t) => t.cat))];
  const [cat, setCat] = useState(cats[0]);
  const [open, setOpen] = useState(null);
  const [values, setValues] = useState({});
  useEffect(() => {
    try {
      if (favs.length) localStorage.setItem(FAVOURITES_KEY, JSON.stringify(favs));
      else localStorage.removeItem(FAVOURITES_KEY);
    } catch {}
    if (!favs.length && cat === FAV_CAT) setCat(TEMPLATES[0].cat);
  }, [favs, cat]);
  const toggleFav = (title) => {
    if (cat === FAV_CAT && favs.includes(title)) setOpen(null);
    setFavs((f) => (f.includes(title) ? f.filter((t) => t !== title) : [...f, title]));
  };
  const inCat = (t) => (cat === FAV_CAT ? favs.includes(t.title) : t.cat === cat);
  const tpl = open !== null ? TEMPLATES[open] : null;
  const filled = tpl ? fillTemplate(tpl.text, values) : '';
  return (
    <div data-testid="cbx-templates">
      <div style={st.catRow}>
        {cats.map((c) => (
          <button
            key={c}
            type="button"
            onClick={() => { setCat(c); setOpen(null); setValues({}); }}
            style={{ ...st.chip, ...(cat === c ? st.chipOn : null) }}
            data-testid={c === FAV_CAT ? 'cbx-cat-favourites' : `cbx-cat-${slug(c)}`}
          >
            {c}
          </button>
        ))}
      </div>
      <p style={st.note} data-testid="cbx-fav-note">
        Tap ☆ to keep a template in Favourites. Stars stay on this phone only, and Quick Exit clears them.
      </p>
      {TEMPLATES.map((t, i) =>
        !inCat(t) ? null : (
          <div key={t.title} style={st.card} data-testid={`cbx-template-card-${slug(t.title)}`}>
            <div style={{ display: 'flex', alignItems: 'stretch' }}>
              <button
                type="button"
                onClick={() => { setOpen(open === i ? null : i); setValues({}); }}
                style={{ ...st.cardHead, flex: 1, minWidth: 0 }}
                aria-expanded={open === i}
                data-testid={`cbx-template-${slug(t.title)}`}
              >
                <span>{t.title}</span>
                <span aria-hidden="true">{open === i ? '−' : '+'}</span>
              </button>
              <button
                type="button"
                onClick={() => toggleFav(t.title)}
                aria-pressed={favs.includes(t.title)}
                aria-label={favs.includes(t.title) ? `Remove ${t.title} from favourites` : `Add ${t.title} to favourites`}
                style={{ ...st.starBtn, ...(favs.includes(t.title) ? st.starOn : null) }}
                data-testid={`cbx-fav-${slug(t.title)}`}
              >
                {favs.includes(t.title) ? '★' : '☆'}
              </button>
            </div>
            {open === i && (
              <div style={{ padding: '0 14px 14px' }}>
                <p style={st.note}>Fill in the blanks. Keep details general: no addresses or school names.</p>
                {placeholders(t.text).map((p) => (
                  <label key={p} style={st.fieldLabel}>
                    {p}
                    <input
                      value={values[p] || ''}
                      onChange={(e) => setValues((v) => ({ ...v, [p]: e.target.value }))}
                      style={st.input}
                      data-testid={`cbx-blank-${slug(p)}`}
                    />
                  </label>
                ))}
                <div style={st.preview} data-testid="cbx-template-preview">{filled}</div>
                <button type="button" onClick={() => onUse(filled)} style={st.primaryBtn} data-testid="cbx-template-use">
                  Use this message →
                </button>
              </div>
            )}
          </div>
        )
      )}
    </div>
  );
}
// ───────────────────────────── 3. TONE CHECK ─────────────────────────────
function ToneTool() {
  const [text, setText] = useState('');
  return (
    <MessageBox
      title="Paste or type a message to check"
      value={text}
      onChange={setText}
      placeholder="Paste a message you wrote before sending it."
      testid="cbx-tone"
    />
  );
}
// ───────────────────────────── 4. REPLY ─────────────────────────────
function ReplyTool() {
  const [received, setReceived] = useState('');
  const [answers, setAnswers] = useState({});
  const [extra, setExtra] = useState('');
  const [opener, setOpener] = useState(REPLY_OPENERS[0]);
  const [closer, setCloser] = useState(CLOSERS[1]);
  const [by, setBy] = useState('');
  const [reply, setReply] = useState('');
  const questions = useMemo(() => findQuestions(received), [received]);
  const dates = useMemo(() => findDates(received), [received]);
  const heat = useMemo(() => checkTone(received), [received]);
  const danger = THREAT_RE.test(received);
  const build = () => {
    const facts = [...questions.map((q, i) => sentence(answers[i] || '')), sentence(extra)].filter(Boolean).join(' ');
    setReply(
      [opener, facts, fillCloser(closer, by)].filter(Boolean).join('\n\n')
    );
  };
  return (
    <div data-testid="cbx-reply">
      <Step n="1" title="Paste the message you received" hint="It stays on your phone. Nothing is sent anywhere.">
        <textarea
          value={received}
          onChange={(e) => setReceived(e.target.value)}
          rows={5}
          placeholder="Paste their message here."
          style={st.textarea}
          data-testid="cbx-received"
        />
      </Step>
      {danger && (
        <div style={st.dangerBox} role="alert" data-testid="cbx-danger">
          <strong>This message may include a threat.</strong> You don't have to reply. Save a screenshot,
          and talk with an advocate or your attorney before responding. If you're in danger,{' '}
          <a href="tel:911" style={st.dangerLink}>call 911</a>. National DV Hotline:{' '}
          <a href="tel:18007997233" style={st.dangerLink}>1-800-799-7233</a> or text START to 88788.
        </div>
      )}
      {received.trim() && (
        <>
          <Step n="2" title="Does it need a reply?" hint="Only answer what's needed for the children.">
            {questions.length === 0 && dates.length === 0 ? (
              <p style={{ margin: 0 }} data-testid="cbx-no-questions">
                No direct questions or dates found. If it's just venting or criticism, you may not need to
                reply at all, or a short “Thanks for letting me know” is enough.
              </p>
            ) : (
              <>
                {dates.length > 0 && (
                  <p style={{ margin: '0 0 8px' }} data-testid="cbx-dates">
                    <strong>Dates/times mentioned:</strong> {dates.join(', ')}
                  </p>
                )}
                {questions.length > 0 && <p style={{ margin: '0 0 8px' }}><strong>Questions to answer:</strong></p>}
                {questions.map((q, i) => (
                  <label key={q + i} style={st.fieldLabel}>
                    <span style={st.quote}>“{q}”</span>
                    <input
                      value={answers[i] || ''}
                      onChange={(e) => setAnswers((a) => ({ ...a, [i]: e.target.value }))}
                      placeholder="Your short, factual answer (or leave blank)"
                      style={st.input}
                      data-testid={`cbx-answer-${i}`}
                    />
                  </label>
                ))}
              </>
            )}
          </Step>
          {heat.flags.length > 0 && (
            <Step n="3" title="What to leave alone" hint="You don't have to respond to these parts.">
              <ul style={st.list} data-testid="cbx-leave-alone">
                {heat.flags
                  .filter((f) => f.found.length)
                  .map((f) => (
                    <li key={f.label}>
                      <strong>{f.label}:</strong> {f.found.map((w) => `“${w}”`).join(', ')}
                    </li>
                  ))}
              </ul>
              <p style={{ ...st.note, margin: '6px 0 0' }}>
                Defending yourself or correcting every point usually keeps the argument going.
              </p>
            </Step>
          )}
          <Step n={heat.flags.length ? '4' : '3'} title="Build your reply" hint="Friendly, facts only, then a clear next step.">
            <Chips options={REPLY_OPENERS} value={opener} onChange={setOpener} testid="cbx-reply-opener" />
            <textarea
              value={extra}
              onChange={(e) => setExtra(e.target.value)}
              rows={2}
              placeholder="Anything else that's needed (optional, facts only)"
              style={{ ...st.textarea, marginTop: 10 }}
              data-testid="cbx-reply-extra"
            />
            <div style={{ marginTop: 10 }}>
              <Chips options={CLOSERS} value={closer} onChange={setCloser} testid="cbx-reply-closer" />
            </div>
            {closer.includes('[date]') && (
              <input
                value={by}
                onChange={(e) => setBy(e.target.value)}
                placeholder="Respond by…"
                style={{ ...st.input, marginTop: 8 }}
                data-testid="cbx-reply-by"
              />
            )}
            <button type="button" onClick={build} style={{ ...st.primaryBtn, marginTop: 12 }} data-testid="cbx-reply-build">
              Build my reply ↓
            </button>
          </Step>
          <MessageBox title="Your reply" value={reply} onChange={setReply} placeholder="Your reply will appear here." testid="cbx-reply-message" />
        </>
      )}
    </div>
  );
}
// ───────────────────────────── SHARED PIECES ─────────────────────────────
function Step({ n, title, hint, children }) {
  return (
    <section style={st.step}>
      <h2 style={st.h2}>
        <span style={st.stepNum}>{n}</span> {title}
      </h2>
      {hint && <p style={st.hint}>{hint}</p>}
      {children}
    </section>
  );
}
function Chips({ options, value, onChange, testid }) {
  return (
    <div style={st.chipRow}>
      {options.map((o, i) => (
        <button
          key={o}
          type="button"
          onClick={() => onChange(o)}
          aria-pressed={value === o}
          style={{ ...st.chip, ...(value === o ? st.chipOn : null) }}
          data-testid={`${testid}-${i}`}
        >
          {o}
        </button>
      ))}
    </div>
  );
}
function MessageBox({ title, value, onChange, placeholder, testid }) {
  const [copied, setCopied] = useState(false);
  const tone = useMemo(() => checkTone(value), [value]);
  const hasBlanks = /\[[^\]]+\]/.test(value);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      const ta = document.createElement('textarea');
      ta.value = value;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <section style={{ ...st.step, borderColor: PURPLE }} data-testid={testid}>
      <h2 style={st.h2}>{title}</h2>
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        rows={7}
        placeholder={placeholder}
        style={st.textarea}
        aria-label={title}
        data-testid={`${testid}-text`}
      />
      {value.trim() && <ToneResult tone={tone} testid={`${testid}-tone`} />}
      {hasBlanks && <p style={{ ...st.note, color: AMBER }} data-testid={`${testid}-blanks`}>Fill in the parts in [brackets] before sending.</p>}
      <div style={st.btnRow}>
        <button type="button" onClick={copy} disabled={!value.trim()} style={{ ...st.primaryBtn, flex: 2, margin: 0, ...(value.trim() ? null : st.disabled) }} data-testid={`${testid}-copy`}>
          {copied ? '✓ Copied' : 'Copy message'}
        </button>
        <button type="button" onClick={() => onChange('')} disabled={!value} style={{ ...st.secondaryBtn, flex: 1, ...(value ? null : st.disabled) }} data-testid={`${testid}-clear`}>
          Clear
        </button>
      </div>
    </section>
  );
}
function ToneResult({ tone, testid }) {
  const look = {
    calm: { bg: GREEN_LIGHT, fg: GREEN, text: '✓ Calm and clear', sub: `${tone.words} words. Looks good to send.` },
    warm: { bg: AMBER_LIGHT, fg: AMBER, text: '⚠ A little heated', sub: 'A few words may land badly. See below.' },
    escalate: { bg: RED_LIGHT, fg: RED, text: '✋ Likely to escalate', sub: 'Consider waiting, then rewriting with facts only.' },
  }[tone.level];
  if (!look) return null;
  return (
    <div style={{ background: look.bg, borderRadius: 10, padding: 12, marginTop: 10 }} aria-live="polite" data-testid={testid} data-level={tone.level}>
      <strong style={{ color: look.fg }}>{look.text}</strong>
      <div style={{ fontSize: 14 }}>{look.sub}</div>
      {tone.flags.length > 0 && (
        <ul style={{ ...st.list, marginTop: 8 }}>
          {tone.flags.map((f) => (
            <li key={f.label} style={{ marginBottom: 6 }}>
              <strong>{f.label}</strong>
              {f.found.length > 0 && <> ({f.found.map((w) => `“${w}”`).join(', ')})</>}: {f.why}{' '}
              <em>Try: {f.fix}</em>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
// ───────────────────────────── STYLES ─────────────────────────────
const st = {
  page: { minHeight: '100vh', background: '#FFFFFF', color: '#1F1A2E', fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif', lineHeight: 1.55 },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, padding: '10px 16px', background: PURPLE, position: 'sticky', top: 0, zIndex: 10 },
  brand: { color: '#FFFFFF', fontWeight: 700, fontSize: 16 },
  exitBtn: { background: RED, color: '#FFFFFF', border: 'none', borderRadius: 8, padding: '10px 14px', fontWeight: 700, fontSize: 15, cursor: 'pointer', minHeight: 44, flexShrink: 0 },
  helpBar: { background: RED_LIGHT, color: RED, fontSize: 13, padding: '6px 16px', textAlign: 'center' },
  helpLink: { color: RED, fontWeight: 700 },
  main: { maxWidth: 680, margin: '0 auto', padding: '20px 16px 40px' },
  h1: { color: PURPLE, fontSize: 28, lineHeight: 1.25, margin: '0 0 6px' },
  h2: { color: PURPLE, fontSize: 18, margin: '0 0 4px', display: 'flex', alignItems: 'center', gap: 8 },
  lead: { fontSize: 17, margin: '0 0 12px' },
  privacy: { background: PURPLE_LIGHT, borderRadius: 12, padding: 12, fontSize: 14, marginBottom: 16 },
  tabs: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6, marginBottom: 16 },
  tab: { minHeight: 44, borderRadius: 10, borderWidth: 2, borderStyle: 'solid', borderColor: '#E2DAF0', background: '#FFFFFF', color: PURPLE, fontWeight: 600, fontSize: 14, cursor: 'pointer', padding: '6px 4px' },
  tabOn: { background: PURPLE, color: '#FFFFFF', borderColor: PURPLE },
  step: { borderWidth: 2, borderStyle: 'solid', borderColor: '#EEE9F6', borderRadius: 12, padding: 14, marginBottom: 12 },
  stepNum: { display: 'inline-flex', alignItems: 'center', justifyContent: 'center', width: 26, height: 26, borderRadius: 99, background: PURPLE, color: '#FFFFFF', fontSize: 14, flexShrink: 0 },
  hint: { fontSize: 14, color: GRAY, margin: '0 0 10px' },
  note: { fontSize: 14, color: GRAY, margin: '0 0 10px' },
  input: { width: '100%', boxSizing: 'border-box', minHeight: 44, borderRadius: 8, border: '2px solid #D9D2E9', padding: '10px 12px', fontSize: 16, fontFamily: 'inherit', color: '#1F1A2E', background: '#FFFFFF' },
  textarea: { width: '100%', boxSizing: 'border-box', borderRadius: 8, border: '2px solid #D9D2E9', padding: '10px 12px', fontSize: 16, fontFamily: 'inherit', color: '#1F1A2E', background: '#FFFFFF', resize: 'vertical' },
  fieldLabel: { display: 'block', fontSize: 14, fontWeight: 600, marginBottom: 10 },
  quote: { display: 'block', fontWeight: 400, fontStyle: 'italic', marginBottom: 4 },
  chipRow: { display: 'flex', flexWrap: 'wrap', gap: 8 },
  catRow: { display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 12 },
  chip: { minHeight: 40, borderRadius: 99, borderWidth: 2, borderStyle: 'solid', borderColor: '#D9D2E9', background: '#FFFFFF', color: '#1F1A2E', fontSize: 14, padding: '6px 14px', cursor: 'pointer', textAlign: 'left' },
  chipOn: { borderColor: PURPLE, background: PURPLE_LIGHT, color: PURPLE, fontWeight: 700 },
  primaryBtn: { display: 'block', width: '100%', background: PURPLE, color: '#FFFFFF', border: 'none', borderRadius: 10, padding: '13px 16px', fontSize: 16, fontWeight: 700, cursor: 'pointer', minHeight: 48, margin: '4px 0 14px' },
  secondaryBtn: { background: '#FFFFFF', color: PURPLE, border: `2px solid ${PURPLE}`, borderRadius: 10, padding: '10px 14px', fontSize: 16, fontWeight: 700, cursor: 'pointer', minHeight: 48 },
  disabled: { opacity: 0.45, cursor: 'not-allowed' },
  btnRow: { display: 'flex', gap: 10, marginTop: 12 },
  card: { border: '2px solid #E2DAF0', borderRadius: 12, marginBottom: 10, overflow: 'hidden' },
  cardHead: { width: '100%', display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, background: '#FFFFFF', border: 'none', padding: 14, fontSize: 16, fontWeight: 700, color: PURPLE, cursor: 'pointer', textAlign: 'left', minHeight: 48 },
  starBtn: { minWidth: 52, border: 'none', borderLeft: '2px solid #E2DAF0', background: '#FFFFFF', color: '#8A8199', fontSize: 24, lineHeight: 1, cursor: 'pointer', transition: 'color .15s ease, background-color .15s ease' },
  starOn: { color: '#C98A00', background: '#FFF8E6' },
  preview: { background: PURPLE_LIGHT, borderRadius: 10, padding: 12, margin: '6px 0 12px', whiteSpace: 'pre-wrap' },
  list: { paddingLeft: 20, margin: 0, fontSize: 14 },
  dangerBox: { background: RED_LIGHT, border: `2px solid ${RED}`, borderRadius: 12, padding: 14, marginBottom: 12, color: '#1F1A2E' },
  dangerLink: { color: RED, fontWeight: 700 },
  footer: { borderTop: '1px solid #EEE9F6', padding: 16, fontSize: 14, color: GRAY, textAlign: 'center' },
  footerLink: { color: PURPLE },
};
