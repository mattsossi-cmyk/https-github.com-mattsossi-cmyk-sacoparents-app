"""Adds the Shimmer voiceover + captions to the founder's "How it works" slideshow. Each script paragraph plays over its
matching slide; a slide is held on its still frame when the voice needs longer (the silent website slide is shortened).
Opens on the founder's soccer picture (gentle zoom) with the welcome; it is also the cover. Two slides drawn by
build_how_it_works_slides.py (Foundation Statement, SA CoParents Align) sit before "Review & share".
Output: frontend/public/videos/how-it-works.mp4 / .vtt / -poster.jpg.
Run: python scripts/build_how_it_works_slides.py && python scripts/build_how_it_works_video.py  (EMERGENT_LLM_KEY)
"""
import asyncio
import hashlib
import json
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
SOURCES = Path("/app/scripts/video_sources")
SRC = SOURCES / "how-it-works-source.mp4"
OUT = Path("/app/frontend/public/videos")
CACHE = Path("/tmp/how_it_works_clips")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RATE, LEAD, GAP, PARA_GAP, TAIL, END_TAIL, FADE = 24000, 0.9, 0.35, 0.7, 1.0, 2.0, 0.5

# Original slide boundaries (each slide fades in from black and out to black over 0.5s).
BOUNDS = [0, 11, 19, 31, 43, 57, 67, 76, 90, 100, 106]
SHORT = {0: 3.5, 1: 3.5}  # the title and "Start at the website" slides have no narration
OPENING = SOURCES / "how-it-works-opening.png"
IMAGES = {"opening": OPENING, "foundation": SOURCES / "how-it-works-slide-foundation.png",
          "align": SOURCES / "how-it-works-slide-align.png"}
SCENES = [
    ("opening", [["Welcome to SA CoParents.", "Here's how to use the app to focus on what your child needs, find "
                  "common ground, and prepare for better agreements."]]),
    (0, []),
    (1, []),
    (2, [["Next, choose your path.", "Select Self Journey if you're starting on your own, or the Court Ordered Path "
          "if you've been referred by a court or legal professional."]]),
    (3, [["Work through the assessments to better understand your situation, your co-parenting relationship, and "
          "your child's needs.", "Begin with the Safety First check-in, explore your co-parenting options, and "
          "reflect on what matters most to your child."]]),
    (4, [["Your privacy depends on the path you choose."],
         ["In the Self Journey, your individual responses are intended for your personal reflection.",
          "Your co-parent does not automatically receive your answers.",
          "You decide whether to export or share your reports, subject to applicable privacy and safety safeguards."],
         ["In the Court Ordered Path, each parent completes assessments separately.",
          "Parents do not see each other's individual answers.",
          "Authorized professionals may access assessment information to prepare and review alignment reports, "
          "subject to the platform's permissions and applicable court requirements."],
         ["A court referral does not mean your co-parent receives unrestricted access to your private responses.",
          "However, information included in an authorized professional report may be shared with the court or other "
          "authorized recipients."],
         ["Privacy is not the same as legal confidentiality or privilege.",
          "Information may be subject to applicable law, court orders, and required disclosures.",
          "Review the privacy notices before entering sensitive information."]]),
    (5, [["Need help writing a difficult message?", "Use the Communication Builder or BIFF Tool to create messages "
          "that are brief, informative, friendly, and firm."]]),
    ("foundation", [["As you progress through your Self Journey, develop your Child-Focused Foundation Statement.",
                     "Where appropriate, two parents' Foundation Statements can help identify shared goals and create "
                     "a Co-Parenting Agreement."]]),
    ("align", [["For court-referred cases, SA CoParents Align helps authorized professionals compare separate parent "
                "perspectives, identify areas of agreement and disagreement, and explore options and resources to "
                "meet children's needs."]]),
    (6, [["When you're ready, review your report and use PDF Export to save a copy or share it with an authorized "
          "professional."]]),
    (7, [["Your safety comes first.", "If you need to leave the app quickly, use Quick Exit.",
          "If you're in immediate danger, call 911.",
          "For confidential domestic violence support, call 1-800-799-7233 or text START to 88788."]]),
    (8, [["SA CoParents provides educational information and communication tools, not legal, medical, or "
          "mental-health advice.", "Consult a qualified professional about your individual circumstances."]]),
    (9, [["Two parents.", "Different perspectives.", "One shared goal: meeting the needs of their child."],
         ["SA CoParents — Alignment Before Agreement."],
         ["Get started today at sacoparentsapp.online."]]),
]
SPOKEN = [(r"sacoparentsapp\.online", "S A co-parents app dot online"), (r"SA CoParents", "S.A. Co-Parents"),
          (r"\bBIFF\b", "Biff"), (r"\b911\b", "9 1 1"), (r"1-800-799-7233", "1 800, 7 9 9, 72 33"),
          (r"\b88788\b", "8 8 7 8 8"), (r" — ", ". ")]
