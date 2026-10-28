"""Preview test run: sends ONLY the two test parents' shared proposals (never the private statement) to the preview API,
each with its own token.

Run:  cd /app/backend && python scripts/preview_submit_test.py
Sends a made-up TEST statement for each role (never a saved statement, never real family details).
Only agreement_logic.SHARED_FIELDS leave (same as the in-app Send button).
Prints only the request format and HTTP status per parent, plus the preview's short reply with any key hidden.
"""
import asyncio
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

import agreement_logic as logic  # noqa: E402
from preview_submit import ENV_KEYS, configured, submit_statement  # noqa: E402
from preview_submit_routes import proposals  # noqa: E402

ROLES = ("mother", "father")


def sample(role: str) -> dict:
    label = "Mother" if role == "mother" else "Father"
    return {
        "parent_name": f"TEST {label}", "child1_init": "T.E.", "child1_age": "9",
        "purpose": "TEST private: stays in the account.", "commit_no_badmouth": True, "commit_no_messenger": True,
        "phone_age": "13", "curfew_school": "8:30 PM", "father_cost_share": "50", "mother_cost_share": "50",
        "review_months": "12", "ptg_c1_goal": "TEST: reading at grade level and one after-school activity.",
        "sched_regular": "TEST: alternating weeks, exchange Friday after school.",
        "confirm_sign": True, "sig_typed": f"TEST {label}", "signed_at": datetime.now(timezone.utc).isoformat(),
    }


async def main() -> int:
    if not configured():
        print("Missing:", ", ".join(k for k in ENV_KEYS if not os.environ.get(k)))
        return 1
    if not os.environ["PREVIEW_ENDPOINT"].strip().lower().startswith("https://"):
        print("PREVIEW_ENDPOINT is not an https web address. Nothing was sent.")
        return 1
    failed = 0
    for role in ROLES:
        body = proposals(sample(role))
        assert set(body["answers"]) <= set(logic.SHARED_FIELDS)
        res = await submit_statement(role, body)
        failed += not res["ok"]
        print(f"{role}: TEST sample proposals ({len(body['answers'])} answers) -> ok={res['ok']} format={res['format']} "
              f"attempts={res['attempts']}")
        print(f"  reply: {res['reply'][:200]}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
