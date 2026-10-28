# Read aloud iter197: spoken-number cleanup (988/911/hotline/88788/★) + cache equivalence. Minimal uncached TTS calls.
import os
import sys
import pytest
import requests

sys.path.insert(0, "/app/backend")
from read_aloud_routes import _clean  # noqa: E402

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
URL = f"{BASE_URL}/api/read-aloud/speak"


# Unit: _clean digit-by-digit reading
class TestClean:
    @pytest.mark.parametrize("raw,expected", [
        ("Call or text 988.", "Call or text 9 8 8."),
        ("If you are in danger, call 911.", "If you are in danger, call 9 1 1."),
        ("Call 1-800-799-7233 now", "Call 1 800, 7 9 9, 72 33 now"),
        ("Call 800-799-7233 now", "Call 1 800, 7 9 9, 72 33 now"),
        ("text START to 88788.", "text START to 8 8 7 8 8."),
        ("★ Areas to work on", "Areas to work on"),
        ("Room 9112 and 19880", "Room 9112 and 19880"),
    ])
    def test_clean(self, raw, expected):
        assert _clean(raw) == expected

    def test_symbol_only_star_empty(self):
        assert _clean("★ ✓ →") == ""


# API: star-only rejected; numbers text and its pre-spelled equivalent share one cache entry
class TestSpeakNumbers:
    def test_star_only_rejected(self):
        r = requests.post(URL, json={"text": "★"}, timeout=30)
        assert r.status_code == 400

    def test_numbers_cached_equivalence(self):
        a = requests.post(URL, json={"text": "TEST If you are struggling, call or text 988. In danger call 911."}, timeout=60)
        assert a.status_code == 200, a.text[:200]
        assert a.headers["content-type"].startswith("audio/mpeg")
        b = requests.post(URL, json={"text": "TEST If you are struggling, call or text 9 8 8. In danger call 9 1 1."}, timeout=60)
        assert b.status_code == 200
        assert a.content == b.content
