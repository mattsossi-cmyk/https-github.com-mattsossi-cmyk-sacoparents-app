import { Play, RotateCcw } from "lucide-react";

export const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

// Shown over the player when a parent comes back part-way through.
export function ResumePrompt({ at, onResume, onRestart, testid }) {
  return (
    <div
      data-testid={`${testid}-resume`}
      className="absolute inset-0 flex flex-col items-center justify-center gap-2.5 rounded-xl bg-[#1A1330]/75 p-4 text-center backdrop-blur-[2px]"
    >
      <p className="text-sm font-bold text-white">Welcome back. You stopped at {clock(at)}.</p>
      <div className="flex flex-wrap justify-center gap-2">
        <button
          type="button"
          onClick={onResume}
          data-testid={`${testid}-resume-button`}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-full bg-white px-4 text-xs font-bold text-[#3D1A78] transition-colors hover:bg-[#F4EFFB]"
        >
          <Play size={14} aria-hidden="true" /> Resume from {clock(at)}
        </button>
        <button
          type="button"
          onClick={onRestart}
          data-testid={`${testid}-start-over-button`}
          className="inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-white/70 px-4 text-xs font-bold text-white transition-colors hover:bg-white/10"
        >
          <RotateCcw size={14} aria-hidden="true" /> Start over
        </button>
      </div>
    </div>
  );
}
