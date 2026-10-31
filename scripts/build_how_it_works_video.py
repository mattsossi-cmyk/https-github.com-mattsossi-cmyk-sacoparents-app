"""Adds the Shimmer voiceover + captions to the founder's "How it works" slideshow. Each script paragraph plays over its
matching slide; a slide is held on its still frame when the voice needs longer (the silent website slide is shortened).
Output: frontend/public/videos/how-it-works.mp4 / .vtt / -poster.jpg.
Run: python scripts/build_how_it_works_video.py  (needs EMERGENT_LLM_KEY in backend/.env)
"""
import asyncio
import hashlib
import os
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from dotenv import load_dotenv
from emergentintegrations.llm.openai import OpenAITextToSpeech

load_dotenv("/app/backend/.env")
SRC = Path("/app/scripts/video_sources/how-it-works-source.mp4")
OUT = Path("/app/frontend/public/videos")
CACHE = Path("/tmp/how_it_works_clips")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RATE, LEAD, GAP, PARA_GAP, TAIL, END_TAIL = 24000, 0.9, 0.35, 0.7, 1.0, 2.0

# Slide boundaries in the source (0.5s fade out / fade in around each).
BOUNDS = [0, 11, 19, 31, 43, 57, 67, 76, 90, 100, 106]
SHORTEN = {1: 4.0}  # the "Start at the website" slide has no narration
SCENES = [
    [["Welcome to SA CoParents.", "Here's how to use the app to focus on what your child needs, find common ground, "
      "and prepare for better agreements."]],
    [],
    [["Next, choose your path.", "Select Self Journey if you're starting on your own, or the Court Ordered Path if "
      "you've been referred by a court or legal professional."]],
    [["Work through the assessments to better understand your situation, your co-parenting relationship, and your "
      "child's needs.", "Begin with the Safety First check-in, explore your co-parenting options, and reflect on what "
      "matters most to your child."]],
    [["Your privacy depends on the path you choose."],
     ["In the Self Journey, your individual responses are intended for your personal reflection.",
      "Your co-parent does not automatically receive your answers.",
      "You decide whether to export or share your reports, subject to applicable privacy and safety safeguards."],
     ["In the Court Ordered Path, each parent completes assessments separately.",
      "Parents do not see each other's individual answers.",
      "Authorized professionals may access assessment information to prepare and review alignment reports, subject "
      "to the platform's permissions and applicable court requirements."],
     ["A court referral does not mean your co-parent receives unrestricted access to your private responses.",
      "However, information included in an authorized professional report may be shared with the court or other "
      "authorized recipients."],
     ["Privacy is not the same as legal confidentiality or privilege.",
      "Information may be subject to applicable law, court orders, and required disclosures.",
      "Review the privacy notices before entering sensitive information."]],
    [["Need help writing a difficult message?", "Use the Communication Builder or BIFF Tool to create messages that "
      "are brief, informative, friendly, and firm."]],
    [["As you progress through your Self Journey, develop your Child-Focused Foundation Statement.",
      "Where appropriate, two parents' Foundation Statements can help identify shared goals and create a "
      "Co-Parenting Agreement."],
     ["For court-referred cases, SA CoParents Align helps authorized professionals compare separate parent "
      "perspectives, identify areas of agreement and disagreement, and explore options and resources to meet "
      "children's needs."],
     ["When you're ready, review your report and use PDF Export to save a copy or share it with an authorized "
      "professional."]],
    [["Your safety comes first.", "If you need to leave the app quickly, use Quick Exit.",
      "If you're in immediate danger, call 911.",
      "For confidential domestic violence support, call 1-800-799-7233 or text START to 88788."]],
    [["SA CoParents provides educational information and communication tools, not legal, medical, or mental-health "
      "advice.", "Consult a qualified professional about your individual circumstances."]],
    [["Two parents.", "Different perspectives.", "One shared goal: meeting the needs of their child."],
     ["SA CoParents — Alignment Before Agreement."],
     ["Get started today at sacoparentsapp.online."]],
]
SPOKEN = [(r"sacoparentsapp\.online", "S A co-parents app dot online"), (r"SA CoParents", "S.A. Co-Parents"),
          (r"\bBIFF\b", "Biff"), (r"\b911\b", "9 1 1"), (r"1-800-799-7233", "1 800, 7 9 9, 72 33"),
          (r"\b88788\b", "8 8 7 8 8"), (r" — ", ". ")]


