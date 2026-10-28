# Helper (iter 189): toggle a test Hold on SA-AGR-TEST01, or save a mediator outcome on the schedule topic.
import os, sys, asyncio
sys.path.insert(0, "/app/backend/tests")
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
mode = sys.argv[1]


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if mode == "hold_on":
        await db.agreement_holds.update_one({"case_id": "SA-AGR-TEST01"}, {"$set": {"case_id": "SA-AGR-TEST01", "active": True}}, upsert=True)
    elif mode == "hold_off":
        await db.agreement_holds.delete_many({"case_id": "SA-AGR-TEST01"})
    print(mode, "holds now:", await db.agreement_holds.count_documents({"case_id": "SA-AGR-TEST01"}))

if mode == "outcome":
    import test_signing_amendments_iter186 as t
    mom = t.login("parent3@test.com")
    r = t.act(mom, action="outcome", section="schedule", text=t.OUTCOME)
    print("outcome", r.status_code, r.text[:200])
    print("status", mom.get(t.A).json().get("status"), mom.get(t.A).json().get("version"))
else:
    asyncio.run(main())
