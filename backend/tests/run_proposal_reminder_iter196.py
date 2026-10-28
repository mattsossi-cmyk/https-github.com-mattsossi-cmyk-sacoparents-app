# Helper: backdate SA-AGR-TEST01 agreement 8 days and run the proposal reminder job with a fake email sender
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402
from amendment_reminders import send_proposal_reminders  # noqa: E402

sent = []


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    r = await db.coparenting_agreements.update_one(
        {"family_id": "SA-AGR-TEST01"},
        {"$set": {"started_at": datetime.now(timezone.utc) - timedelta(days=8)}, "$unset": {"proposals_reminded": ""}})
    print("backdated", r.modified_count)
    print("run1", await send_proposal_reminders(db, send_email=lambda *a, **k: sent.append((a, k))))
    print("run2", await send_proposal_reminders(db, send_email=lambda *a, **k: sent.append((a, k))))
    print("emails", sent)

asyncio.run(main())
