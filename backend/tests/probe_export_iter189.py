# Probe (iter 189): compare parent1's raw DB data vs Download My Information export for safety leaks.
import os, re, json, asyncio, requests
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
load_dotenv("/app/backend/.env"); load_dotenv("/app/frontend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
PAT = re.compile(r"799[\s\-.]?7233|799-SAFE|thehotline|hotline", re.I)


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    u = await db.users.find_one({"email": "parent1@test.com"})
    uid = u["user_id"]
    print("uid", uid)
    for c in sorted(await db.list_collection_names()):
        n = 0; hits = 0
        async for d in db[c].find({"$or": [{"user_id": uid}, {"owner_id": uid}, {"parent_id": uid}]}):
            n += 1
            s = json.dumps(d, default=str)
            if PAT.search(s): hits += 1
        if n:
            print(f"DB {c}: rows={n} hotline_rows={hits}")
    print("nd_assessments total for uid:", await db.nd_assessments.count_documents({"$or": [{"user_id": uid}, {"owner_id": uid}]}))
    print("coach_messages flagged:", await db.coach_messages.count_documents({"user_id": uid, "safety_flag": True}))
    s = requests.Session()
    r = s.post(f"{BASE}/api/auth/login", json={"email": "parent1@test.com", "password": "TestPass123!"})
    tok = r.json().get("access_token") or r.json().get("token")
    if tok: s.headers["Authorization"] = f"Bearer {tok}"
    r = s.get(f"{BASE}/api/me/information")
    print("export status", r.status_code, len(r.text))
    t = r.text
    for m in PAT.finditer(t):
        print("LEAK:", t[max(0, m.start()-200):m.end()+100])
        break
    for kw in ["nd_assessments", "Neurodivergent", "threat", "tier", "safety_flag", "domestic", "abuse", "afraid", "violence"]:
        print(kw, t.count(kw))
    j = r.json()
    print("sections:", {k: len(v) if isinstance(v, list) else 1 for k, v in j["sections"].items()})
    if "coach_messages" in j["sections"]:
        print("coach sample:", json.dumps(j["sections"]["coach_messages"][:2])[:400])

asyncio.run(main())
