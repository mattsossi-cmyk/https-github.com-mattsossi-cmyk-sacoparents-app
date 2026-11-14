"""Render the parent-facing 'You've received a court order — what happens next?' video: brand slides timed to the ElevenLabs
narration (Lauren), full audio preserved. Output: frontend/public/court-ordered-parents.mp4 + poster + VTT + transcript JS."""
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PUB = os.path.join(ROOT, "frontend", "public")
AUDIO = sys.argv[1] if len(sys.argv) > 1 else "/tmp/aud/lauren.mp3"
SEGS = sys.argv[2] if len(sys.argv) > 2 else "/tmp/aud/lauren.json"
OUT = os.path.join(PUB, "court-ordered-parents.mp4")
W, H = 1920, 1080
PURPLE, TEAL, CREAM, NAVY, GOLD, WHITE = (91, 42, 134), (37, 161, 154), (247, 244, 251), (31, 42, 68), (245, 166, 35), (255, 255, 255)
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_I = "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf"

# (start_seconds, kind, payload). Steps carry a title and bullets that reveal at their own times.
TIMELINE = [
    (0.00, "intro", {"kicker": "FOR PARENTS", "title": "You've received a court order\nto complete a co-parenting assessment.", "sub": "So what happens next?"}),
    (5.60, "intro", {"kicker": "FOR PARENTS", "title": "The court has appointed a neutral\nprofessional to work with your family.", "sub": "Understand your concerns · identify your child's needs · help the court make informed decisions"}),
    (18.24, "intro", {"kicker": "FOR PARENTS", "title": "Let's walk through the process together.", "sub": "Six steps, from your first sign-in to the final report."}),
    (21.10, "step", {"n": 1, "title": "Getting started", "bullets": [(21.10, "Getting started is easy."), (24.80, "Download the free SA CoParents app from the App Store."),
                                                                  (28.96, "No smartphone? Use your computer at sacoparentsalign.com."), (35.52, "Create your personal account to begin.")]}),
    (38.40, "step", {"n": 2, "title": "Select your court-ordered path", "bullets": [(38.40, "Go to your dashboard after creating your account."), (44.00, "Select the SA CoParents court-ordered path."),
                                                                                 (47.50, "This is where your court-ordered assessment journey begins."), (50.88, "Follow the instructions to access your assessments.")]}),
    (54.56, "step", {"n": 3, "title": "Complete your assessments", "bullets": [(54.56, "Questionnaires about your family, your parenting concerns, your relationship with the other parent and your child's needs."),
                                                                             (65.60, "Take your time. Answer honestly. Share as much as you can."), (71.84, "This is your opportunity to share your perspective — there are no right or wrong answers."),
                                                                             (80.40, "Complete your assessments within the time the court requires.")]}),
    (85.70, "step", {"n": 4, "title": "Connect with your professional", "bullets": [(85.70, "Your court-appointed professional guides you through the process."),
                                                                                 (91.50, "Review scheduled interviews, receive reminders and message your professional — all inside the platform."),
                                                                                 (98.32, "Your information stays in one place, with access managed by the assessment process."),
                                                                                 (105.40, "You never have to communicate directly with the other parent to complete your own assessments.")]}),
    (116.90, "step", {"n": 5, "title": "Review and sign your assessments", "bullets": [(116.90, "Your professional prepares a draft reflecting your responses, concerns and perspective."),
                                                                                    (126.80, "Review the draft with your attorney and request corrections or clarifications."),
                                                                                    (136.96, "Then electronically sign the assessments you created."),
                                                                                    (142.56, "Your signature confirms the assessment reflects your voice — it does not mean you agree with the other parent."),
                                                                                    (156.00, "It means you've had the opportunity to be heard. Every parent deserves that; every child deserves to have their needs understood.")]}),
    (166.60, "step", {"n": 6, "title": "The final report to the court", "bullets": [(166.60, "After review, your professional prepares the final report for the court."),
                                                                                 (177.36, "It identifies where parents agree, where they see things differently, and the needs of the children."),
                                                                                 (186.00, "It may also point to options and resources that help your family move forward."),
                                                                                 (192.50, "The purpose isn't to decide who is right or wrong — it's to help the court make informed, child-focused decisions.")]}),
    (201.70, "intro", {"kicker": "YOUR NEXT STEP STARTS TODAY", "title": "Download the free SA CoParents app\nor visit sacoparentsalign.com.", "sub": "Create your account · select the court-ordered path · begin your assessments"}),
    (214.00, "intro", {"kicker": "", "title": "Two parents. Two perspectives.\nOne child-focused process.", "sub": ""}),
    (220.56, "brand", {}),
]
END = 226.0


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, max_w):
    lines = []
    for para in text.split("\n"):
        words, cur = para.split(), ""
        for w in words:
            t = f"{cur} {w}".strip()
            if draw.textlength(t, font=fnt) <= max_w:
                cur = t
            else:
                lines.append(cur); cur = w
        lines.append(cur)
    return lines


