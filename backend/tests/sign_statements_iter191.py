# Helper (iter 191): give parent3 (mother) and parent4 (father) a signed, made-up Foundation Statement.
# Run: cd /app/backend && python tests/sign_statements_iter191.py
import sys

sys.path.insert(0, "/app/backend/tests")
import test_signing_amendments_iter186 as t  # noqa: E402

ST = f"{t.BASE_URL}/api/foundation-statement"


def sample(name, label):
    return {
        "parent_name": name, "child1_init": "AB", "child1_age": "7",
        "purpose": f"TEST {label}: I want AB to feel safe, loved and calm in both homes.",
        "vision": "TEST: AB grows up confident, curious and close to both parents.",
        "prio_consistency": True, "prio_routines": True, "commit_no_badmouth": True,
        "phone_age": "13", "curfew_school": "8:30 PM", "father_cost_share": "50", "mother_cost_share": "50",
        "sched_regular": "TEST: alternating weeks, exchange Friday after school.",
        "confirm_sign": True, "sig_typed": name, "signed_at": "2026-10-20T10:00:00+00:00",
    }


for email, name, label in (("parent3@test.com", "Jordan Parent", "Mother"), ("parent4@test.com", "Casey Parent", "Father")):
    s = t.login(email)
    cur = s.get(ST).json()["data"]
    if cur.get("signed_at") and cur.get("sig_typed"):
        s.put(ST, json={"data": dict(cur, signed_at="", confirm_sign=False)})
    r = s.put(ST, json={"data": sample(name, label)})
    print(email, r.status_code, r.json().get("signed"))
