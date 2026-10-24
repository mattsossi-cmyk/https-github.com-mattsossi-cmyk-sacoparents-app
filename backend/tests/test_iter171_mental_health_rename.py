# Iteration 171: "Psychological" -> "Mental Health" rename on parent-facing backend labels/PDFs
import io
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")


@pytest.fixture(scope="module")
def s():
    sess = requests.Session()
    r = sess.post(f"{BASE_URL}/api/auth/login", json={"email": "parent1@test.com", "password": "TestPass123!"})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    return sess


def _pdf_text(b):
    try:
        from pypdf import PdfReader
    except ImportError:
        from PyPDF2 import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(b)).pages)


# Court path summary child-needs label
def test_court_summary_mental_health(s):
    r = s.get(f"{BASE_URL}/api/court-path/summary")
    assert r.status_code == 200, r.text[:300]
    t = r.text
    assert "Mental Health" in t
    assert "\"Psychological\"" not in t


# Court checklist label
def test_court_checklist_mental_health(s):
    r = s.post(f"{BASE_URL}/api/court-path/checklist", json={})
    assert r.status_code == 200, r.text[:300]
    assert "Psychological" not in r.text
    assert "Mental Health" in r.text
    p = s.post(f"{BASE_URL}/api/court-path/checklist/pdf", json={})
    assert p.status_code == 200
    assert "Psychological" not in _pdf_text(p.content)


# Psych deep-dive PDF filename
def test_psych_deep_pdf_filename(s):
    r = s.get(f"{BASE_URL}/api/psych-deep/report/pdf")
    if r.status_code in (400, 404):
        pytest.skip(f"no report for parent1: {r.status_code} {r.text[:150]}")
    assert r.status_code == 200, r.text[:300]
    cd = r.headers.get("content-disposition", "")
    assert "Mental_Health_Deep_Dive" in cd, cd
    txt = _pdf_text(r.content)
    print(txt[:400])


# Guided snapshot PDF title
def test_snapshot_pdf_title(s):
    r = s.post(f"{BASE_URL}/api/portal/guided-snapshot-pdf", json={
        "topic": "psychological", "answers": [{"question": "Q", "answer": "A"}], "parent_name": "TEST"})
    assert r.status_code == 200, r.text[:300]
    txt = _pdf_text(r.content)
    assert "Mental Health Snapshot" in txt, txt[:300]
    assert "Psychological" not in txt
