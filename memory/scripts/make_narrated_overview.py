"""Narrate the dashboard/landing overview video with OpenAI tts-1 (voice sage) via the Emergent key, fit the video to the narration, mux, write VTT captions.
Usage: python3 make_narrated_overview.py [source.mp4]   (source = the owner's silent 85 s MP4; re-download from the artifact URL if /tmp was wiped)
Output: /app/frontend/public/align-overview.mp4, align-overview-poster.jpg, align-overview.vtt. Previous owner-approved narration kept as align-overview-v1.*"""
import asyncio
import json
import os
import subprocess
import sys

import imageio_ffmpeg
from dotenv import dotenv_values

FF = imageio_ffmpeg.get_ffmpeg_exe()
KEY = dotenv_values("/app/backend/.env")["EMERGENT_LLM_KEY"]
SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/vid/overview.mp4"
OUT_DIR = "/app/frontend/public"
WORK = "/tmp/vid/work_v2"
os.makedirs(WORK, exist_ok=True)
MAX_SLOW = 1.3  # never slow the picture more than this; the rest is covered by holding the final CTA frame

# v2 (owner chip 2026-10-31): the eight Joint Report subjects named as on the slide + stronger professional call to action.
SCRIPT = [
    "SA CoParents Align turns two individual perspectives into child-focused alignment, built for San Antonio family professionals.",
    "Every family case on your desk starts with two parents, two separate stories, and one child at the center.",
    "Align isn’t about adding more assessments. It’s about making both perspectives useful.",
    "Here’s how it works. You invite each parent privately. Each completes their own assessment, without seeing the other’s answers. Align maps shared ground, differences, and child-focused issues. You review, edit, and certify every section. Then options and resources go only to authorized recipients.",
    "Instead of starting with positions, you start where the parents already agree, without assigning blame or deciding who is right.",
    "Joint Reports cover eight subjects: General Co-Parenting, Communication, High-Conflict Parenting, IPV and Family-Violence Safety, Medical Needs, Educational Needs, Psychological and Behavioral Needs, and Preparation for Mediation or Court. Combine any of them into one Complete Alignment Report.",
    "And nothing is automatic. The professional stays in control from start to finish.",
    "Mediators, attorneys, therapists, and parenting coordinators manage the case. Courts can refer and track it. Parents reflect privately in the SA CoParents App.",
    "These are self-reported perspectives, not verdicts. Align gives no legal advice, therapy, or custody evaluations.",
    "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.",
    "SA CoParents Align — Alignment Before Agreement.",
    "Ready to see where your next two parents already agree? Create your free professional account today at sacoparentsalign.com, and open your first case in minutes.",
]
GAP = 0.7
COVER = "/app/frontend/public/align-overview-cover.jpg"  # owner artwork (River Walk bridge) — opening title card and poster/OG image
INTRO = 4.0        # seconds the cover card is on screen
VOICE_START = 1.0  # narration begins this far into the cover card
XFADE = 0.6


def run(*args):
    subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def duration(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    h, m, s = out.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


async def main():
    from emergentintegrations.llm.openai import OpenAITextToSpeech
    tts = OpenAITextToSpeech(api_key=KEY)
    segs = []
    for i, text in enumerate(SCRIPT):
        mp3 = f"{WORK}/seg{i:02d}.mp3"
        if not os.path.exists(mp3):
            spoken = text.replace("sacoparentsalign.com", "S A co-parents align dot com").replace("IPV", "I P V")
            open(mp3, "wb").write(await tts.generate_speech(text=spoken, model="tts-1", voice="sage"))
        segs.append((text, mp3, duration(mp3)))
    run("-f", "lavfi", "-t", str(GAP), "-i", "anullsrc=r=24000:cl=mono", f"{WORK}/gap.mp3")
    lst, cues, t = [f"file '{WORK}/gap.mp3'"], [], GAP
    for text, mp3, d in segs:
        cues.append((t, t + d, text))
        lst += [f"file '{mp3}'", f"file '{WORK}/gap.mp3'"]
        t += d + GAP
    lst.append(f"file '{WORK}/gap.mp3'")
    open(f"{WORK}/list.txt", "w").write("\n".join(lst))
    run("-f", "concat", "-safe", "0", "-i", f"{WORK}/list.txt", "-c:a", "aac", "-b:a", "96k", f"{WORK}/narration.m4a")
    narr, vid = duration(f"{WORK}/narration.m4a"), duration(SRC)
    total = VOICE_START + narr + 1.5
    main_target = total - INTRO
    factor = min(main_target / vid, MAX_SLOW)
    pad = max(0.0, main_target - vid * factor)
    print(json.dumps({"video_s": vid, "narration_s": round(narr, 2), "intro_s": INTRO, "slow_factor": round(factor, 3), "end_hold_s": round(pad, 2), "total_s": round(total, 2)}))
    # 1) cover card (silent), slow zoom, fade in/out
    run("-loop", "1", "-t", str(INTRO), "-i", COVER, "-vf", f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='min(zoom+0.0006,1.06)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,fade=t=in:st=0:d=0.5,fade=t=out:st={INTRO - XFADE:.2f}:d={XFADE}",
        "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-an", f"{WORK}/intro.mp4")
    # 2) main picture, slowed, final CTA frame held, fade in
    vf = (f"tpad=stop_mode=clone:stop_duration={pad / factor:.3f}," if pad > 0.05 else "") + f"setpts={factor:.5f}*PTS,fade=t=in:st=0:d={XFADE}"  # pad in source time, before setpts (tpad after setpts is dropped)
    run("-i", SRC, "-filter:v", vf, "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-an", f"{WORK}/main.mp4")
    # 3) concat picture, add narration delayed to start inside the cover card
    open(f"{WORK}/concat.txt", "w").write(f"file '{WORK}/intro.mp4'\nfile '{WORK}/main.mp4'\n")
    run("-f", "concat", "-safe", "0", "-i", f"{WORK}/concat.txt", "-i", f"{WORK}/narration.m4a", "-filter_complex", f"[1:a]adelay={int(VOICE_START * 1000)}:all=1[a]", "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-t", f"{total:.3f}", f"{OUT_DIR}/align-overview.mp4")
    run("-i", COVER, "-vf", "scale=1280:-1", "-q:v", "3", f"{OUT_DIR}/align-overview-poster.jpg")
    run("-i", COVER, "-vf", "scale=-1:630,pad=1200:630:(ow-iw)/2:0:color=0x4b2a7b", "-q:v", "3", f"{OUT_DIR}/overview-og.jpg")

    def ts(x):
        m, s = divmod(x, 60)
        return f"{int(m):02d}:{s:06.3f}"
    vtt = ["WEBVTT", ""]
    for i, (a, b, text) in enumerate(cues, 1):
        vtt += [str(i), f"{ts(a + VOICE_START)} --> {ts(b + VOICE_START)}", text, ""]
    open(f"{OUT_DIR}/align-overview.vtt", "w").write("\n".join(vtt))
    print("final video_s:", round(duration(f"{OUT_DIR}/align-overview.mp4"), 2), "| size MB:", round(os.path.getsize(f"{OUT_DIR}/align-overview.mp4") / 1e6, 2))


asyncio.run(main())
