# Co-Parenting Agreement v2: versioning, use_option, comments, sign w/ hash, final PDF, statement PDF,
# Share with Align, persistent admin-cleared hold, privacy (iter 183)
import io
import json
import os
import re
import subprocess

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
PW = "TestPass123!"
MOM_SECRET = "TEST_MOM_PRIVATE_purpose_qq1"
DAD_SECRET = "TEST_DAD_PRIVATE_purpose_zz9"
COPY = "SA CoParents · sacoparentsapp.online · All rights reserved."
A = f"{BASE_URL}/api/coparenting-agreement"


def login(email, pw=PW):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("token") or (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def reseed():
    subprocess.run(["python", "seed_agreement_pair.py"], cwd="/app/backend", check=True, capture_output=True)


def data(name, secret, sched, reloc, phone):
    return {"parent_name": name, "child1_init": "AB", "child1_age": "7", "phone_age": phone,
            "sched_regular": sched, "relocation_notice_days": reloc, "holidays_plan": "Alternate holidays",
            "purpose": secret, "vision": secret, "bullying_concerns": secret, "observed_stressors": secret,
            "counseling_strategy": secret, "needs_c1_emotional": secret, "rate_joy": "4",
            "confirm_sign": True, "sig_typed": name, "signed_at": "2026-01-10T10:00:00Z"}


def pdf_text(b):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(b))
    return [p.extract_text() or "" for p in r.pages]


@pytest.fixture(scope="module")
def mom():
    return login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return login("parent4@test.com")


@pytest.fixture(scope="module", autouse=True)
def seeded():
    reseed()
    yield
    reseed()


def act(s, **p):
    return s.post(f"{A}/actions", json=p)


