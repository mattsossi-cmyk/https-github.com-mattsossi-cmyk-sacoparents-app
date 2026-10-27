"""Iteration 191 extra checks: card preview privacy, share 409 + finished_at, shared_from, downloads PDFs, privacy version."""
import os

import pytest
import requests
from dotenv import load_dotenv

load_dotenv("/app/frontend/.env")
ROOT = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
BASE = ROOT + "/api"
OFF = "Sharing with Align is switched off right now. Nothing was sent."
ALIGN_KEYS = {"child_name", "shared_purpose", "vision", "strengths", "child_may_need", "future", "parent_commitment",
              "priorities", "needs", "concerns", "wellness_tech", "commitments", "goals"}
CARD = {"child": "B.", "needs": "TEST_ITER191 calm\nroutine", "values": "Kindness", "commit": "be on time",
        "wellness": "", "classes": "", "support": "", "communicate": "kind words"}
FILES = ["coparent-commitment-agreement-v2-fillable.pdf", "sacoparents-foundation-statements-mother-then-father.pdf",
         "sacoparents-foundation-statement-mother-print.pdf", "sacoparents-foundation-statement-father-print.pdf",
         "coparent-commitment-agreement-v2.pdf"]


def _s(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": "TestPass123!"}, timeout=20)
    assert r.status_code == 200
    s.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return s


@pytest.fixture()
def p1():
    s = _s("parent1@test.com")
    role = s.get(f"{BASE}/foundation-status/me", timeout=20).json()["my_role"]
    s.put(f"{BASE}/case-role/me", json={"role": "mother"}, timeout=20)
    yield s
    s.delete(f"{BASE}/foundation-card/me", timeout=20)
    s.put(f"{BASE}/case-role/me", json={"role": role}, timeout=20)


# Card CRUD + validation
def test_put_validation_and_all_empty_deletes(p1):
    assert p1.put(f"{BASE}/foundation-card/me", json={}, timeout=20).status_code == 422
    r = p1.put(f"{BASE}/foundation-card/me", json={"values": {"child": "z" * 100, "needs": "n" * 500, "bad": "x"}}, timeout=20)
    v = r.json()["values"]
    assert len(v["child"]) == 80 and len(v["needs"]) == 400 and "bad" not in v and set(v) == {
        "child", "needs", "values", "commit", "wellness", "classes", "support", "communicate"}
    r = p1.put(f"{BASE}/foundation-card/me", json={"values": {"child": "  "}}, timeout=20)
    assert r.json()["saved_at"] is None
    assert p1.get(f"{BASE}/foundation-card/me", timeout=20).json()["saved_at"] is None


def test_parent2_cannot_see_parent1_card(p1):
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    p2 = _s("parent2@test.com")
    got = p2.get(f"{BASE}/foundation-card/me", timeout=20).json()
    assert "TEST_ITER191" not in str(got)


# Preview: 400 when nothing saved, otherwise exact body without private data
def test_preview(p1):
    p1.delete(f"{BASE}/foundation-card/me", timeout=20)
    r = p1.get(f"{BASE}/foundation-card/me/align-preview", timeout=20)
    assert r.status_code == 400
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    r = p1.get(f"{BASE}/foundation-card/me/align-preview", timeout=20)
    assert r.status_code == 200
    d = r.json()
    assert d["title"] == "Mother's Foundation Statement"
    assert d["content"].startswith("Mother's Foundation Statement") and "TEST_ITER191 calm" in d["content"]
    assert set(d["fields"]) <= ALIGN_KEYS and d["fields"]["child_name"] == "B."
    assert d["sending_on"] is False and "shared_from" in d
    txt = str(d).lower()
    for bad in ("parent1@test.com", "sa-demo01", "token\":", "case_id"):
        assert bad not in txt


# Share: 409 while off, finished_at set, builder share_status unchanged
def test_share_off_sets_finished(p1):
    p1.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20)
    before = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert "shared_from" in before
    r = p1.post(f"{BASE}/foundation-card/me/share", timeout=20)
    assert r.status_code == 409 and r.json()["detail"] == OFF
    assert p1.get(f"{BASE}/foundation-card/me", timeout=20).json()["finished_at"]
    after = p1.get(f"{BASE}/foundation-share/align", timeout=20).json()
    assert after["shared_at"] == before["shared_at"] and after["sending_on"] is False


def test_builder_share_still_off(p1):
    r = p1.post(f"{BASE}/foundation-share/align", timeout=20)
    assert r.status_code in (400, 409)
    if r.status_code == 409:
        assert r.json()["detail"] == OFF


def test_unauth():
    assert requests.put(f"{BASE}/foundation-card/me", json={"values": CARD}, timeout=20).status_code == 401
    assert requests.delete(f"{BASE}/foundation-card/me", timeout=20).status_code == 401


# Downloads
@pytest.mark.parametrize("f", FILES)
def test_download_pdf(f):
    r = requests.get(f"{ROOT}/downloads/{f}", timeout=30)
    assert r.status_code == 200 and "application/pdf" in r.headers.get("content-type", "") and r.content[:4] == b"%PDF"


def test_privacy_version():
    r = requests.get(f"{BASE}/privacy/notice-version", timeout=20)
    if r.status_code == 404:
        pytest.skip("no public version endpoint")
    assert "v13" in r.text
