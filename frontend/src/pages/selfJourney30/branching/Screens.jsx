const quickExit = () => window.location.replace("https://weather.com");

export const Btn = ({ primary, children, testid, ...rest }) => (
  <button type="button" data-testid={testid} {...rest}
    className={`min-h-[48px] w-full rounded-xl px-4 text-left text-[15px] font-bold ${primary ? "bg-[#5B3FA0] text-white" : "border-[1.5px] border-[#D8D0EA] bg-white text-[#3E2A78]"} disabled:opacity-40`}>
    {children}
  </button>
);

export function Gate({ onYes, onLater }) {
  return (
    <div className="flex flex-col gap-2.5" data-testid="sjb-gate">
      <div className="text-[15px] font-extrabold">Is it safe for you to answer these questions right now? Can anyone see your screen?</div>
      <Btn primary onClick={onYes} testid="sjb-gate-yes">Yes, continue</Btn>
      <Btn onClick={onLater} testid="sjb-gate-later">Not now, I&rsquo;ll come back later</Btn>
      <Btn onClick={quickExit} testid="sjb-gate-exit">Quick exit</Btn>
    </div>
  );
}

export function Later({ onReady }) {
  return (
    <div className="flex flex-col gap-2.5 text-sm text-[#4A4358]" data-testid="sjb-later">
      <div className="text-[15px] font-extrabold text-[#221C30]">That&rsquo;s okay</div>
      <div>Nothing from this check has been saved, and nothing will be sent to you by text, email or notification.</div>
      <div data-testid="sjb-later-return">To come back, open your dashboard and tap <strong>Self Journey</strong> under &ldquo;Pick your path&rdquo;. The safety check is the first step.</div>
      <Btn primary onClick={onReady} testid="sjb-later-ready">I&rsquo;m ready now</Btn>
    </div>
  );
}

export function Privacy({ onNext }) {
  return (
    <div className="flex flex-col gap-2.5 text-sm leading-relaxed text-[#4A4358]" data-testid="sjb-privacy">
      <div className="text-[15px] font-extrabold text-[#221C30]">Before you start</div>
      <p>Every question is optional, and &ldquo;Prefer not to answer&rdquo; is always fine.</p>
      <p>Only SA CoParents safety reviewers see your answers, and only if something you share needs a follow-up. The other parent never sees them, or whether you took this check.</p>
      <p>Suspected child abuse or neglect must be reported: in Texas this duty applies to everyone.</p>
      <p data-testid="sjb-privacy-copy">Your safety answers aren&rsquo;t included in &ldquo;Download my data&rdquo;. You can ask SA CoParents support for a copy at <a href="mailto:mattsossi@bsossi.com" className="font-bold text-[#5B3FA0]">mattsossi@bsossi.com</a>; we&rsquo;ll check it&rsquo;s really you first.</p>
      <Btn primary onClick={onNext} testid="sjb-privacy-next">Start the check</Btn>
    </div>
  );
}

export function Emergency({ onNext }) {
  return (
    <div className="flex flex-col gap-2 rounded-xl border border-[#F3D7A8] bg-[#FFF4E5] p-3.5 text-sm leading-relaxed text-[#5C3A00]" data-testid="sjb-emergency">
      <div className="text-[15px] font-extrabold">If you are in danger right now, call 911</div>
      <div>National Domestic Violence Hotline: <a href="tel:18007997233" className="font-bold text-[#5C3A00]">1-800-799-7233</a>, or text START to 88788.</div>
      <div>Family Violence Prevention Services (San Antonio, 24/7): <a href="tel:2107338810" className="font-bold text-[#5C3A00]">210-733-8810</a></div>
      <a href="tel:911" data-testid="sjb-emergency-call" className="flex min-h-[48px] items-center justify-center rounded-xl bg-[#B42318] font-extrabold text-white no-underline">Call 911</a>
      <Btn onClick={quickExit} testid="sjb-emergency-exit">Quick exit</Btn>
      <Btn onClick={onNext} testid="sjb-emergency-continue">Continue the check</Btn>
    </div>
  );
}

export function Question({ q, n, options, value, onPick, onBack }) {
  return (
    <div className="flex flex-col gap-2.5" data-testid={`sjb-q-${q.id}`}>
      <div className="text-xs font-bold text-[#5E5672]">Question {n}</div>
      <div className="text-[15px] font-extrabold leading-snug">{q.text}</div>
      {options.map(([v, label]) => (
        <Btn key={v} primary={value === v} aria-pressed={value === v} onClick={() => onPick(v)} testid={`sjb-q-${q.id}-${v}`}>{label}</Btn>
      ))}
      {onBack && <button type="button" onClick={onBack} data-testid="sjb-back" className="min-h-[44px] self-start text-sm font-bold text-[#5B3FA0]">← Back</button>}
    </div>
  );
}
