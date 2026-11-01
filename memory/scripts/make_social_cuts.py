"""Square (1:1) and vertical (9:16) social cuts of the narrated overview: the finished 16:9 video is placed on a solid
brand-purple frame with a title header, burned-in captions (from align-overview.vtt) under the picture and a URL footer.
Six caption presets per format (colour white|teal|gold x size standard|large) -> align-overview-<fmt>-<colour>-<size>.mp4.
Usage: python3 make_social_cuts.py [square|vertical] [colour] [size]   (defaults: all). Needs imageio-ffmpeg + Pillow; ~1 min per file."""
import os
import re
import subprocess
import sys
import textwrap

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
PUB = "/app/frontend/public"
SRC, VTT = f"{PUB}/align-overview.mp4", f"{PUB}/align-overview.vtt"
WORK = "/tmp/vid/social"
os.makedirs(WORK, exist_ok=True)
FONT_B = "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
FONT_R = "/usr/share/fonts/truetype/freefont/FreeSans.ttf"
PURPLE, TEAL, WHITE, SOFT = (0x5B, 0x2A, 0x86), (0x25, 0xA1, 0x9A), (255, 255, 255), (0xE9, 0xDF, 0xF5)
COLOURS = {"white": (255, 255, 255), "teal": (0x5F, 0xE0, 0xD6), "gold": (0xF7, 0xC9, 0x4C)}  # must match CAPTION_COLOURS in SocialCutPicker.jsx

# geometry per format: picture is always 1080x608 (16:9 fit to width); caption band y0..y1 with per-size font/line-height/wrap
FORMATS = {
    "square": dict(w=1080, h=1080, vid_y=236, title=(52, 62), tag=(26, 140), band=(862, 1050), url=None,
                   sizes={"standard": (31, 39, 58), "large": (37, 46, 48)}),
    "vertical": dict(w=1080, h=1920, vid_y=560, title=(66, 300), tag=(32, 400), band=(1230, 1600), url=(1700, 30, 44),
                     sizes={"standard": (42, 54, 42), "large": (50, 62, 35)}),
}
VID_W, VID_H = 1080, 608


def run(*args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def ts(s):
    m, sec = s.split(":")
    return int(m) * 60 + float(sec)


def cues():
    out = []
    for block in open(VTT).read().split("\n\n"):
        m = re.search(r"(\d+:\d+\.\d+) --> (\d+:\d+\.\d+)\n(.+)", block, re.S)
        if m:
            out.append((ts(m.group(1)), ts(m.group(2)), " ".join(m.group(3).split())))
    return out


def chunks(text, chars, max_lines):
    """Split a cue into sentence-ish pieces that each fit max_lines when wrapped at `chars`."""
    parts = re.split(r"(?<=[.!?])\s+", text)
    out = []
    for p in parts:
        words, cur = p.split(), []
        for w in words:
            if len(textwrap.wrap(" ".join(cur + [w]), chars)) > max_lines:
                out.append(" ".join(cur))
                cur = [w]
            else:
                cur.append(w)
        if cur:
            out.append(" ".join(cur))
    return [c for c in out if c]


def frame_png(name, g):
    im = Image.new("RGB", (g["w"], g["h"]), PURPLE)
    d = ImageDraw.Draw(im)
    size, y = g["title"]
    f = ImageFont.truetype(FONT_B, size)
    a, b = "SA CoParents ", "Align"
    wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
    x = (g["w"] - wa - wb) / 2
    d.text((x, y), a, font=f, fill=WHITE)
    d.text((x + wa, y), b, font=f, fill=TEAL)
    size, y = g["tag"]
    f = ImageFont.truetype(FONT_R, size)
    t = "Alignment without direct communication."
    d.text(((g["w"] - d.textlength(t, font=f)) / 2, y), t, font=f, fill=SOFT)
    if g["url"]:
        y, s1, s2 = g["url"]
        f1, f2 = ImageFont.truetype(FONT_R, s1), ImageFont.truetype(FONT_B, s2)
        t1, t2 = "Create your free professional account", "sacoparentsalign.com"
        d.text(((g["w"] - d.textlength(t1, font=f1)) / 2, y), t1, font=f1, fill=SOFT)
        d.text(((g["w"] - d.textlength(t2, font=f2)) / 2, y + s1 + 14), t2, font=f2, fill=TEAL)
    path = f"{WORK}/{name}_frame.png"
    im.save(path)
    return path


def caption_png(key, i, text, g, size, lh, chars, colour):
    y0, y1 = g["band"]
    lines = textwrap.wrap(text, chars)
    im = Image.new("RGBA", (g["w"], y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT_B, size)
    y = (im.height - len(lines) * lh) / 2
    for ln in lines:
        d.text(((g["w"] - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=colour)
        y += lh
    path = f"{WORK}/{key}_cap{i:03d}.png"
    im.save(path)
    return path


def build(name, colour, size_key):
    g = FORMATS[name]
    size, lh, chars = g["sizes"][size_key]
    y0, y1 = g["band"]
    max_lines = (y1 - y0) // lh
    key = f"{name}-{colour}-{size_key}"
    out = f"{PUB}/align-overview-{key}.mp4"
    if os.path.exists(out):
        print(key, "exists, skipped", flush=True)
        return
    inputs = ["-i", SRC, "-loop", "1", "-framerate", "30", "-i", frame_png(name, g)]
    chain = [f"[0:v]scale={VID_W}:{VID_H}[v]", f"[1:v][v]overlay=0:{g['vid_y']}[b0]"]
    n, k = 0, 2
    for a, b, text in cues():
        pieces = chunks(text, chars, max_lines)
        weights = [len(p) for p in pieces]
        t = a
        for p, wgt in zip(pieces, weights):
            d = (b - a) * wgt / sum(weights)
            inputs += ["-i", caption_png(key, n, p, g, size, lh, chars, COLOURS[colour])]
            chain.append(f"[b{n}][{k}:v]overlay=0:{y0}:enable='between(t,{t:.3f},{t + d:.3f})'[b{n + 1}]")
            t += d
            n += 1
            k += 1
    dur = subprocess.run([FF, "-i", SRC], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0]
    run(*inputs, "-filter_complex", ";".join(chain), "-map", f"[b{n}]", "-map", "0:a", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast", "-crf", "24",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", "-t", dur, out)
    print(key, "captions:", n, "| size MB:", round(os.path.getsize(out) / 1e6, 2), flush=True)


args = sys.argv[1:]
for fmt in ([args[0]] if args else FORMATS):
    for col in ([args[1]] if len(args) > 1 else COLOURS):
        for sz in ([args[2]] if len(args) > 2 else FORMATS[fmt]["sizes"]):
            build(fmt, col, sz)
