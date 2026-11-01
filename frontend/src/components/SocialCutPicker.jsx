import { useState } from "react";
import { Download } from "lucide-react";

// Keep in sync with COLOURS / FORMATS in memory/scripts/make_social_cuts.py (pre-rendered files).
export const CAPTION_COLOURS = [
  { id: "white", label: "White", hex: "#FFFFFF" },
  { id: "teal", label: "Teal", hex: "#5FE0D6" },
  { id: "gold", label: "Gold", hex: "#F7C94C" },
];
const SIZES = [{ id: "standard", label: "Standard" }, { id: "large", label: "Large" }];
const FORMATS = [
  { id: "square", label: "Square 1:1", use: "Instagram & LinkedIn feed", dims: "1080×1080", ratio: "aspect-square", vidTop: "21.9%", capTop: "79.8%", capH: "17.4%", font: { standard: 0.0287, large: 0.0343 } },
  { id: "vertical", label: "Vertical 9:16", use: "Reels, Stories, TikTok", dims: "1080×1920", ratio: "aspect-[9/16]", vidTop: "29.2%", capTop: "64%", capH: "19.3%", font: { standard: 0.0219, large: 0.026 } },
];
const SAMPLE = "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.";

const Chip = ({ active, onClick, children, testId }) => (
  <button type="button" onClick={onClick} aria-pressed={active} data-testid={testId}
    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${active ? "border-brand-purple bg-brand-purple text-white" : "border-border bg-white text-muted-foreground hover:bg-secondary"}`}>{children}</button>
);

export const SocialCutPicker = () => {
  const [fmt, setFmt] = useState("square");
  const [colour, setColour] = useState("white");
  const [size, setSize] = useState("standard");
  const f = FORMATS.find((x) => x.id === fmt);
  const c = CAPTION_COLOURS.find((x) => x.id === colour);
  const file = `/align-overview-${fmt}-${colour}-${size}.mp4`;
  const previewW = fmt === "square" ? 300 : 220;
  return (
    <section className="mt-8 rounded-lg border border-border bg-white p-5" data-testid="social-cut-picker">
      <h2 className="text-base md:text-lg font-semibold text-[#1F2A44]">Social media cuts</h2>
      <p className="mt-1 text-sm text-muted-foreground">Same narration and cover card, captions burned in so the message lands with the sound off. Pick a shape and a caption style, then download.</p>
      <div className="mt-4 grid gap-6 md:grid-cols-[auto_minmax(0,1fr)] items-start">
        <div className={`relative overflow-hidden rounded-md bg-[#5B2A86] ${f.ratio}`} style={{ width: previewW }} data-testid="social-cut-preview">
          <div className="absolute inset-x-0 text-center text-white font-bold" style={{ top: fmt === "square" ? "5.5%" : "15.5%", fontSize: previewW * (fmt === "square" ? 0.048 : 0.061) }}>SA CoParents <span className="text-[#25A19A]">Align</span></div>
          <img src="/align-overview-poster.jpg" alt="" className="absolute inset-x-0 w-full" style={{ top: f.vidTop }} />
          <p className="absolute inset-x-0 px-[4%] text-center font-bold leading-tight flex items-center justify-center" style={{ top: f.capTop, height: f.capH, color: c.hex, fontSize: previewW * f.font[size] }} data-testid="social-cut-preview-caption">{SAMPLE}</p>
          {fmt === "vertical" && <div className="absolute inset-x-0 text-center font-bold text-[#25A19A]" style={{ top: "90%", fontSize: previewW * 0.04 }}>sacoparentsalign.com</div>}
        </div>
        <div className="space-y-4 text-sm">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Shape</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid="social-cut-format">
              {FORMATS.map((x) => <Chip key={x.id} active={fmt === x.id} onClick={() => setFmt(x.id)} testId={`social-cut-format-${x.id}`}>{x.label} <span className="opacity-70">· {x.use}</span></Chip>)}
            </div>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Caption colour</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid="social-cut-colour">
              {CAPTION_COLOURS.map((x) => <Chip key={x.id} active={colour === x.id} onClick={() => setColour(x.id)} testId={`social-cut-colour-${x.id}`}><span className="inline-block h-2.5 w-2.5 rounded-full border border-black/10 mr-1 align-middle" style={{ background: x.hex }} />{x.label}</Chip>)}
            </div>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Caption size</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5" data-testid="social-cut-size">
              {SIZES.map((x) => <Chip key={x.id} active={size === x.id} onClick={() => setSize(x.id)} testId={`social-cut-size-${x.id}`}>{x.label}</Chip>)}
            </div>
          </div>
          <a href={file} download={`SA-CoParents-Align-Overview-${f.label.split(" ")[0]}-${c.label}-${size}.mp4`} className="inline-flex items-center gap-2 rounded-md bg-brand-purple px-4 h-10 text-sm font-semibold text-white hover:bg-[#4a2270]" data-testid="social-cut-download-link">
            <Download className="h-4 w-4" /> Download {f.label} · {c.label}, {size} captions
          </a>
          <p className="text-xs text-muted-foreground" data-testid="social-cut-meta">MP4 · {f.dims} · 1:55 · about 4 MB. Landscape 16:9 (toggleable captions) is available above.</p>
        </div>
      </div>
    </section>
  );
};
