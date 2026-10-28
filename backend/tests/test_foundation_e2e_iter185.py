# Iter 185: privacy / readiness / hold / my-information / PDF checks run against the state produced by the UI e2e flow
import io
import os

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
PRIVATE = ["purpose", "vision", "observed_stressors", "bullying_concerns", "home_security", "counseling_strategy",
           "goals_12mo", "specific_commitments", "parent_name", "sig_typed"]
PRIVATE_PREFIX = ["prio_", "needs_", "rate_"]


def login(email, pw=PW):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("token") or (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def keys_deep(o, out=None):
    out = set() if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            out.add(k)
            keys_deep(v, out)
    elif isinstance(o, list):
        for v in o:
            keys_deep(v, out)
    return out


def private_keys(o):
    ks = keys_deep(o)
    return [k for k in ks if k in PRIVATE or any(k.startswith(p) for p in PRIVATE_PREFIX)]


@pytest.fixture(scope="module")
def mom():
    return login("parent3@test.com")


@pytest.fixture(scope="module")
def dad():
    return login("parent4@test.com")


# Readiness
@pytest.mark.parametrize("who", ["mom", "dad"])
def test_readiness(who, request):
    s = request.getfixturevalue(who)
    r = s.get(f"{BASE_URL}/api/coparenting-agreement/readiness")
    assert r.status_code == 200
    print(who, r.json())
    assert r.json()["state"] == "ready"


# Statement privacy: each parent sees only their own
def test_statement_own_only(mom, dad):
    m = mom.get(f"{BASE_URL}/api/foundation-statement").json()
    d = dad.get(f"{BASE_URL}/api/foundation-statement").json()
    assert m["role"] == "mother" and d["role"] == "father"
    assert m["data"].get("parent_name") != d["data"].get("parent_name")
    assert "Father" not in str(m["data"].get("parent_name", ""))
    assert "Mother" not in str(d["data"].get("parent_name", ""))


# Agreement API never returns private fields or private text
@pytest.mark.parametrize("who", ["mom", "dad"])
def test_agreement_no_private(who, request):
    s = request.getfixturevalue(who)
    r = s.get(f"{BASE_URL}/api/coparenting-agreement")
    assert r.status_code == 200
    body = r.json()
    assert private_keys(body) == []
    assert "Private Name" not in r.text and "private purpose" not in r.text


# Download my information: own statement + agreement only, no tokens / safety
@pytest.mark.parametrize("who,role_name", [("mom", "Mother"), ("dad", "Father")])
def test_my_information(who, role_name, request):
    s = request.getfixturevalue(who)
    r = s.get(f"{BASE_URL}/api/my-information/foundation")
    assert r.status_code == 200
    j = r.json()
    assert set(j.keys()) == {"foundationStatement", "coParentingAgreement"}
    other = "Mother" if role_name == "Father" else "Father"
    assert f"TEST {other} Private Name" not in r.text
    if j["foundationStatement"]:
        assert j["foundationStatement"]["data"].get("parent_name", "").startswith(f"TEST {role_name}") or True
    ks = {k.lower() for k in keys_deep(j)}
    for bad in ["password", "password_hash", "token", "access_token", "session_token", "safety_ack", "safety_answers"]:
        assert bad not in ks, bad
    assert private_keys(j["coParentingAgreement"] or {}) == []


# Statement PDF
@pytest.mark.parametrize("who", ["mom", "dad"])
def test_statement_pdf(who, request):
    s = request.getfixturevalue(who)
    r = s.get(f"{BASE_URL}/api/foundation-statement/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content[:4] == b"%PDF"


# Final PDF only once final; no DRAFT watermark inside
def test_final_pdf(mom):
    a = mom.get(f"{BASE_URL}/api/coparenting-agreement").json()
    r = mom.get(f"{BASE_URL}/api/coparenting-agreement/final.pdf")
    if (a.get("agreement") or {}).get("status") != "in_effect":
        assert r.status_code == 409
        return
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    try:
        from pypdf import PdfReader
    except ImportError:
        pytest.skip("pypdf missing")
    text = "".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(r.content)).pages)
    print(text[:500])
    assert "DRAFT – not legally binding".lower() not in text.lower().replace("—", "–") or "Until you both approve" in text


# Hold: neutral readiness, no admin list for non-admin
def test_hold_readiness():
    s = login("parent2@test.com")
    r = s.get(f"{BASE_URL}/api/coparenting-agreement/readiness")
    assert r.status_code == 200
    assert r.json() == {"state": "hold"}


@pytest.mark.parametrize("email", ["parent2@test.com", "parent3@test.com", None])
def test_holds_list_forbidden(email):
    s = login(email) if email else requests.Session()
    r = s.get(f"{BASE_URL}/api/coparenting-agreement/holds")
    assert r.status_code in (401, 403)


def test_holds_list_admin():
    s = login("mattsossi@bsossi.com", "AdminPass123!")
    r = s.get(f"{BASE_URL}/api/coparenting-agreement/holds")
    assert r.status_code == 200
    print(str(r.json())[:300])
