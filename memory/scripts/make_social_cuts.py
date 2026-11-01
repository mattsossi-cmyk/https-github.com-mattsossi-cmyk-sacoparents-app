"""Social cuts of a narrated 16:9 video with burned-in captions.
- square (1:1) / vertical (9:16): picture fit to width on a solid brand-purple frame, title header, captions under the picture, URL footer (9:16).
- landscape (16:9): full-frame picture, captions on a translucent band at the bottom.
Six caption presets per framed format (colour white|teal|gold x size standard|large).
CLI: python3 make_social_cuts.py [square|vertical] [colour] [size]  -> frontend/public/align-overview-<fmt>-<colour>-<size>.mp4 (skips existing; ~1 min each).
Library: build(fmt, colour, size, src=..., vtt=..., out=...) is reused by make_teaser.py."""
import os
import re
import shutil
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

# geometry per format; framed formats place the 16:9 picture at 1080x608; caption band y0..y1 with per-size (font, line-height, wrap chars)
FORMATS = {
    "square": dict(w=1080, h=1080, vid=(1080, 608, 0, 236), title=(52, 62), tag=(26, 140), band=(862, 1050), url=None,
                   sizes={"standard": (31, 39, 58), "large": (37, 46, 48)}),
    "vertical": dict(w=1080, h=1920, vid=(1080, 608, 0, 560), title=(66, 300), tag=(32, 400), band=(1230, 1600), url=(1700, 30, 44),
                     sizes={"standard": (42, 54, 42), "large": (50, 62, 35)}),
    "facebook": dict(w=1080, h=1350, vid=(1080, 608, 0, 300), title=(56, 110), tag=(28, 190), band=(930, 1230), url=(1245, 28, 38),
                     sizes={"standard": (36, 46, 50), "large": (42, 54, 42)}),  # 4:5 — Facebook/Instagram feed on mobile
    "landscape": dict(w=1920, h=1080, vid=(1920, 1080, 0, 0), title=None, tag=None, band=(880, 1050), url=None, full=True,
                      sizes={"standard": (46, 56, 64), "large": (54, 64, 54)}),
}


def run(*args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duration(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    h, m, s = out.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def ts(s):
    m, sec = s.split(":")
    return int(m) * 60 + float(sec)


def cues(vtt):
    out = []
    for block in open(vtt).read().split("\n\n"):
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
    im = Image.new("RGB", (g["w"], g["h"]), (0, 0, 0) if g.get("full") else PURPLE)
    d = ImageDraw.Draw(im)
    if g["title"]:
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
    if g.get("full"):  # translucent plate behind the text so it reads over any picture
        wmax = max(d.textlength(ln, font=f) for ln in lines)
        pad = 28
        d.rounded_rectangle(((g["w"] - wmax) / 2 - pad, y - pad / 2, (g["w"] + wmax) / 2 + pad, y + len(lines) * lh + pad / 2), radius=18, fill=(0, 0, 0, 150))
    for ln in lines:
        d.text(((g["w"] - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=colour)
        y += lh
    path = f"{WORK}/{key}_cap{i:03d}.png"
    im.save(path)
    return path


def build(name, colour, size_key, src=SRC, vtt=VTT, out=None):
    g = FORMATS[name]
    size, lh, chars = g["sizes"][size_key]
    y0, y1 = g["band"]
    max_lines = (y1 - y0) // lh
    key = f"{os.path.basename(src).rsplit('.', 1)[0]}-{name}-{colour}-{size_key}"
    out = out or f"{PUB}/align-overview-{name}-{colour}-{size_key}.mp4"
    if os.path.exists(out):
        print(key, "exists, skipped", flush=True)
        return
    vw, vh, vx, vy = g["vid"]
    inputs = ["-i", src, "-loop", "1", "-framerate", "30", "-i", frame_png(name, g)]
    chain = [f"[0:v]scale={vw}:{vh}[v]", f"[1:v][v]overlay={vx}:{vy}[b0]"]
    n, k = 0, 2
    for a, b, text in cues(vtt):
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
    tmp = f"{WORK}/{key}.mp4"  # render in /tmp, then move: every write into frontend/public reloads the dev server
    run(*inputs, "-filter_complex", ";".join(chain), "-map", f"[b{n}]", "-map", "0:a", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast", "-crf", "24",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart", "-t", f"{duration(src):.3f}", tmp)
    shutil.move(tmp, out)
    print(key, "captions:", n, "| size MB:", round(os.path.getsize(out) / 1e6, 2), flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    for fmt in ([args[0]] if args else ["square", "vertical"]):
        for col in ([args[1]] if len(args) > 1 else COLOURS):
            for sz in ([args[2]] if len(args) > 2 else FORMATS[fmt]["sizes"]):
                build(fmt, col, sz)
