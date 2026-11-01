import { useState } from "react";
import { Download } from "lucide-react";
import { PostCopyPanel } from "@/components/PostCopyPanel";

// Keep in sync with COLOURS / FORMATS in memory/scripts/make_social_cuts.py (pre-rendered files).
export const CAPTION_COLOURS = [
  { id: "white", label: "White", hex: "#FFFFFF" },
  { id: "teal", label: "Teal", hex: "#5FE0D6" },
  { id: "gold", label: "Gold", hex: "#F7C94C" },
];
const SIZES = [{ id: "standard", label: "Standard" }, { id: "large", label: "Large" }];
const FORMATS = {
  square: { id: "square", label: "Square 1:1", use: "Instagram & LinkedIn feed", dims: "1080×1080", ratio: "aspect-square", w: 300, vidTop: "21.9%", capTop: "79.8%", capH: "17.4%", font: { standard: 0.0287, large: 0.0343 }, titleTop: "5.5%", titleSize: 0.048 },
  vertical: { id: "vertical", label: "Vertical 9:16", use: "Reels, Stories, TikTok", dims: "1080×1920", ratio: "aspect-[9/16]", w: 220, vidTop: "29.2%", capTop: "64%", capH: "19.3%", font: { standard: 0.0219, large: 0.026 }, titleTop: "15.5%", titleSize: 0.061, url: true },
  facebook: { id: "facebook", label: "Facebook 4:5", use: "Facebook & Instagram feed", dims: "1080×1350", ratio: "aspect-[4/5]", w: 260, vidTop: "22.2%", capTop: "68.9%", capH: "22.2%", font: { standard: 0.0333, large: 0.0389 }, titleTop: "8.1%", titleSize: 0.052, url: true, urlTop: "93%" },
  landscape: { id: "landscape", label: "Landscape 16:9", use: "LinkedIn, YouTube, website", dims: "1920×1080", ratio: "aspect-video", w: 320, vidTop: "0", capTop: "81.5%", capH: "15.7%", font: { standard: 0.024, large: 0.028 }, plate: true },
};
const SAMPLE = "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.";

const Chip = ({ active, onClick, children, testId }) => (
  <button type="button" onClick={onClick} aria-pressed={active} data-testid={testId}
    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${active ? "border-brand-purple bg-brand-purple text-white" : "border-border bg-white text-muted-foreground hover:bg-secondary"}`}>{children}</button>
);

const Preview = ({ f, fmt, colour, size, testId }) => {
  const w = f.w;
  return (
    <div className={`relative overflow-hidden rounded-md ${f.plate ? "bg-black" : "bg-[#5B2A86]"} ${f.ratio}`} style={{ width: w }} data-testid={testId}>
      {f.titleTop && <div className="absolute inset-x-0 text-center text-white font-bold" style={{ top: f.titleTop, fontSize: w * f.titleSize }}>SA CoParents <span className="text-[#25A19A]">Align</span></div>}
      <img src="/align-overview-poster.jpg" alt="" className="absolute inset-x-0 w-full" style={{ top: f.vidTop }} />
      <p className={`absolute inset-x-0 mx-[4%] text-center font-bold leading-tight flex items-center justify-center ${f.plate ? "rounded bg-black/60 px-2" : ""}`} style={{ top: f.capTop, height: f.capH, color: colour, fontSize: w * f.font[size] }} data-testid={`${testId}-caption`}>{SAMPLE}</p>
      {f.url && <div className="absolute inset-x-0 text-center font-bold text-[#25A19A]" style={{ top: f.urlTop || "90%", fontSize: w * 0.04 }}>sacoparentsalign.com</div>}
    </div>
  );
};

export const SocialCutPicker = ({
  video = "overview",
  title = "Social media cuts",
  blurb = "Same narration and cover card, captions burned in so the message lands with the sound off. Pick a shape and a caption style, then download.",
  formats = ["square", "facebook", "vertical"],
  styled = true,
  length = "1:55",
  file = (fmt, colour, size) => `/align-overview-${fmt}-${colour}-${size}.mp4`,
  testIdPrefix = "social-cut",
}) => {
  const [fmt, setFmt] = useState(formats[0]);
  const [colour, setColour] = useState("white");
  const [size, setSize] = useState("standard");
  const f = FORMATS[fmt];
  const c = CAPTION_COLOURS.find((x) => x.id === colour);
  const href = file(fmt, colour, size);
  const label = styled ? `${f.label} · ${c.label}, ${size} captions` : f.label;
  return (
    <section className="mt-8 rounded-lg border border-border bg-white p-5" data-testid={`${testIdPrefix}-picker`}>
      <h2 className="text-base md:text-lg font-semibold text-[#1F2A44]">{title}</h2>
      <p className="mt-1 text-sm text-muted-foreground">{blurb}</p>
      <div className="mt-4 grid gap-6 md:grid-cols-[auto_minmax(0,1fr)] items-start">
        <Preview f={f} fmt={fmt} colour={c.hex} size={size} testId={`${testIdPrefix}-preview`} />
        <div className="space-y-4 text-sm">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Shape</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid={`${testIdPrefix}-format`}>
              {formats.map((id) => <Chip key={id} active={fmt === id} onClick={() => setFmt(id)} testId={`${testIdPrefix}-format-${id}`}>{FORMATS[id].label} <span className="opacity-70">· {FORMATS[id].use}</span></Chip>)}
            </div>
          </div>
          {styled && (
            <>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Caption colour</p>
                <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid={`${testIdPrefix}-colour`}>
                  {CAPTION_COLOURS.map((x) => <Chip key={x.id} active={colour === x.id} onClick={() => setColour(x.id)} testId={`${testIdPrefix}-colour-${x.id}`}><span className="inline-block h-2.5 w-2.5 rounded-full border border-black/10 mr-1 align-middle" style={{ background: x.hex }} />{x.label}</Chip>)}
                </div>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Caption size</p>
                <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid={`${testIdPrefix}-size`}>
                  {SIZES.map((x) => <Chip key={x.id} active={size === x.id} onClick={() => setSize(x.id)} testId={`${testIdPrefix}-size-${x.id}`}>{x.label}</Chip>)}
                </div>
              </div>
            </>
          )}
          <a href={href} download={`SA-CoParents-Align-${video === "teaser" ? "Teaser" : "Overview"}-${f.label.split(" ")[0]}${styled ? `-${c.label}-${size}` : ""}.mp4`} className="inline-flex items-center gap-2 rounded-md bg-brand-purple px-4 h-10 text-sm font-semibold text-white hover:bg-[#4a2270]" data-testid={`${testIdPrefix}-download-link`}>
            <Download className="h-4 w-4" /> Download {label}
          </a>
          <p className="text-xs text-muted-foreground" data-testid={`${testIdPrefix}-meta`}>MP4 · {f.dims} · {length} · about 4 MB{styled ? ". Landscape 16:9 (toggleable captions) is available above." : ". White captions burned in."}</p>
        </div>
      </div>
      <PostCopyPanel video={video} testIdPrefix={`${testIdPrefix}-post`} />
    </section>
  );
};
