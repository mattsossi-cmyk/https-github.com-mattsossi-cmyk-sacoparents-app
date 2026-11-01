"""Under-a-minute teaser of the overview: 7 strongest narration lines (cached sage segments from make_narrated_overview.py)
over matching slides of the owner's silent source video, River Walk cover card first. Outputs (burned-in white captions):
frontend/public/align-teaser-landscape.mp4 (1920x1080) and align-teaser-vertical.mp4 (1080x1920), plus align-teaser.vtt.
Usage: python3 make_teaser.py [source.mp4]   (needs /tmp/vid/work_v2/segNN.mp3 — rerun make_narrated_overview.py first if /tmp was wiped)"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(__file__))
import make_social_cuts as sc  # noqa: E402

FF, run, duration = sc.FF, sc.run, sc.duration
SRC = sys.argv[1] if len(sys.argv) > 1 else "/tmp/vid/overview.mp4"
SEGS = "/tmp/vid/work_v2"
WORK = "/tmp/vid/teaser"
PUB = "/app/frontend/public"
COVER = f"{PUB}/align-overview-cover.jpg"
os.makedirs(WORK, exist_ok=True)
GAP, INTRO, VOICE_START, END_HOLD = 0.6, 3.0, 2.4, 1.5  # voice starts as the cover card fades so the first caption never sits over the artwork

# (narration segment index, source clip start, source clip end) — clip is stretched/compressed to the narration slot, then padded by cloning the last frame
PLAN = [
    (0, 2.0, 8.0),     # title animation — "turns two individual perspectives into child-focused alignment"
    (2, 14.0, 20.0),   # "Align is not about more assessments" slide
    (4, 35.0, 43.0),   # Venn "Where the two perspectives meet" — "start where the parents already agree"
    (6, 51.5, 57.0),   # "Nothing is automatic"
    (9, 8.0, 14.0),    # "Two parents. Two perspectives. One child at the center."
    (10, 74.0, 77.5),  # "Help the child see both parents show up" appears
    (11, 77.5, 85.0),  # final CTA with URL
]
SCRIPT = sc.cues(f"{PUB}/align-overview.vtt")  # same text as the main video's captions, indexed like SEGS


def main():
    # audio: silence(VOICE_START) + seg + gap ... ; first slot starts inside the cover card
    run("-f", "lavfi", "-t", str(GAP), "-i", "anullsrc=r=24000:cl=mono", f"{WORK}/gap.mp3")
    run("-f", "lavfi", "-t", str(VOICE_START), "-i", "anullsrc=r=24000:cl=mono", f"{WORK}/lead.mp3")
    lst, cues, t = [f"file '{WORK}/lead.mp3'"], [], VOICE_START
    slots = []
    for seg, a, b in PLAN:
        d = duration(f"{SEGS}/seg{seg:02d}.mp3")
        cues.append((t, t + d, SCRIPT[seg][2]))
        lst += [f"file '{SEGS}/seg{seg:02d}.mp3'", f"file '{WORK}/gap.mp3'"]
        slots.append(d + GAP)
        t += d + GAP
    open(f"{WORK}/alist.txt", "w").write("\n".join(lst))
    run("-f", "concat", "-safe", "0", "-i", f"{WORK}/alist.txt", "-c:a", "aac", "-b:a", "96k", f"{WORK}/narration.m4a")
    total = t + END_HOLD
    # picture: cover card, then one clip per slot; the first clip is shortened by the part of the cover the voice already covers
    run("-loop", "1", "-t", str(INTRO), "-i", COVER, "-vf", "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,zoompan=z='min(zoom+0.0008,1.06)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1920x1080:fps=30,fade=t=in:st=0:d=0.4,fade=t=out:st=2.6:d=0.4",
        "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-an", f"{WORK}/c00.mp4")
    parts = [f"file '{WORK}/c00.mp4'"]
    for i, ((seg, a, b), slot) in enumerate(zip(PLAN, slots), 1):
        want = slot - (INTRO - VOICE_START) if i == 1 else slot
        if i == len(PLAN):
            want += END_HOLD
        clip = b - a
        factor = min(max(want / clip, 0.85), 1.35)
        pad = max(0.0, want - clip * factor)
        vf = f"trim={a}:{b},setpts=PTS-STARTPTS," + (f"tpad=stop_mode=clone:stop_duration={pad / factor:.3f}," if pad > 0.05 else "") + f"setpts={factor:.5f}*PTS,fade=t=in:st=0:d=0.3"
        run("-i", SRC, "-filter:v", vf, "-r", "30", "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p", "-an", "-t", f"{want:.3f}", f"{WORK}/c{i:02d}.mp4")
        parts.append(f"file '{WORK}/c{i:02d}.mp4'")
    open(f"{WORK}/vlist.txt", "w").write("\n".join(parts))
    run("-f", "concat", "-safe", "0", "-i", f"{WORK}/vlist.txt", "-i", f"{WORK}/narration.m4a", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
        "-movflags", "+faststart", "-t", f"{total:.3f}", f"{WORK}/teaser.mp4")

    def ts(x):
        m, s = divmod(x, 60)
        return f"{int(m):02d}:{s:06.3f}"
    vtt = ["WEBVTT", ""]
    for i, (a, b, text) in enumerate(cues, 1):
        vtt += [str(i), f"{ts(a)} --> {ts(b)}", text, ""]
    open(f"{WORK}/teaser.vtt", "w").write("\n".join(vtt))
    print("teaser_s:", round(duration(f"{WORK}/teaser.mp4"), 2), flush=True)
    for fmt in (("landscape", "vertical", "facebook")):
        out = f"{PUB}/align-teaser-{fmt}.mp4"
        if os.path.exists(out):
            os.remove(out)
        sc.build(fmt, "white", "standard", src=f"{WORK}/teaser.mp4", vtt=f"{WORK}/teaser.vtt", out=out)
    shutil.copy(f"{WORK}/teaser.vtt", f"{PUB}/align-teaser.vtt")


main()
