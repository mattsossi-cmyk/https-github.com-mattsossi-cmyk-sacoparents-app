# Read aloud (Shimmer TTS) endpoint tests - keep uncached calls minimal (they cost credits)
import os
import time
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
URL = f"{BASE_URL}/api/read-aloud/speak"
TEXT = "TEST read aloud check. This is a short second sentence for the Shimmer voice."


@pytest.fixture(scope="module")
def first_call():
    t = time.time()
    r = requests.post(URL, json={"text": TEXT}, timeout=60)
    return r, time.time() - t


class TestSpeak:
    def test_speak_returns_mp3(self, first_call):
        r, dt = first_call
        print(f"first call {dt:.2f}s size={len(r.content)}")
        assert r.status_code == 200, r.text[:200]
        assert r.headers["content-type"].startswith("audio/mpeg")
        assert 10_000 < len(r.content) < 300_000
        assert r.content[:3] == b"ID3" or r.content[0] == 0xFF

    def test_cached_repeat_fast_and_identical(self, first_call):
        r1, dt1 = first_call
        t = time.time()
        r2 = requests.post(URL, json={"text": TEXT}, timeout=60)
        dt2 = time.time() - t
        print(f"cached call {dt2:.2f}s vs first {dt1:.2f}s")
        assert r2.status_code == 200
        assert r2.content == r1.content
        assert dt2 < 2.0

    def test_cached_after_cleanup_whitespace(self, first_call):
        # _clean collapses whitespace so this should be a cache hit
        r = requests.post(URL, json={"text": "  " + TEXT.replace(" ", "   ") + "  "}, timeout=60)
        assert r.status_code == 200
        assert r.content == first_call[0].content

    @pytest.mark.parametrize("payload", [{"text": ""}, {"text": "   "}, {"text": "\n\t "}, {"text": "→ ✓ ☰"}, {}])
    def test_empty_rejected(self, payload):
        r = requests.post(URL, json=payload, timeout=30)
        assert r.status_code in (400, 422), r.status_code

    def test_too_long_rejected(self):
        r = requests.post(URL, json={"text": "a" * 1501}, timeout=30)
        assert r.status_code == 422

    def test_exactly_1500_accepted_validation(self):
        # validation only (no TTS call is made when validation passes? it would call TTS) -> check 1500 passes pydantic
        # Use whitespace padding cleaning to a cached text so no credits are burned
        padded = TEXT + " " * (1500 - len(TEXT))
        r = requests.post(URL, json={"text": padded}, timeout=60)
        assert r.status_code == 200

    def test_no_auth_needed_and_wrong_method(self):
        r = requests.get(URL, timeout=30)
        assert r.status_code == 405