class TestFlow:
    def test_01_statements_and_share(self, mom, dad):
        assert mom.put(f"{BASE_URL}/api/foundation-statement",
                       json={"data": data("Morgan Mother", MOM_SECRET, "Week on week off", "60", "13")}).json()["signed"]
        assert dad.put(f"{BASE_URL}/api/foundation-statement",
                       json={"data": data("Casey Father", DAD_SECRET, "2-2-3 rotation", "90", "13")}).json()["signed"]
        r = mom.post(f"{BASE_URL}/api/foundation-statement/share")
        assert r.status_code == 200, r.text
        v1 = r.json()["agreement"]["version"]
        n = dad.get(f"{BASE_URL}/api/notifications/me").json()
        assert any("started your Co-Parenting Agreement" in i["message"] for i in n["items"])
        r = dad.post(f"{BASE_URL}/api/foundation-statement/share")
        assert r.status_code == 200, r.text
        assert r.json()["agreement"]["version"] == v1 + 1

    def test_02_view_sections_hash_privacy(self, mom, dad):
        for s, other in ((mom, DAD_SECRET), (dad, MOM_SECRET)):
            r = s.get(A)
            d = r.json()
            ids = [x["id"] for x in d["sections"]]
            assert len(ids) == 16, ids
            for k in ("schedule", "holidays", "decisions", "education", "healthcare", "communication",
                      "expenses", "relocation", "disputes"):
                assert k in ids, k
            assert re.fullmatch(r"[0-9a-f]{64}", d["versionHash"])
            assert MOM_SECRET not in r.text and DAD_SECRET not in r.text
            for k in ("purpose", "vision", "bullying_concerns", "observed_stressors", "counseling_strategy", "needs_c1_emotional"):
                assert f'"{k}"' not in r.text, k
            assert other not in s.get(f"{BASE_URL}/api/my-information/foundation").text
            assert other not in s.get(f"{BASE_URL}/api/foundation-statement").text

    def test_03_discussion_items_and_use_option(self, mom, dad):
        st = mom.get(A).json()["agreement"]
        assert st["items"]["sched_regular"]["options"] is not None, st["items"]["sched_regular"]
        v = st["version"]
        # mom picks dad's answer -> agreed both
        r = act(mom, action="use_option", id="sched_regular", fromRole="father")
        assert r.status_code == 200, r.text
        it = r.json()["agreement"]["items"]["sched_regular"]
        assert it["accepted"] == {"mother": True, "father": True} and it["value"] == "2-2-3 rotation"
        assert r.json()["agreement"]["version"] == v + 1
        # mom picks her own -> only mom accepted
        r = act(mom, action="use_option", id="relocation_notice_days", fromRole="mother")
        assert r.status_code == 200, r.text
        it = r.json()["agreement"]["items"]["relocation_notice_days"]
        assert it["accepted"] == {"mother": True, "father": False}
        assert r.json()["agreement"]["version"] == v + 2

    def test_04_note_comment_no_bump(self, mom, dad):
        v = mom.get(A).json()["agreement"]["version"]
        assert act(mom, action="note", id="phone_age", text="fine").status_code == 200
        r = act(dad, action="comment", section="schedule", text="TEST_comment schedule")
        assert r.status_code == 200, r.text
        assert r.json()["agreement"]["version"] == v
        seen = mom.get(A).json()["agreement"]["sectionNotes"]["schedule"]
        assert seen[-1]["text"] == "TEST_comment schedule" and seen[-1]["by"] == "father"
        assert act(dad, action="comment", section="nope", text="x").status_code == 400
        n = mom.get(f"{BASE_URL}/api/notifications/me").json()
        assert any("commented" in i["message"] for i in n["items"])

    def test_05_sign_before_settled_400(self, dad):
        v = dad.get(A).json()["agreement"]["version"]
        r = act(dad, action="sign", name="Casey Father", version=v)
        assert r.status_code == 400

    def test_06_settle_all(self, mom, dad):
        st = dad.get(A).json()["agreement"]
        for iid, it in st["items"].items():
            a = it["accepted"]
            if a["mother"] and a["father"]:
                continue
            if a["father"] and not a["mother"]:
                r = act(mom, action="accept", id=iid)
            elif a["mother"] and not a["father"]:
                r = act(dad, action="accept", id=iid)
            elif it.get("options"):
                r = act(dad, action="use_option", id=iid, fromRole="mother")
            else:
                r = act(dad, action="propose", id=iid, leaveOut=True)
                assert r.status_code == 200, (iid, r.text)
                r = act(mom, action="accept", id=iid)
            assert r.status_code == 200, (iid, r.text)
        assert dad.get(f"{A}/final.pdf").status_code == 409

    def test_07_stale_version_then_lock(self, mom, dad):
        d = dad.get(A).json()
        v = d["agreement"]["version"]
        r = act(dad, action="sign", name="Casey Father", version=v - 1)
        assert r.status_code == 400 and f"now version {v}" in r.json()["detail"], r.text
        r = act(dad, action="sign", name="Casey Father", version=v)
        assert r.status_code == 200, r.text
        r = act(mom, action="sign", name="Morgan Mother", version=v)
        assert r.status_code == 200, r.text
        ag = r.json()["agreement"]
        assert ag["status"] == "in_effect"
        sm, sf = ag["signatures"]["mother"], ag["signatures"]["father"]
        assert re.fullmatch(r"[0-9a-f]{64}", ag["finalHash"])
        assert sm["hash"] == sf["hash"] == ag["finalHash"] and sm["version"] == sf["version"] == v
        assert r.json()["versionHash"] == ag["finalHash"]

    def test_08_final_pdf(self, mom, dad):
        r = mom.get(f"{A}/final.pdf")
        assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
        pages = pdf_text(r.content)
        h = dad.get(A).json()["agreement"]["finalHash"]
        joined = "".join(pages).replace("\n", "")
        assert h in joined or h[:32] in joined, "hash missing in final PDF"
        for i, p in enumerate(pages):
            assert "All rights reserved" in p and "sacoparentsapp.online" in p, f"copyright missing page {i+1}"
        assert MOM_SECRET not in joined and DAD_SECRET not in joined

    def test_09_delete_blocked_then_start_change(self, mom, dad):
        assert dad.delete(A).status_code == 409
        st = dad.get(A).json()["agreement"]
        r = act(mom, action="start_change")
        assert r.status_code == 200
        ag = r.json()["agreement"]
        assert ag["version"] == st["version"] + 1 and ag["status"] == "draft"
        assert ag["history"][-1]["hash"] == st["finalHash"]
        assert ag["signatures"] == {"mother": None, "father": None}
        assert dad.delete(A).status_code == 409  # history not empty

    def test_10_statement_pdfs_own_only(self, mom, dad):
        for s, own, other in ((mom, MOM_SECRET, DAD_SECRET), (dad, DAD_SECRET, MOM_SECRET)):
            r = s.get(f"{BASE_URL}/api/foundation-statement/pdf")
            assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
            pages = pdf_text(r.content)
            joined = "".join(pages).replace("\n", "")
            assert own in joined, "own secret missing from own PDF"
            assert other not in joined
            for i, p in enumerate(pages):
                assert "All rights reserved" in p, f"copyright missing page {i+1}"
        assert "Mother" in pdf_text(mom.get(f"{BASE_URL}/api/foundation-statement/pdf").content)[0]
        assert "Father" in pdf_text(dad.get(f"{BASE_URL}/api/foundation-statement/pdf").content)[0]


