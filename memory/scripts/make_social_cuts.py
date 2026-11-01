"""Square (1:1) and vertical (9:16) social cuts of the narrated overview: the finished 16:9 video is placed on a solid
brand-purple frame with a title header, burned-in captions (from align-overview.vtt) under the picture and a URL footer.
Usage: python3 make_social_cuts.py [square|vertical]   (default: both). Needs imageio-ffmpeg + Pillow; ~2-4 min per cut."""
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

# geometry per format: picture is always 1080x608 (16:9 fit to width)
FORMATS = {
    "square": dict(w=1080, h=1080, vid_y=236, title=(52, 62), tag=(26, 140), cap=dict(y0=862, y1=1050, size=31, lh=39, chars=58), url=None),
    "vertical": dict(w=1080, h=1920, vid_y=560, title=(66, 300), tag=(32, 400), cap=dict(y0=1230, y1=1600, size=42, lh=54, chars=42), url=(1700, 30, 44)),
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


def caption_png(name, i, text, g):
    c = g["cap"]
    lines = textwrap.wrap(text, c["chars"])
    im = Image.new("RGBA", (g["w"], c["y1"] - c["y0"]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT_B, c["size"])
    total = len(lines) * c["lh"]
    y = (im.height - total) / 2
    for ln in lines:
        d.text(((g["w"] - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=WHITE)
        y += c["lh"]
    path = f"{WORK}/{name}_cap{i:03d}.png"
    im.save(path)
    return path


def build(name):
    g = FORMATS[name]
    c = g["cap"]
    max_lines = (c["y1"] - c["y0"]) // c["lh"]
    inputs = ["-i", SRC, "-loop", "1", "-framerate", "30", "-i", frame_png(name, g)]
    chain = [f"[0:v]scale={VID_W}:{VID_H}[v]", f"[1:v][v]overlay=0:{g['vid_y']}[b0]"]
    n, k = 0, 2
    for a, b, text in cues():
        pieces = chunks(text, c["chars"], max_lines)
        weights = [len(p) for p in pieces]
        t = a
        for p, wgt in zip(pieces, weights):
            d = (b - a) * wgt / sum(weights)
            inputs += ["-i", caption_png(name, n, p, g)]
            chain.append(f"[b{n}][{k}:v]overlay=0:{c['y0']}:enable='between(t,{t:.3f},{t + d:.3f})'[b{n + 1}]")
            t += d
            n += 1
            k += 1
    out = f"{PUB}/align-overview-{name}.mp4"
    dur = subprocess.run([FF, "-i", SRC], capture_output=True, text=True).stderr.split("Duration: ")[1].split(",")[0]
    run(*inputs, "-filter_complex", ";".join(chain), "-map", f"[b{n}]", "-map", "0:a", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", "-t", dur, out)
    print(name, "captions:", n, "| size MB:", round(os.path.getsize(out) / 1e6, 2))


for fmt in sys.argv[1:] or ["square", "vertical"]:
    build(fmt)
