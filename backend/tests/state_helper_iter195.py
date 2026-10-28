# Test helper: python state_helper_iter195.py <cmd...>  cmds: reseed | sign_mom | sign_dad | share_mom | unsj_mom
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import test_signing_amendments_iter186 as t  # noqa: E402
from journey_summary_routes import CELEBRATIONS  # noqa: E402

STMT = f"{t.BASE_URL}/api/foundation-statement"
for cmd in sys.argv[1:]:
    if cmd == "reseed":
        t.reseed()
    elif cmd == "sign_mom":
        print(t.login("parent3@test.com").put(STMT, json={"data": t.data("Morgan Mother", "Week on week off", "60")}).json()["signed"])
    elif cmd == "sign_dad":
        print(t.login("parent4@test.com").put(STMT, json={"data": t.data("Casey Father", "2-2-3 rotation", "90")}).json()["signed"])
    elif cmd == "share_mom":
        print(t.login("parent3@test.com").post(f"{t.BASE_URL}/api/foundation-statement/share").status_code)
    elif cmd == "unsj_mom":
        uid = t.db.users.find_one({"email": "parent3@test.com"})["user_id"]
        print(t.db[CELEBRATIONS].delete_one({"user_id": uid}).deleted_count)
    print("done", cmd)