def background():
    img = Image.open(os.path.join(PUB, "align-hero-riverwalk.jpg")).convert("RGB")
    scale = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1), Image.LANCZOS)
    img = img.crop(((img.width - W) // 2, (img.height - H) // 2, (img.width - W) // 2 + W, (img.height - H) // 2 + H)).filter(ImageFilter.GaussianBlur(3))
    overlay = Image.new("RGBA", (W, H), (46, 26, 71, 215))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def brand_mark(draw, x, y, size=40, light=False):
    fb = font(FONT_B, size)
    draw.ellipse((x, y + size * 0.25, x + size * 0.55, y + size * 0.8), fill=TEAL)
    draw.text((x + size * 0.8, y), "SA ", font=fb, fill=WHITE if light else NAVY)
    draw.text((x + size * 0.8 + draw.textlength("SA ", font=fb), y), "CoParents", font=fb, fill=TEAL)


def intro_slide(p, bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    brand_mark(d, 120, 90, 44, light=True)
    if p["kicker"]:
        d.text((120, 300), p["kicker"], font=font(FONT_B, 34), fill=GOLD)
    ft = font(FONT_B, 84)
    y = 370
    for line in wrap(d, p["title"], ft, 1600):
        d.text((120, y), line, font=ft, fill=WHITE); y += 100
    if p["sub"]:
        fs = font(FONT_R, 40)
        y += 30
        for line in wrap(d, p["sub"], fs, 1600):
            d.text((120, y), line, font=fs, fill=(230, 224, 240)); y += 52
    d.text((120, H - 110), "sacoparentsalign.com", font=font(FONT_B, 34), fill=TEAL)
    return img


def step_slide(p, shown):
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 28, H), fill=PURPLE)
    brand_mark(d, 120, 80, 40)
    d.text((W - 120 - d.textlength("FOR PARENTS", font=font(FONT_B, 28)), 90), "FOR PARENTS", font=font(FONT_B, 28), fill=TEAL)
    # step pill
    pill = f"STEP {p['n']} OF 6"
    fp = font(FONT_B, 30)
    pw = d.textlength(pill, font=fp) + 48
    d.rounded_rectangle((120, 200, 120 + pw, 258), radius=29, fill=PURPLE)
    d.text((144, 211), pill, font=fp, fill=WHITE)
    d.text((120, 290), p["title"], font=font(FONT_B, 76), fill=NAVY)
    # progress dots
    for i in range(6):
        cx = 120 + i * 44
        d.ellipse((cx, 400, cx + 22, 422), fill=PURPLE if i < p["n"] else (214, 206, 228))
    y = 470
    fb_, fr_ = font(FONT_B, 42), font(FONT_R, 42)
    for i, (_t, text) in enumerate(p["bullets"][: shown + 1]):
        current = i == shown
        col = NAVY if current else (120, 112, 140)
        d.rounded_rectangle((120, y + 8, 150, y + 38), radius=6, fill=TEAL if current else (190, 222, 220))
        d.text((128, y + 2), "✓", font=font(FONT_B, 30), fill=WHITE)
        lines = wrap(d, text, fb_ if current else fr_, 1560)
        for line in lines:
            d.text((180, y), line, font=fb_ if current else fr_, fill=col); y += 54
        y += 22
    d.text((120, H - 110), "sacoparentsalign.com", font=font(FONT_B, 34), fill=PURPLE)
    return img


def brand_slide(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    fb = font(FONT_B, 120)
    x = (W - (d.textlength("SA CoParents", font=fb) + 100)) // 2
    d.ellipse((x, 390, x + 70, 460), fill=TEAL)
    d.text((x + 100, 360), "SA ", font=fb, fill=WHITE)
    d.text((x + 100 + d.textlength("SA ", font=fb), 360), "CoParents", font=fb, fill=TEAL)
    fa = font(FONT_B, 72)
    d.text(((W - d.textlength("Align", font=fa)) // 2, 520), "Align", font=fa, fill=WHITE)
    fi = font(FONT_I, 48)
    d.text(((W - d.textlength("Agreement starts with alignment.", font=fi)) // 2, 640), "Agreement starts with alignment.", font=fi, fill=GOLD)
    d.text(((W - d.textlength("sacoparentsalign.com", font=font(FONT_B, 40))) // 2, 760), "sacoparentsalign.com", font=font(FONT_B, 40), fill=(230, 224, 240))
    return img


def build_frames(tmp):
    bg = background()
    frames = []  # (path, start)
    for start, kind, p in TIMELINE:
        if kind == "intro":
            frames.append((intro_slide(p, bg), start))
        elif kind == "brand":
            frames.append((brand_slide(bg), start))
        else:
            for i, (t, _text) in enumerate(p["bullets"]):
                frames.append((step_slide(p, i), max(t, start)))
    paths = []
    for i, (img, start) in enumerate(frames):
        path = os.path.join(tmp, f"slide_{i:03d}.png")
        img.save(path)
        paths.append((path, start))
    return paths


def write_vtt(segs):
    cues, cur = [], None
    for s in segs:
        cur = dict(s) if cur is None else {**cur, "end": s["end"], "text": (cur["text"] + " " + s["text"]).strip()}
        if re.search(r"[.!?]$", cur["text"]) or len(cur["text"]) > 110:
            cues.append(cur); cur = None
    if cur:
        cues.append(cur)
    out = []
    for c in cues:
        t = c["text"]
        if len(t) > 120 and "," in t[30:-30]:
            i = min((abs(m.start() - len(t) // 2), m.start()) for m in re.finditer(",", t))[1] + 1
            a, b = t[:i].strip(), t[i:].strip()
            mid = c["start"] + (c["end"] - c["start"]) * (len(a) / len(t))
            out += [{"start": c["start"], "end": mid, "text": a}, {"start": mid, "end": c["end"], "text": b}]
        else:
            out.append(c)
    ts = lambda x: f"{int(x // 60):02d}:{x % 60:06.3f}"  # noqa: E731
    lines = ["WEBVTT", ""]
    for i, c in enumerate(out, 1):
        lines += [str(i), f"{ts(c['start'])} --> {ts(c['end'])}", c["text"], ""]
    vtt = "\n".join(lines)
    for path in (os.path.join(PUB, "court-ordered-parents.vtt"), os.path.join(ROOT, "backend", "assets", "captions", "court-ordered-parents.vtt")):
        with open(path, "w") as f:
            f.write(vtt)
    sentences = [c["text"] for c in cues]
    with open(os.path.join(ROOT, "frontend", "src", "data", "courtOrderedTranscript.js"), "w") as f:
        f.write("// Narration of the parents' court-order explainer (ElevenLabs 'Lauren'; whisper-1 transcript, reviewed).\nexport const COURT_ORDERED_TRANSCRIPT = [\n" + "".join(f"  {json.dumps(s)},\n" for s in sentences) + "];\n")
    return len(out)


def main():
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    tmp = "/tmp/court_ordered_frames"
    os.makedirs(tmp, exist_ok=True)
    frames = build_frames(tmp)
    with open(os.path.join(tmp, "list.txt"), "w") as f:
        for i, (path, start) in enumerate(frames):
            nxt = frames[i + 1][1] if i + 1 < len(frames) else END
            f.write(f"file '{path}'\nduration {max(0.4, nxt - start):.3f}\n")
        f.write(f"file '{frames[-1][0]}'\n")
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"), "-i", AUDIO,
           "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", str(END), OUT]
    subprocess.run(cmd, check=True)
    frames[3][0]  # step 1 first frame as poster
    Image.open(frames[0][0]).resize((1280, 720), Image.LANCZOS).save(os.path.join(PUB, "court-ordered-parents-poster.jpg"), quality=82)
    segs = json.load(open(SEGS))["segments"]
    n = write_vtt(segs)
    print("rendered", OUT, os.path.getsize(OUT) // 1024, "KB;", len(frames), "frames;", n, "cues")


if __name__ == "__main__":
    main()