def spoken(text):
    for pattern, said in SPOKEN:
        text = re.sub(pattern, said, text)
    return text


async def pcm(tts, text):
    CACHE.mkdir(exist_ok=True)
    key = CACHE / (hashlib.sha1(text.encode()).hexdigest()[:16] + ".mp3")
    if not key.exists():
        key.write_bytes(await tts.generate_speech(text=spoken(text), model="tts-1-hd", voice="shimmer", speed=0.95))
    raw = subprocess.run([FFMPEG, "-loglevel", "error", "-i", str(key), "-f", "s16le", "-ac", "1", "-ar", str(RATE),
                          "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16)


def stamp(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:06.3f}"


def cues(text, start, end):
    """One caption per sentence; long ones split at the comma nearest the middle."""
    if len(text) <= 90 or ", " not in text:
        return [(start, end, text)]
    mid = min((m.end() for m in re.finditer(", ", text)), key=lambda i: abs(i - len(text) / 2))
    cut = start + (end - start) * mid / len(text)
    return [(start, cut, text[:mid].strip()), (cut, end, text[mid:].strip())]


async def main():
    tts = OpenAITextToSpeech(api_key=os.environ["EMERGENT_LLM_KEY"])
    clips = [[[await pcm(tts, s) for s in para] for para in scene] for scene in SCENES]
    deltas, plan, offset = [], [], 0.0
    for k, scene in enumerate(SCENES):
        orig = BOUNDS[k + 1] - BOUNDS[k]
        t, placed = LEAD, []
        for p, para in enumerate(scene):
            for s, text in enumerate(para):
                if placed:
                    t += PARA_GAP if s == 0 else GAP
                length = len(clips[k][p][s]) / RATE
                placed.append((t, clips[k][p][s], text, length))
                t += length
        need = t + (END_TAIL if k == len(SCENES) - 1 else TAIL) if placed else 0
        scene_len = SHORTEN.get(k, max(orig, need))
        deltas.append(scene_len - orig)
        plan += [(offset + BOUNDS[k] + a, c, txt, ln) for a, c, txt, ln in placed]
        offset += scene_len - orig
    total = BOUNDS[-1] + offset

    audio = np.zeros(int((total + 1) * RATE), dtype=np.int32)
    for at, clip, _, _ in plan:
        i = int(at * RATE)
        audio[i:i + len(clip)] += clip
    wav = CACHE / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(np.clip(audio, -32768, 32767).astype(np.int16).tobytes())

    holds = [BOUNDS[k + 1] - 0.6 for k in range(len(SCENES))]
    parts, starts = [], [0.0] + holds
    for k, hold in enumerate(holds):
        d = deltas[k]
        end = hold + min(d, 0)
        pad = f",tpad=stop_mode=clone:stop_duration={d:.3f}" if d > 0 else ""
        parts.append(f"[0:v]trim=start={starts[k]:.3f}:end={end:.3f},setpts=PTS-STARTPTS,fps=30{pad}[v{k}]")
    parts.append(f"[0:v]trim=start={holds[-1]:.3f},setpts=PTS-STARTPTS[v{len(holds)}]")
    n = len(holds) + 1
    graph = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[v]"
    mp4 = OUT / "how-it-works.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(SRC), "-i", str(wav), "-filter_complex", graph,
                    "-map", "[v]", "-map", "1:a", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium",
                    "-tune", "stillimage", "-crf", "23", "-r", "30", "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                    "-movflags", "+faststart", str(mp4)], check=True)

    vtt = ["WEBVTT", ""]
    for at, _, text, length in plan:
        for a, b, line in cues(text, at, at + length):
            vtt += [f"{stamp(a)} --> {stamp(b)}", line, ""]
    (OUT / "how-it-works.vtt").write_text("\n".join(vtt))
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", "5", "-i", str(SRC), "-frames:v", "1",
                    "-vf", "scale=1280:-2", "-q:v", "3", str(OUT / "how-it-works-poster.jpg")], check=True)
    print(f"{total:.1f}s", mp4.stat().st_size // 1024, "KB", "deltas", [round(d, 1) for d in deltas])


if __name__ == "__main__":
    asyncio.run(main())
