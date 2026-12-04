import React, { useRef, useState } from "react";

import { PrivacyTag } from "../parentDashboard/ParentDashboard";

const SPARKS = [0, 60, 120, 180, 240, 300];
const SPARK_MS = 420;
const reduced = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// One "Pick your path" button: glowing drawing, and a soft sparkle on tap before the path opens.
export function PathButton({ id, title, line, tag, tint, onOpen, showTag, icon }) {
  const [spark, setSpark] = useState(false);
  const timer = useRef(null);
  const open = () => {
    if (timer.current) return;
    if (reduced()) return onOpen();
    setSpark(true);
    timer.current = setTimeout(() => {
      timer.current = null;
      setSpark(false);
      onOpen();
    }, SPARK_MS);
  };
  return (
    <button
      type="button"
      data-testid={`door-${id}`}
      onClick={open}
      className={`path-btn path-glow-${id} w-full text-left bg-white border-2 rounded-2xl p-4 flex flex-wrap items-center gap-3 ${tint}`}
    >
      <span className="path-art-wrap shrink-0">
        <span className="path-art w-[4.5rem] h-14">
          {icon ? (
            <span data-testid={`door-${id}-art`} className="flex h-full w-full items-center justify-center bg-purple-50 text-2xl text-purple-700">
              <i aria-hidden="true" className={`fa-solid ${icon}`}></i>
            </span>
          ) : (
            <img src={`/images/path-art-${id}.webp`} alt="" width={72} height={54} data-testid={`door-${id}-art`} className="w-full h-full object-cover" />
          )}
        </span>
        {spark && (
          <span className="path-sparks" aria-hidden="true" data-testid={`door-${id}-sparkle`}>
            {SPARKS.map((deg) => <i key={deg} style={{ "--a": `${deg}deg` }} />)}
          </span>
        )}
      </span>
      <div className="min-w-[8rem] flex-1">
        <div className="text-sm font-bold text-slate-900">{title}</div>
        <p className="text-[0.6875rem] text-slate-600 mt-0.5 leading-snug">{line}</p>
        {showTag && (
          <span className="pd-vars block mt-1.5" data-testid={`door-tag-${id}`}><PrivacyTag kind={tag} small /></span>
        )}
      </div>
      <i aria-hidden="true" className="ml-auto fa-solid fa-chevron-right text-slate-400"></i>
    </button>
  );
}
