"""One-off: caption the judge walkthrough video with whisper-1 (segment timestamps) -> WebVTT + JSON for the on-page transcript."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

AUDIO = sys.argv[1] if len(sys.argv) > 1 else "/tmp/vid/judge_audio.mp3"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/vid/judge-walkthrough"


def _ts(sec: float) -> str:
    m, s = divmod(max(0.0, sec), 60)
    return f"{int(m):02d}:{s:06.3f}"


async def main() -> None:
    from emergentintegrations.llm.openai import OpenAISpeechToText
    stt = OpenAISpeechToText(api_key=os.environ["EMERGENT_LLM_KEY"])
    with open(AUDIO, "rb") as f:
        resp = await stt.transcribe(file=f, model="whisper-1", response_format="verbose_json", language="en", temperature=0.0,
                                    timestamp_granularities=["segment"],
                                    prompt="SA CoParents Align Judicial Portal walkthrough: sign in, choose the professional, case information, assessments, family violence and safety, parents, submit, case sent.")
    def _g(s, k):
        return s[k] if isinstance(s, dict) else getattr(s, k)
    segs = [{"start": float(_g(s, "start")), "end": float(_g(s, "end")), "text": str(_g(s, "text")).strip()} for s in (resp.segments or [])]
    lines = ["WEBVTT", ""]
    for i, s in enumerate(segs, 1):
        lines += [str(i), f"{_ts(s['start'])} --> {_ts(s['end'])}", s["text"], ""]
    with open(OUT + ".vtt", "w") as f:
        f.write("\n".join(lines))
    with open(OUT + ".json", "w") as f:
        json.dump({"text": resp.text, "segments": segs}, f, indent=1)
    print(len(segs), "segments;", len(resp.text), "chars")


if __name__ == "__main__":
    asyncio.run(main())
