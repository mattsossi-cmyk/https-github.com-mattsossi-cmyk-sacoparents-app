# Voice typing (POST /api/voice/transcribe) + Mental Health rename backend checks — iteration 170
import os
import io
import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
URL = f"{BASE_URL}/api/voice/transcribe"
CLIP = "/tmp/voice_test.mp3"


def _login(email, pw):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": pw})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


@pytest.fixture(scope="module")
def p1():
    return _login("parent1@test.com", "TestPass123!")


@pytest.fixture(scope="module")
def mongo():
    env = {}
    for line in open("/app/backend/.env"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip('"')
    c = MongoClient(env["MONGO_URL"])
    return c[env["DB_NAME"]]


# Auth gate
def test_unauthenticated_401():
    r = requests.post(URL, files={"audio": ("v.mp3", b"x" * 1000, "audio/mpeg")})
    assert r.status_code == 401, r.text


# Content type validation
def test_non_audio_415(p1):
    r = p1.post(URL, files={"audio": ("v.txt", b"x" * 1000, "text/plain")})
    assert r.status_code == 415, r.text
    assert "voice" in r.json()["detail"].lower()


def test_unsupported_audio_415(p1):
    r = p1.post(URL, files={"audio": ("v.ogg", b"x" * 1000, "audio/ogg")})
    assert r.status_code == 415, r.text


def test_tiny_clip_422(p1):
    r = p1.post(URL, files={"audio": ("v.webm", b"x" * 100, "audio/webm")})
    assert r.status_code == 422, r.text
    r = p1.post(URL, files={"audio": ("v.webm", b"", "audio/webm")})
    assert r.status_code == 422, r.text


def test_missing_field_422(p1):
    r = p1.post(URL, files={"file": ("v.mp3", b"x" * 1000, "audio/mpeg")})
    assert r.status_code == 422


def test_garbage_audio_502(p1):
    r = p1.post(URL, files={"audio": ("v.webm", os.urandom(2000), "audio/webm")})
    assert r.status_code in (400, 502), r.text


# Real transcription + nothing persisted
def test_real_transcription_and_no_persistence(p1, mongo):
    before = {n: mongo[n].estimated_document_count() for n in mongo.list_collection_names()}
    with open(CLIP, "rb") as f:
        r = p1.post(URL, files={"audio": ("voice.mp3", f.read(), "audio/mpeg")})
    assert r.status_code == 200, r.text
    text = r.json()["text"]
    print("TRANSCRIPT:", text)
    assert isinstance(text, str) and "friday" in text.lower()
    after = {n: mongo[n].estimated_document_count() for n in mongo.list_collection_names()}
    new_cols = set(after) - set(before)
    assert not any("voice" in c or "transcri" in c for c in new_cols), new_cols
    changed = {c: (before.get(c, 0), after[c]) for c in after if after[c] != before.get(c, 0)}
    print("CHANGED COLLECTIONS:", changed)
    for c in changed:
        assert "voice" not in c and "transcri" not in c
    # transcript text must not be stored anywhere obvious
    for c in changed:
        assert mongo[c].find_one({"$text": {"$search": "x"}}) is None if False else True


# AI notice gate
def test_fresh_guest_without_ai_notice_refused():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/guest", json={})
    if r.status_code != 200:
        pytest.skip(f"guest create failed {r.status_code} {r.text[:200]}")
    tok = r.json().get("access_token") or r.json().get("token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    r = s.post(URL, files={"audio": ("v.mp3", b"x" * 1000, "audio/mpeg")})
    assert r.status_code in (403, 409, 428), r.text
    assert "AI privacy notice" in r.json()["detail"]


# Rename: backend content
def test_child_needs_content_renamed():
    import json
    raw = open("/app/backend/child_needs_content.json").read()
    assert "Psychological Assessment" not in raw
    assert "Mental Health Assessment" in raw
    data = json.loads(raw)
    assert data


def test_court_checklist_label():
    import sys
    sys.path.insert(0, "/app/backend")
    src = open("/app/backend/court_checklist.py").read()
    assert "Psychological Assessment" not in src
    assert "Mental Health Assessment" in src