class TestWithdrawDraft:
    def test_delete_allowed_draft(self, mom, dad):
        reseed()
        mom.put(f"{BASE_URL}/api/foundation-statement", json={"data": data("Morgan Mother", MOM_SECRET, "x", "60", "13")})
        assert mom.post(f"{BASE_URL}/api/foundation-statement/share").status_code == 200
        r = mom.delete(A)
        assert r.status_code == 200 and r.json()["deleted"] is True


class TestAlign:
    def test_align(self, mom):
        reseed()
        g = mom.get(f"{BASE_URL}/api/foundation-statement/align")
        assert g.status_code == 200
        d = g.json()
        assert set(d) >= {"signed", "sendingOn", "hasToken", "sharedAt", "whoSees", "answersToShare"}
        assert d["signed"] is False and d["sendingOn"] is False
        assert mom.post(f"{BASE_URL}/api/foundation-statement/align").status_code == 400
        mom.put(f"{BASE_URL}/api/foundation-statement", json={"data": data("Morgan Mother", MOM_SECRET, "x", "60", "13")})
        d = mom.get(f"{BASE_URL}/api/foundation-statement/align").json()
        assert d["signed"] is True and d["answersToShare"] >= 3
        r = mom.post(f"{BASE_URL}/api/foundation-statement/align")
        assert r.status_code == 409 and r.json()["detail"] == "Sharing with Align is switched off right now. Nothing was sent."
        assert MOM_SECRET not in r.text

    def test_align_no_role(self):
        s = login("parent1@test.com")
        assert s.get(f"{BASE_URL}/api/foundation-statement/align").status_code == 403
        assert s.post(f"{BASE_URL}/api/foundation-statement/align").status_code == 403


class TestHold:
    def test_hold_admin_clear_restore(self):
        p2 = login("parent2@test.com")
        assert p2.get(f"{A}/readiness").json() == {"state": "hold"}
        from pymongo import MongoClient
        env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l)
        db = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
        h = db.agreement_holds.find_one({"case_id": "SA-DEMO01"}, {"_id": 0})
        assert h and h["active"] is True
        assert not any("user" in k for k in h), h
        assert p2.get(f"{A}/holds").status_code == 403
        adm = login("mattsossi@bsossi.com", "AdminPass123!")
        r = adm.get(f"{A}/holds")
        assert r.status_code == 200 and any(x["case_id"] == "SA-DEMO01" for x in r.json()["holds"])
        assert adm.post(f"{A}/holds/SA-DEMO01/clear", json={"reason": "x"}).status_code == 400
        assert p2.post(f"{A}/holds/SA-DEMO01/clear", json={"reason": "TEST reason long"}).status_code == 403
        n_log = db.agreement_hold_log.count_documents({"case_id": "SA-DEMO01", "action": "cleared"})
        try:
            r = adm.post(f"{A}/holds/SA-DEMO01/clear", json={"reason": "TEST cleared by tester"})
            assert r.status_code == 200, r.text
            assert db.agreement_hold_log.count_documents({"case_id": "SA-DEMO01", "action": "cleared"}) == n_log + 1
            st = p2.get(f"{A}/readiness").json()["state"]
            assert st != "hold", f"old flag re-held the case (state={st})"
        finally:
            db.agreement_holds.update_one({"case_id": "SA-DEMO01"}, {"$set": {"active": True},
                                                                      "$unset": {"cleared_at": "", "cleared_by": ""}})
        assert p2.get(f"{A}/readiness").json() == {"state": "hold"}
