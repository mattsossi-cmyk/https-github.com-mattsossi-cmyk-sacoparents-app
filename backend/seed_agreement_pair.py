"""Test pair for the Co-Parenting Agreement: parent3@test.com (mother) + parent4@test.com (father) on joint case
SA-AGR-TEST01, both ready (safety check marked complete for the case, both Self Journeys complete).

Resets both Foundation Statements, the family's shared proposals and agreement, and both parents' in-app updates.
Run: cd /app/backend && python seed_agreement_pair.py   (parent3/parent4 come from seed_court_compare_pair)
"""
import asyncio
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

from case_safety import CASES, apply_update  # noqa: E402
from journey_summary_routes import CELEBRATIONS  # noqa: E402

CASE = "SA-AGR-TEST01"
PAIR = {"mother": "parent3@test.com", "father": "parent4@test.com"}


async def run(db=None):
    db = db if db is not None else AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    now = datetime.now(timezone.utc)
    uids = {}
    for role, email in PAIR.items():
        u = await db.users.find_one({"email": email}, {"_id": 0, "user_id": 1})
        if not u:
            raise SystemExit(f"{email} is missing: run seed_court_compare_pair first")
        uids[role] = u["user_id"]
    await db[CASES].update_one(
        {"case_id": CASE},
        {"$set": {"case_id": CASE, "created_at": now,
                  "parents": [{"user_id": uids["mother"], "role": "mother"}, {"user_id": uids["father"], "role": "father"}]}},
        upsert=True,
    )
    for uid in uids.values():
        await db[CELEBRATIONS].update_one({"user_id": uid}, {"$setOnInsert": {"celebrated_at": now.isoformat()}}, upsert=True)
        await db.foundation_statements.delete_many({"user_id": uid})
        await db.notifications.delete_many({"user_id": uid})
    await db.foundation_shares.delete_many({"family_id": CASE})
    await db.coparenting_agreements.delete_many({"family_id": CASE})
    await db.case_safety.delete_many({"case_id": CASE})
    await apply_update(db, {"case_id": CASE, "version": 1, "set_by": "default", "screening_offered": True})
    return {"case": CASE, **uids}


if __name__ == "__main__":
    print(asyncio.run(run()))
