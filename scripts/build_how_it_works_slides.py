"""Two extra slides for the How It Works video (Foundation Statement, SA CoParents Align), drawn in the same style as the
founder's slides: the real background/header from the "Review & share" slide, its two card positions, new words.
Output: scripts/video_sources/how-it-works-slide-<id>.png (1920x1080). Run before build_how_it_works_video.py.
"""
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageFilter
from playwright.sync_api import sync_playwright

SRC = Path("/app/scripts/video_sources/how-it-works-source.mp4")
OUT = Path("/app/scripts/video_sources")
TMP = Path("/tmp/how_it_works_slides")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
STILLS = [5, 15, 25, 37, 50, 62, 70, 83, 95, 103]  # one moment on each original slide
BASE = 70  # "Review & share your report"


def frame(t):
    path = TMP / f"s_{t}.png"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", str(t), "-i", str(SRC), "-frames:v", "1", str(path)],
                   check=True)
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def plate():
    """The Review slide with its badge, title and right-hand words wiped, using the background shared by every slide."""
    st = np.stack([frame(t) for t in STILLS])
    dark = (st.min(axis=3) < 110) & (st[..., 2] > st[..., 0]) & (st[..., 0] > st[..., 1])
    votes = np.stack([((np.abs(st - st[i:i + 1]).sum(axis=3) < 7) & dark).sum(axis=0) for i in range(len(st))])
    best = np.where(dark, votes, -1).argmax(axis=0)
    bg = np.take_along_axis(st, best[None, ..., None].repeat(3, 3), 0)[0].astype(np.uint8)
    bg = np.asarray(Image.fromarray(bg).filter(ImageFilter.MedianFilter(21))).astype(float)
    base = st[STILLS.index(BASE)].astype(float)
    wipe = np.zeros(base.shape[:2], np.uint8)
    wipe[188:400, 78:1320] = 255
    wipe[500:920, 1330:1880] = 255
    soft = np.asarray(Image.fromarray(wipe).filter(ImageFilter.GaussianBlur(6))).astype(float)[..., None] / 255
    path = TMP / "plate.png"
    Image.fromarray(np.clip(base * (1 - soft) + bg * soft, 0, 255).astype(np.uint8)).save(path)
    return path


DOC = """<svg width="162" height="200" viewBox="0 0 162 200"><path d="M14 0h108l40 40v146a14 14 0 0 1-14 14H14A14 14 0 0 1 0
186V14A14 14 0 0 1 14 0z" fill="#E6E0F7"/><path d="M122 0l40 40h-40z" fill="#C5B6EC"/><g fill="#C5B6EC">
<rect x="24" y="68" width="112" height="12" rx="6"/><rect x="24" y="98" width="84" height="12" rx="6"/>
<rect x="24" y="128" width="112" height="12" rx="6"/><rect x="24" y="158" width="84" height="12" rx="6"/></g></svg>"""
PEOPLE = """<svg width="230" height="200" viewBox="0 0 230 200"><g fill="#E6E0F7"><circle cx="62" cy="62" r="40"/>
<path d="M0 196c0-46 28-78 62-78s62 32 62 78z"/></g><g fill="#C5B6EC"><circle cx="168" cy="62" r="40"/>
<path d="M106 196c0-46 28-78 62-78s62 32 62 78z"/></g></svg>"""

SLIDES = {
    "foundation": {
        "badge": "YOUR STATEMENT", "title": "Build your Foundation Statement",
        "cards": [(DOC, "PRIVATE", "#3D1A78", "Your statement", "Child-focused, private to you"),
                  (DOC + DOC, "SHARED", "#1F7A5C", "Shared goals", "Where both statements agree")],
        "right": "Co-Parenting Agreement",
    },
    "align": {
        "badge": "COURT-REFERRED CASES", "title": "SA CoParents Align",
        "cards": [(PEOPLE, "", "", "Two perspectives", "Answered separately"),
                  (DOC, "COMPARE", "#3D1A78", "Common ground", "Agreement, differences, options")],
        "right": "Your authorized professional",
    },
}

CSS = """*{margin:0;box-sizing:border-box}body{width:1920px;height:1080px;font-family:Inter,sans-serif;position:relative;
background:url(BG) no-repeat}.badge{position:absolute;left:96px;top:200px;height:52px;padding:0 23px;border-radius:26px;
background:#FCFCFE;color:#231B33;font:700 27px/52px Inter;letter-spacing:.01em}.title{position:absolute;left:96px;
top:274px;color:#fff;font:800 88px/1.3 Inter;letter-spacing:-.025em;white-space:nowrap}.card{position:absolute;top:450px;
width:560px;height:540px;border-radius:36px;background:#FDFDFD;padding:50px 0 0 60px}.icon{position:relative;
display:flex;gap:18px;height:200px}.pill{position:absolute;left:108px;top:150px;height:42px;padding:0 13px;
border-radius:9px;color:#fff;font:800 25px/42px Inter;letter-spacing:.02em}.h{margin-top:62px;color:#1D1730;
font:700 49px/1 Inter;letter-spacing:-.01em}.s{margin-top:22px;color:#6E6787;font:400 32px/1 Inter}.arrow{position:absolute;
left:1395px;top:598px}.right{position:absolute;left:1382px;top:722px;width:470px;color:#fff;font:700 42px/55px Inter}"""


def html(s, bg):
    cards = ""
    for i, (icon, pill, color, head, sub) in enumerate(s["cards"]):
        tag = f'<span class="pill" style="background:{color}">{pill}</span>' if pill else ""
        cards += (f'<div class="card" style="left:{96 + i * 620}px"><div class="icon">{icon}{tag}</div>'
                  f'<div class="h">{head}</div><div class="s">{sub}</div></div>')
    arrow = ('<svg class="arrow" width="88" height="84" viewBox="0 0 88 84"><path d="M6 42h72M44 8l34 34-34 34" '
             'stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return (f'<html><head><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;700;800&display=block" '
            f'rel="stylesheet"><style>{CSS.replace("BG", bg.as_uri())}</style></head><body>'
            f'<div class="badge">{s["badge"]}</div><div class="title">{s["title"]}</div>{cards}{arrow}'
            f'<div class="right">{s["right"]}</div></body></html>')


def main():
    TMP.mkdir(exist_ok=True)
    bg = plate()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for slide_id, s in SLIDES.items():
            src = TMP / f"{slide_id}.html"
            src.write_text(html(s, bg))
            page.goto(src.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(OUT / f"how-it-works-slide-{slide_id}.png"))
            print(slide_id, "done")
        browser.close()


if __name__ == "__main__":
    main()
