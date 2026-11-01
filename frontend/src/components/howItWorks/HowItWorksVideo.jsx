export const HOW_IT_WORKS_PATH = "/how-it-works";

// The founder's tour, read aloud in Shimmer. Captions stay off until the viewer taps CC. Never autoplays.
export function HowItWorksVideo({ testid, onEnded }) {
  return (
    <video
      src="/videos/how-it-works.mp4"
      poster="/videos/how-it-works-poster.jpg"
      controls
      playsInline
      preload="metadata"
      aria-label="How SA CoParents works video"
      onEnded={onEnded}
      data-testid={testid}
      className="aspect-video w-full rounded-xl bg-[#2A1260] object-contain"
    >
      <track kind="captions" src="/videos/how-it-works.vtt" srcLang="en" label="English" />
    </video>
  );
}
