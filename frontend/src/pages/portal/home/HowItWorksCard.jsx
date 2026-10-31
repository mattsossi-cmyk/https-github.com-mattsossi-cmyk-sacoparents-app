const VIDEO = "/videos/how-it-works.mp4";

// Top of the parent home: the founder's "How it works" tour, read aloud in the Shimmer voice. Captions are off until
// the parent turns them on (CC on the player). Never autoplays.
export function HowItWorksCard() {
  return (
    <section
      aria-labelledby="pd-how-it-works-title"
      data-testid="pd-how-it-works"
      className="rounded-2xl border border-[#E2DAF0] bg-white p-4 shadow-sm"
    >
      <div className="mb-3 flex items-start justify-between gap-3">
        <div>
          <p className="text-[0.625rem] font-bold uppercase tracking-wider text-purple-700">Start here</p>
          <h2 id="pd-how-it-works-title" className="text-base font-bold text-[#3D1A78]">
            How it works
          </h2>
          <p className="mt-0.5 text-xs text-[#4B4567]">A short, spoken tour of SA CoParents.</p>
        </div>
        <span
          data-testid="pd-how-it-works-length"
          className="shrink-0 rounded-full bg-[#F4EFFB] px-2.5 py-1 text-[0.6875rem] font-semibold text-[#3D1A78]"
        >
          About 4 min
        </span>
      </div>
      <video
        src={VIDEO}
        poster="/videos/how-it-works-poster.jpg"
        controls
        playsInline
        preload="metadata"
        aria-label="How SA CoParents works video"
        data-testid="pd-how-it-works-video"
        className="aspect-video w-full rounded-xl bg-[#2A1260] object-contain"
      >
        <track kind="captions" src="/videos/how-it-works.vtt" srcLang="en" label="English" />
      </video>
      <p data-testid="pd-how-it-works-captions-hint" className="mt-2 text-[0.6875rem] text-[#4B4567]">
        Captions are available: tap CC on the player to turn them on.
      </p>
    </section>
  );
}
