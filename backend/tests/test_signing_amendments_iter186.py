# Signing what's agreed + mediator topics + amendments + hold after signing (iter 186)
import io
import os
import subprocess

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
A = f"{BASE_URL}/api/coparenting-agreement"
CASE = "SA-AGR-TEST01"
PW = "TestPass123!"
ENV = dict(ln.strip().split("=", 1) for ln in open("/app/backend/.env") if "=" in ln)
db = MongoClient(ENV["MONGO_URL"].strip('"'))[ENV["DB_NAME"].strip('"')]
READY = "Your agreement is ready to sign"
CO_SIGNED = "Your co-parent has signed \u2014 your signature is needed"
CHANGED = "The agreement changed, please review and sign again"
SIGNED = "Your agreement is signed"
AMEND_READY = "An amendment is ready to sign"
OUTCOME = "TEST outcome: alternate weeks, exchange Friday at school."
SAVED = {}


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("token") or (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def reseed():
    subprocess.run(["python", "seed_agreement_pair.py"], cwd="/app/backend", check=True, capture_output=True)
    db.agreement_holds.delete_many({"case_id": CASE})
    db.agreement_hold_log.delete_many({"case_id": CASE})


@pytest.fixture(scope="module", autouse=True)
def seeded():
    reseed()
    yield
    reseed()


@pytest.fixture(scope="module")
def mom():
    return login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return login("parent4@test.com")


def data(name, sched, reloc):
    return {"parent_name": name, "child1_init": "AB", "child1_age": "7", "phone_age": "13", "commit_no_badmouth": True,
            "sched_regular": sched, "relocation_notice_days": reloc, "holidays_plan": "Alternate holidays",
            "purpose": "TEST_PRIVATE_purpose", "confirm_sign": True, "sig_typed": name, "signed_at": "2026-01-10T10:00:00Z"}


def act(s, **p):
    return s.post(f"{A}/actions", json=p)


def unread(s):
    items = s.get(f"{BASE_URL}/api/notifications/me").json()["items"]
    return [i["message"] for i in items if not i["read"]]


def read_all(*ss):
    for s in ss:
        s.post(f"{BASE_URL}/api/notifications/me/read")


def pdf_text(b):
    from pypdf import PdfReader
    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(b)).pages)


