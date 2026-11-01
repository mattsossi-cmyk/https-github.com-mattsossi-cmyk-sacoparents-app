import { useState } from "react";

import { Btn } from "./Screens";

// E1 for everyone: anything else for the reviewer (optional).
export function NoteScreen({ value, onNext, onBack }) {
  const [v, setV] = useState(value || "");
  return (
    <div className="flex flex-col gap-2.5" data-testid="sjb-e1">
      <label htmlFor="sjb-e1-text" className="text-[15px] font-extrabold">Is there anything else you want the professional to know?</label>
      <textarea id="sjb-e1-text" rows={3} maxLength={1000} value={v} onChange={(e) => setV(e.target.value)} data-testid="sjb-e1-text"
        className="rounded-[10px] border border-[#D8D0EA] p-2.5 text-[15px]" placeholder="Optional" />
      <Btn primary onClick={() => onNext(v.trim())} testid="sjb-e1-next">Continue</Btn>
      <button type="button" onClick={onBack} data-testid="sjb-e1-back" className="min-h-[44px] self-start text-sm font-bold text-[#5B3FA0]">← Back</button>
    </div>
  );
}

const Pill = ({ on, children, ...rest }) => (
  <button type="button" aria-pressed={on} {...rest}
    className={`min-h-[44px] rounded-full border-[1.5px] px-3.5 text-sm font-bold ${on ? "border-[#5B3FA0] bg-[#5B3FA0] text-white" : "border-[#D8D0EA] bg-white text-[#3E2A78]"}`}>
    {children}
  </button>
);

// E2 for anyone with an Amber or Red answer: how a reviewer can reach them safely (all optional).
export function ContactScreen({ channels, value, onNext, onBack }) {
  const [c, setC] = useState(value || {});
  const set = (k, v) => setC((p) => ({ ...p, [k]: p[k] === v ? null : v }));
  return (
    <div className="flex flex-col gap-3" data-testid="sjb-e2">
      <div className="text-[15px] font-extrabold">How can the professional contact you safely?</div>
      <div className="text-xs text-[#5E5672]">All optional. Leave anything blank you&rsquo;d rather not share.</div>
      <div className="flex flex-wrap gap-2">
        {channels.map((ch) => <Pill key={ch} on={c.channel === ch} onClick={() => set("channel", ch)} data-testid={`sjb-e2-channel-${ch.split(" ")[0].toLowerCase()}`}>{ch}</Pill>)}
      </div>
      <label htmlFor="sjb-e2-times" className="text-sm font-bold">Best times to reach you</label>
      <input id="sjb-e2-times" maxLength={300} value={c.best_times || ""} onChange={(e) => setC((p) => ({ ...p, best_times: e.target.value }))}
        data-testid="sjb-e2-times" className="min-h-[44px] rounded-[10px] border border-[#D8D0EA] px-2.5 text-[15px]" />
      <div className="text-sm font-bold">Is it safe to leave a voicemail?</div>
      <div className="flex gap-2">
        <Pill on={c.voicemail === true} onClick={() => set("voicemail", true)} data-testid="sjb-e2-voicemail-yes">Yes</Pill>
        <Pill on={c.voicemail === false} onClick={() => set("voicemail", false)} data-testid="sjb-e2-voicemail-no">No</Pill>
      </div>
      <Btn primary onClick={() => onNext(c)} testid="sjb-e2-next">Finish the check</Btn>
      <button type="button" onClick={onBack} data-testid="sjb-e2-back" className="min-h-[44px] self-start text-sm font-bold text-[#5B3FA0]">← Back</button>
    </div>
  );
}
