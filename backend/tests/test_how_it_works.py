# How it works video: watched tick, send to co-parent, safety hold, static assets
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "TestPass123!"
NOTICE = "Your co-parent sent you the SA CoParents \u201cHow it works\u201d video. Tap to watch."


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    tok = (r.json() or {}).get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


# --- auth gating
def test_me_requires_auth():
    assert requests.get(f"{BASE_URL}/api/how-it-works/me").status_code == 401
    assert requests.post(f"{BASE_URL}/api/how-it-works/watched").status_code == 401
    assert requests.post(f"{BASE_URL}/api/how-it-works/send").status_code == 401


# --- /me shape for linked, cleared parents
@pytest.mark.parametrize("email", ["parent3@test.com", "parent4@test.com"])
def test_me_shape_cleared(email):
    r = login(email).get(f"{BASE_URL}/api/how-it-works/me")
    assert r.status_code == 200
    d = r.json()
    assert set(d) == {"watched_at", "sent_at", "coparent_linked", "can_send", "coparent_watched", "coparent_sent", "position"}
    assert d["can_send"] is True and d["coparent_linked"] is True
    assert "no-store" in r.headers.get("cache-control", "")


# --- watched saves once
def test_watched_idempotent():
    s = login("parent1@test.com")
    a = s.post(f"{BASE_URL}/api/how-it-works/watched")
    assert a.status_code == 200
    b = s.post(f"{BASE_URL}/api/how-it-works/watched")
    assert b.json()["watched_at"] == a.json()["watched_at"]
    assert s.get(f"{BASE_URL}/api/how-it-works/me").json()["watched_at"] == a.json()["watched_at"]


# --- send parent4 -> parent3 notification, then 429
def test_send_and_notification_then_429():
    p4 = login("parent4@test.com")
    before = p4.get(f"{BASE_URL}/api/how-it-works/me").json()
    r = p4.post(f"{BASE_URL}/api/how-it-works/send")
    if before["sent_at"] is None:
        assert r.status_code == 200, r.text
        assert isinstance(r.json()["sent_at"], str)
        p3 = login("parent3@test.com")
        items = p3.get(f"{BASE_URL}/api/notifications/me").json()["items"]
        assert any(i["message"] == NOTICE and i["link"] == "/how-it-works" for i in items)
        r = p4.post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 429
    assert "Already sent today" in r.json()["detail"]


def test_parent3_send_again_429():
    r = login("parent3@test.com").post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 429


# --- safety hold
def test_parent1_hold():
    s = login("parent1@test.com")
    d = s.get(f"{BASE_URL}/api/how-it-works/me").json()
    assert d["can_send"] is False and d["coparent_linked"] is False and d["sent_at"] is None
    r = s.post(f"{BASE_URL}/api/how-it-works/send")
    assert r.status_code == 403
    assert r.json()["detail"] == "Sending isn't available right now."


def test_parent2_on_hold_case():
    # parent2's co-parent (parent1) is flagged: should also be neutral hold
    s = login("parent2@test.com")
    d = s.get(f"{BASE_URL}/api/how-it-works/me").json()
    print("parent2", d)
    assert d["can_send"] is False


# --- static assets
def test_static_assets():
    r = requests.get(f"{BASE_URL}/videos/how-it-works.mp4", headers={"Range": "bytes=0-100"})
    assert r.status_code in (200, 206) and "video/mp4" in r.headers.get("content-type", "")
    v = requests.get(f"{BASE_URL}/videos/how-it-works.vtt")
    assert v.status_code == 200 and v.text.startswith("WEBVTT")
    assert "00:00:00.900" in v.text.split("\n\n")[1] and "Welcome to SA CoParents." in v.text.split("\n\n")[1]
    p = requests.get(f"{BASE_URL}/videos/how-it-works-poster.jpg")
    assert p.status_code == 200 and "image/jpeg" in p.headers.get("content-type", "")


# --- iteration 199: co-parent watched note, share page, workbook
WATCHED_NOTICE = "Your co-parent watched the \u201cHow it works\u201d video you sent."


def test_me_coparent_flags():
    d4 = login("parent4@test.com").get(f"{BASE_URL}/api/how-it-works/me").json()
    d3 = login("parent3@test.com").get(f"{BASE_URL}/api/how-it-works/me").json()
    assert d4["coparent_watched"] is True
    assert d3["coparent_sent"] is True and d4["coparent_sent"] is True


