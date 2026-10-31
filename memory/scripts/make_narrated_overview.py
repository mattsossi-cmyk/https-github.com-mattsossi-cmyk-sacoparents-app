"""One-off: narrate the dashboard overview video with OpenAI tts-1 (voice sage) via the Emergent key, slow the video to match, mux, write VTT captions."""
import asyncio
import json
import os
import subprocess
import sys

import imageio_ffmpeg
from dotenv import dotenv_values

FF = imageio_ffmpeg.get_ffmpeg_exe()
KEY = dotenv_values("/app/backend/.env")["EMERGENT_LLM_KEY"]
SRC = "/tmp/vid/overview.mp4"
OUT_DIR = "/app/frontend/public"
WORK = "/tmp/vid/work"
os.makedirs(WORK, exist_ok=True)

SCRIPT = [
    "SA CoParents Align turns two individual perspectives into child-focused alignment, built for San Antonio family professionals.",
    "Every family case on your desk starts with two parents, two separate stories, and one child at the center.",
    "Align isn’t about adding more assessments. It’s about making both perspectives useful.",
    "Here’s how it works. You invite each parent privately. Each completes their own assessment, without seeing the other’s answers. Align maps shared ground, differences, and child-focused issues. You review, edit, and certify every section. Then options and resources go only to authorized recipients.",
    "Instead of starting with positions, you start where the parents already agree, without assigning blame or deciding who is right.",
    "Joint Reports cover eight subjects, from communication and high-conflict parenting to medical, educational, and safety needs. You can also combine them into one Complete Alignment Report.",
    "And nothing is automatic. The professional stays in control from start to finish.",
    "Mediators, attorneys, therapists, and parenting coordinators manage the case. Courts can refer and track it. Parents reflect privately in the SA CoParents App.",
    "These are self-reported perspectives, not verdicts. Align gives no legal advice, therapy, or custody evaluations.",
    "Two parents. Different perspectives. One shared responsibility: meeting their child’s needs.",
    "SA CoParents Align — Alignment Before Agreement.",
    "Discover how different perspectives can become a foundation for child-focused solutions.",
    "Create your free professional account at sacoparentsalign.com.",
]
GAP = 0.7  # seconds of silence between paragraphs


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
            audio = await tts.generate_speech(text=text.replace("sacoparentsalign.com", "S A co-parents align dot com"), model="tts-1", voice="sage")
            open(mp3, "wb").write(audio)
        segs.append((text, mp3, duration(mp3)))
    # concat with gaps; build VTT cues as we go
    run("-f", "lavfi", "-t", str(GAP), "-i", "anullsrc=r=24000:cl=mono", f"{WORK}/gap.mp3")
    lst, cues, t = [], [], 0.5
    lst.append(f"file '{WORK}/gap.mp3'")  # small lead-in
    for text, mp3, d in segs:
        cues.append((t, t + d, text))
        lst.append(f"file '{mp3}'")
        lst.append(f"file '{WORK}/gap.mp3'")
        t += d + GAP
    open(f"{WORK}/list.txt", "w").write("\n".join(lst))
    run("-f", "concat", "-safe", "0", "-i", f"{WORK}/list.txt", "-c:a", "aac", "-b:a", "96k", f"{WORK}/narration.m4a")
    narr = duration(f"{WORK}/narration.m4a")
    vid = duration(SRC)
    factor = narr / vid
    print(json.dumps({"video_s": vid, "narration_s": round(narr, 2), "slow_factor": round(factor, 3)}))
    run("-i", SRC, "-i", f"{WORK}/narration.m4a", "-filter:v", f"setpts={factor:.5f}*PTS", "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", f"{OUT_DIR}/align-overview.mp4")
    run("-ss", "3", "-i", f"{OUT_DIR}/align-overview.mp4", "-frames:v", "1", "-vf", "scale=1280:-1", "-q:v", "3", f"{OUT_DIR}/align-overview-poster.jpg")

    def ts(x):
        m, s = divmod(x, 60)
        return f"{int(m):02d}:{s:06.3f}"
    vtt = ["WEBVTT", ""]
    for i, (a, b, text) in enumerate(cues, 1):
        vtt += [str(i), f"{ts(a)} --> {ts(b)}", text, ""]
    open(f"{OUT_DIR}/align-overview.vtt", "w").write("\n".join(vtt))
    print("final video_s:", round(duration(f"{OUT_DIR}/align-overview.mp4"), 2), "| size MB:", round(os.path.getsize(f"{OUT_DIR}/align-overview.mp4") / 1e6, 2))


asyncio.run(main())