LAST = len(SCENES) - 1
# Chapter buttons under the player: scene -> (id, label). Written for the frontend on every build.
CHAPTERS = {2: ("path", "Pick your path"), 3: ("assessments", "Assessments"), 4: ("privacy", "Privacy"),
            5: ("messages", "Calmer messages"), "foundation": ("foundation", "Foundation Statement"),
            7: ("safety", "Safety")}
CHAPTERS_JSON = Path("/app/frontend/src/components/howItWorks/chapters.json")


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


def layout(paras, clips):
    """Sentence start times within a scene, and how long the voice needs."""
    t, placed = LEAD, []
    for p, para in enumerate(paras):
        for s, text in enumerate(para):
            if placed:
                t += PARA_GAP if s == 0 else GAP
            placed.append((t, clips[p][s], text))
            t += len(clips[p][s]) / RATE
    return placed, t


def video_parts(scene, length, inputs):
    """Filter chains for one scene: an original slide (held or shortened on its still frame) or a drawn slide."""
    fmt = "fps=30,setsar=1,format=yuv420p"
    fades = f"fade=t=in:st=0:d={FADE},fade=t=out:st={length - FADE:.3f}:d={FADE}"
    if isinstance(scene, str):
        inputs += ["-loop", "1", "-framerate", "30", "-t", f"{length:.3f}", "-i", str(IMAGES[scene])]
        i = len(inputs) // 8
        if scene != "opening":
            return [f"[{i}:v]{fmt},{fades}"]
        frames = int(length * 30)
        zoom = (f"zoompan=z='1+0.05*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=30")
        return [f"[{i}:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,{zoom},{fmt},{fades}"]
    start, end = BOUNDS[scene], BOUNDS[scene + 1]
    hold, extra = end - 0.6, length - (end - start)
    pad = f",tpad=stop_mode=clone:stop_duration={extra:.3f}" if extra > 0 else ""
    fade_in = f",fade=t=in:st=0:d={FADE}" if scene == 0 else ""  # now follows the opening picture
    return [f"[0:v]trim=start={start}:end={hold + min(extra, 0):.3f},setpts=PTS-STARTPTS,{fmt}{pad}{fade_in}",
            f"[0:v]trim=start={hold:.3f}:end={end},setpts=PTS-STARTPTS,{fmt}"]


async def main():
    tts = OpenAITextToSpeech(api_key=os.environ["EMERGENT_LLM_KEY"])
    plan, chains, inputs, at, chapters = [], [], [], 0.0, []
    for n, (scene, paras) in enumerate(SCENES):
        if scene in CHAPTERS:
            chapters.append({"id": CHAPTERS[scene][0], "label": CHAPTERS[scene][1], "start": round(at + 0.3, 1)})
        clips = [[await pcm(tts, s) for s in para] for para in paras]
        placed, need = layout(paras, clips)
        need += END_TAIL if n == LAST else TAIL
        orig = 0 if isinstance(scene, str) else BOUNDS[scene + 1] - BOUNDS[scene]
        length = SHORT.get(scene, max(orig, need if placed else 0)) if not isinstance(scene, str) else need
        plan += [(at + t, c, txt) for t, c, txt in placed]
        chains += video_parts(scene, length, inputs)
        at += length
    total = at

    audio = np.zeros(int((total + 1) * RATE), dtype=np.int32)
    for t, clip, _ in plan:
        i = int(t * RATE)
        audio[i:i + len(clip)] += clip
    wav = CACHE / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(np.clip(audio, -32768, 32767).astype(np.int16).tobytes())

    graph = ";".join(f"{c}[v{k}]" for k, c in enumerate(chains))
    graph += ";" + "".join(f"[v{k}]" for k in range(len(chains))) + f"concat=n={len(chains)}:v=1:a=0[v]"
    audio_in = len(inputs) // 8 + 1
    mp4, partial = OUT / "how-it-works.mp4", OUT / ".how-it-works.partial.mp4"  # swapped in only when complete
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(SRC), *inputs, "-i", str(wav),
                    "-filter_complex", graph, "-map", "[v]", "-map", f"{audio_in}:a", "-t", f"{total:.2f}",
                    "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "23", "-r", "30",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", "-f", "mp4", str(partial)],
                   check=True)
    os.replace(partial, mp4)

    vtt = ["WEBVTT", ""]
    for t, clip, text in plan:
        for a, b, line in cues(text, t, t + len(clip) / RATE):
            vtt += [f"{stamp(a)} --> {stamp(b)}", line, ""]
    (OUT / "how-it-works.vtt").write_text("\n".join(vtt))
    CHAPTERS_JSON.write_text(json.dumps(chapters, indent=2) + "\n")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(OPENING), "-frames:v", "1",
                    "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720", "-q:v", "3",
                    str(OUT / "how-it-works-poster.jpg")], check=True)
    print(f"{total:.1f}s", mp4.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    asyncio.run(main())
