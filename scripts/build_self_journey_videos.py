"""Builds the 4 Self Journey intro videos: the page's photo with a gentle slow zoom, read by the Shimmer voice, plus
captions (.vtt). Output: frontend/public/videos/self-journey/<id>.mp4 / .vtt / -poster.jpg.
Run: python scripts/build_self_journey_videos.py  (needs EMERGENT_LLM_KEY in backend/.env and `pip install imageio-ffmpeg`)
"""
import asyncio
import os
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
from dotenv import load_dotenv
from emergentintegrations.llm.openai import OpenAITextToSpeech
from PIL import Image

load_dotenv("/app/backend/.env")
OUT = Path("/app/frontend/public/videos/self-journey")
SRC = Path("/app/scripts/self_journey_video_sources")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS, LEAD, TAIL = 1280, 720, 30, 0.6, 1.4

PAGES = {
    "self-assessment": ("self.jpg", [
        "Welcome to your Self Journey.",
        "This first page is a quiet look at where you are right now, for you and for your child.",
        "There are no right or wrong answers, and nothing you choose here is saved or shared.",
        "Your well-being matters too. Support from a counselor, a support group or a trusted friend is part of a good plan.",
        "If you are ever struggling, you can call or text 988 at any time.",
        "When you're ready, start the Self Assessment below.",
    ]),
    "safety-first": ("safety.jpg", [
        "Safety comes first, for you and for your child.",
        "This page helps you think about whether it is safe to work directly with the other parent right now.",
        "The Safety First check-in has 36 private questions and takes about 10 minutes.",
        "Your answers stay on your screen, and you can leave at any moment with Quick Exit.",
        "If you are in danger, call 911. You can also call the National Domestic Violence Hotline at 1-800-799-7233.",
        "When you're ready, take the check-in below.",
    ]),
    "parallel-parenting": ("parallel.jpg", [
        "Parallel parenting is a low-contact way to raise your child when working closely together isn't possible or isn't safe.",
        "Each home runs its own day-to-day routines, and contact between parents stays brief, written and focused on your child.",
        "A detailed parenting plan, exchanges at a neutral place, and short, calm messages all help.",
        "Most of all, keep your child out of adult conflict, and let them love both parents.",
        "When you're ready, try the Parallel Parenting assessment below.",
    ]),
    "coparenting": ("coparenting.jpg", [
        "Co-parenting means working together on shared decisions, when it is safe to do so.",
        "Regular check-ins, similar rules in both homes, and agreeing ahead of time how you'll handle disagreements make a real difference.",
        "Children can show stress in different ways, so predictable routines and permission to love both parents really help.",
        "Agree how you'll share health and school information, like doctors, medicines and conferences.",
        "When you're ready, try the Co-Parenting assessment below.",
    ]),
}
SPOKEN = {"988": "9 8 8", "911": "9 1 1", "1-800-799-7233": "1 800, 7 9 9, 72 33"}


def spoken(text):
    for a, b in SPOKEN.items():
        text = text.replace(a, b)
    return text


def duration(path):
    err = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def stamp(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def write_vtt(path, lines, audio_len):
    total = sum(len(x) for x in lines)
    t, out = LEAD, ["WEBVTT", ""]
    for i, line in enumerate(lines, 1):
        d = audio_len * len(line) / total
        out += [str(i), f"{stamp(t)} --> {stamp(t + d)}", line, ""]
        t += d
    path.write_text("\n".join(out))


async def build(page_id, image, lines, tts):
    mp3 = OUT / f"{page_id}.mp3"
    mp3.write_bytes(await tts.generate_speech(text=spoken(" ".join(lines)), model="tts-1-hd", voice="shimmer", speed=0.95))
    audio_len = duration(mp3)
    total = audio_len + LEAD + TAIL
    frames = int(total * FPS)
    src = SRC / image
    Image.open(src).convert("RGB").resize((W, int(W * Image.open(src).height / Image.open(src).width))).save(
        OUT / f"{page_id}-poster.jpg", quality=82)
    zoom = f"zoompan=z='1+0.10*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}"
    vf = (f"[0:v]scale={W * 3}:-2:flags=lanczos,crop={W * 3}:{H * 3},{zoom},"
          f"fade=t=in:st=0:d=0.8,fade=t=out:st={total - 0.9:.2f}:d=0.9,format=yuv420p[v];"
          f"[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},apad,afade=t=out:st={total - 0.6:.2f}:d=0.6[a]")
    subprocess.run([FFMPEG, "-y", "-loop", "1", "-i", str(src), "-i", str(mp3), "-filter_complex", vf,
                    "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "24", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
                    str(OUT / f"{page_id}.mp4")], check=True, capture_output=True)
    write_vtt(OUT / f"{page_id}.vtt", lines, audio_len)
    mp3.unlink()
    print(page_id, f"{total:.1f}s", (OUT / f"{page_id}.mp4").stat().st_size // 1024, "KB")


async def main():
    tts = OpenAITextToSpeech(api_key=os.environ["EMERGENT_LLM_KEY"])
    only = os.environ.get("ONLY")
    for page_id, (image, lines) in PAGES.items():
        if not only or only == page_id:
            await build(page_id, image, lines, tts)


if __name__ == "__main__":
    asyncio.run(main())