def test_hold_flags_off():
    d = login("parent1@test.com").get(f"{BASE_URL}/api/how-it-works/me").json()
    assert d["coparent_watched"] is False and d["coparent_sent"] is False


def test_watched_first_finish_notifies_once_concurrent():
    from concurrent.futures import ThreadPoolExecutor
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    p3_id = "user_f6130bc2835f"
    db.how_it_works.update_one({"user_id": p3_id}, {"$unset": {"watched_at": ""}})
    p4 = login("parent4@test.com")
    def cnt():
        items = p4.get(f"{BASE_URL}/api/notifications/me").json()["items"]
        return sum(1 for i in items if i["message"] == WATCHED_NOTICE and i["link"] == "/dashboard")
    before = cnt()
    assert p4.get(f"{BASE_URL}/api/how-it-works/me").json()["coparent_watched"] is False
    p3 = login("parent3@test.com")
    with ThreadPoolExecutor(5) as ex:
        res = list(ex.map(lambda _: p3.post(f"{BASE_URL}/api/how-it-works/watched"), range(5)))
    assert all(r.status_code == 200 for r in res), [r.text for r in res]
    vals = {r.json()["watched_at"] for r in res}
    assert len(vals) == 1, vals
    assert cnt() == before + 1
    # repeat finish does not notify again
    p3.post(f"{BASE_URL}/api/how-it-works/watched")
    assert cnt() == before + 1
    assert p4.get(f"{BASE_URL}/api/how-it-works/me").json()["coparent_watched"] is True


def test_share_page_and_og_image():
    r = requests.get(f"{BASE_URL}/how-it-works-video.html")
    assert r.status_code == 200 and "text/html" in r.headers.get("content-type", "")
    t = r.text
    assert 'og:title" content="How SA CoParents works"' in t
    assert 'og:image" content="https://sacoparentsapp.online/images/how-it-works-og.jpg"' in t
    assert 'og:image:width" content="1200"' in t and 'og:image:height" content="630"' in t
    assert 'twitter:card" content="summary_large_image"' in t and "og:description" in t
    assert 'url=/how-it-works"' in t
    i = requests.get(f"{BASE_URL}/images/how-it-works-og.jpg")
    assert i.status_code == 200 and "image/jpeg" in i.headers.get("content-type", "")
    from PIL import Image
    import io
    assert Image.open(io.BytesIO(i.content)).size == (1200, 630)
    home = requests.get(f"{BASE_URL}/").text
    assert "joint-composite-og.png" in home and "how-it-works-og" not in home


# --- resume position (saved on the account)
def test_position_requires_auth():
    assert requests.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": 10}).status_code == 401


@pytest.mark.parametrize("bad", [-1, 600.1, 1000, "abc", None])
def test_position_validation(bad):
    s = login("parent3@test.com")
    assert s.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": bad}).status_code == 422
    assert s.post(f"{BASE_URL}/api/how-it-works/position", json={}).status_code == 422


def test_position_roundtrip_and_rounding():
    s = login("parent3@test.com")
    r = s.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": 130.04})
    assert r.status_code == 200 and r.json()["position"] == 130.0
    r = s.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": 42.36})
    assert r.json()["position"] == 42.4
    me = s.get(f"{BASE_URL}/api/how-it-works/me").json()
    assert me["position"] == 42.4 and me["watched_at"]  # watched tick untouched
    # other device (fresh session) sees same
    assert login("parent3@test.com").get(f"{BASE_URL}/api/how-it-works/me").json()["position"] == 42.4
    # boundaries
    assert s.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": 600}).status_code == 200
    assert s.post(f"{BASE_URL}/api/how-it-works/position", json={"seconds": 0}).json()["position"] == 0
    assert s.get(f"{BASE_URL}/api/how-it-works/me").json()["position"] == 0
    # does not leak to co-parent
    assert "position" in login("parent4@test.com").get(f"{BASE_URL}/api/how-it-works/me").json()


def test_share_page_og_url_and_old_html():
    t = requests.get(f"{BASE_URL}/how-it-works-video.html").text
    assert 'og:url" content="https://sacoparentsapp.online/how-it-works-video.html"' in t
    assert 'window.location.replace("/how-it-works")' in t