class TestSigningAmendments:
    def test_01_share_and_settle_all_but_two_topics(self, mom, dad):
        assert mom.put(f"{BASE_URL}/api/foundation-statement", json={"data": data("Morgan Mother", "Week on week off", "60")}).json()["signed"]
        assert dad.put(f"{BASE_URL}/api/foundation-statement", json={"data": data("Casey Father", "2-2-3 rotation", "90")}).json()["signed"]
        assert mom.post(f"{BASE_URL}/api/foundation-statement/share").status_code == 200
        assert dad.post(f"{BASE_URL}/api/foundation-statement/share").status_code == 200
        view = dad.get(A).json()
        skip = {d["id"] for sec in view["sections"] if sec["id"] in ("schedule", "relocation") for d in sec["items"] if "id" in d}
        for iid, it in view["agreement"]["items"].items():
            a = it["accepted"]
            if iid in skip or (a["mother"] and a["father"]):
                continue
            if a["father"]:
                r = act(mom, action="accept", id=iid)
            elif a["mother"]:
                r = act(dad, action="accept", id=iid)
            elif it.get("options"):
                r = act(dad, action="use_option", id=iid, fromRole="mother")
            else:
                assert act(dad, action="propose", id=iid, leaveOut=True).status_code == 200
                r = act(mom, action="accept", id=iid)
            assert r.status_code == 200, (iid, r.text)
        v = mom.get(A).json()
        assert v["sectionStatus"]["schedule"] == "open" and v["sectionStatus"]["relocation"] == "open"
        assert v["signing"]["ready"] is False
        assert act(mom, action="sign", name="Morgan Mother", version=v["agreement"]["version"]).status_code == 400

    def test_02_mark_two_for_mediator_ready(self, mom, dad):
        read_all(mom, dad)
        assert act(mom, action="mediator", section="schedule", on=True).status_code == 200
        assert act(dad, action="mediator", section="schedule", on=False).status_code == 400  # only the marker unmarks
        assert act(dad, action="mediator", section="children", on=True).status_code == 400
        r = act(dad, action="mediator", section="relocation", on=True)
        assert r.status_code == 200, r.text
        g = r.json()["signing"]
        assert g["ready"] is True and g["note"] == "2 topics are still being worked out and may be added later by amendment."
        assert READY in unread(mom) and READY in unread(dad)

    def test_03_sign_then_clause_changes_clears_both(self, mom, dad):
        v = mom.get(A).json()["agreement"]["version"]
        read_all(mom, dad)
        r = act(mom, action="sign", name="Morgan Mother", version=v)
        assert r.status_code == 200 and r.json()["agreement"]["signatures"]["mother"], r.text
        assert CO_SIGNED in unread(dad)
        read_all(mom, dad)
        r = act(dad, action="propose", id="phone_age", value="15")
        assert r.status_code == 200, r.text
        assert r.json()["agreement"]["signatures"] == {"mother": None, "father": None}
        assert CHANGED in unread(mom) and CHANGED in unread(dad)
        assert act(mom, action="accept", id="phone_age").status_code == 200

    def test_04_sign_with_two_mediator_topics_pdf_count_only(self, mom, dad):
        v = mom.get(A).json()["agreement"]["version"]
        read_all(mom, dad)
        assert act(mom, action="sign", name="Morgan Mother", version=v).status_code == 200
        r = act(dad, action="sign", name="Casey Father", version=v)
        assert r.status_code == 200, r.text
        ag = r.json()["agreement"]
        assert ag["status"] == "in_effect" and ag["original"]["openCount"] == 2
        assert SIGNED in unread(mom) and SIGNED in unread(dad)
        SAVED["original"] = ag["original"]
        txt = pdf_text(mom.get(f"{A}/final.pdf").content)
        assert "2 topics are still being worked out" in txt
        assert txt.count("still being worked out") == 1
        assert ag["original"]["versionId"] in txt
        for hidden in ("Parenting Schedule", "Week on week off", "2-2-3", "TEST_PRIVATE_purpose", "Mother's answer"):
            assert hidden not in txt, hidden

    def test_05_resolve_one_topic_by_amendment(self, mom, dad):
        read_all(mom, dad)
        r = act(mom, action="outcome", section="schedule", text=OUTCOME)
        assert r.status_code == 200, r.text
        g = r.json()["signing"]
        assert g["kind"] == "amendment" and g["sections"] == ["schedule"]
        assert AMEND_READY in unread(mom) and AMEND_READY in unread(dad)
        read_all(mom, dad)
        assert act(mom, action="sign_amendment", name="Morgan Mother", version=g["version"]).status_code == 200
        assert CO_SIGNED in unread(dad)
        r = act(dad, action="sign_amendment", name="Casey Father", version=g["version"])
        assert r.status_code == 200, r.text
        assert SIGNED in unread(mom)
        signed = mom.get(f"{A}/signed").json()
        assert signed["original"] == SAVED["original"]  # the original stays exactly as signed
        am = signed["amendments"]
        assert len(am) == 1 and am[0]["linkedTo"] == SAVED["original"]["versionId"]
        assert [x[1] for x in am[0]["lines"] if x[0] == "section"] == ["Parenting Schedule"]
        assert signed["openTopics"] == 1
        assert mom.get(f"{A}/readiness").json()["openTopics"] == 1
        txt = pdf_text(dad.get(f"{A}/final.pdf").content)
        assert "Amendment 1" in txt and OUTCOME[:30] in txt and SAVED["original"]["versionId"] in txt
        assert "1 topic is still being worked out" in txt
        assert txt.count("still being worked out") == 2  # one note per signed document, no extra closing copy

    def test_06_signed_parts_locked(self, mom, dad):
        assert act(dad, action="propose", id="phone_age", value="16").status_code == 400
        assert act(dad, action="outcome", section="schedule", text="changed").status_code == 400
        assert act(mom, action="start_change").status_code == 400

    def test_07_hold_after_signing(self, mom, dad):
        db.agreement_holds.update_one({"case_id": CASE}, {"$set": {"case_id": CASE, "active": True, "held_at": "2026-10-28T00:00:00+00:00"}}, upsert=True)
        try:
            for s in (mom, dad):
                assert s.get(f"{A}/readiness").json() == {"state": "hold"}
                r = s.get(f"{A}/final.pdf")
                assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
                assert s.get(f"{A}/signed").status_code == 200
                assert s.get(A).status_code == 403
            assert act(dad, action="use_option", id="relocation_notice_days", fromRole="mother").status_code == 403
            assert act(mom, action="sign_amendment", name="Morgan Mother", version=1).status_code == 403
        finally:
            db.agreement_holds.delete_many({"case_id": CASE})

    def test_08_notifications_never_reveal_answers(self, mom, dad):
        for s in (mom, dad):
            for i in s.get(f"{BASE_URL}/api/notifications/me").json()["items"]:
                for bad in ("Week on", "2-2-3", "Schedule", "Relocation", OUTCOME[:20]):
                    assert bad not in i["message"], i["message"]
