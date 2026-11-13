"""Opt-in public headshot for the email signature: unguessable token URL, exists only while the switch is on, square JPEG."""
import io
import os
import sys

import requests
from dotenv import dotenv_values
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from casekit import new_user  # noqa: E402

API = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "http://localhost:8001").rstrip("/") + "/api"


def _png(w=120, h=80):
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (90, 40, 130)).save(buf, "PNG")
    return buf.getvalue()


def test_signature_photo_requires_headshot_then_publishes_square_jpeg_and_can_be_revoked():
    pro = new_user(API, "professional", "Sig Photo Pro")
    assert pro.put(f"{API}/me/profile/signature-photo", json={"enabled": True}).status_code == 400
    assert pro.post(f"{API}/me/profile/image/headshot", files={"file": ("me.png", _png(), "image/png")}).status_code == 200
    r = pro.put(f"{API}/me/profile/signature-photo", json={"enabled": True})
    assert r.status_code == 200 and r.json()["enabled"] is True
    token = r.json()["token"]
    assert len(token) >= 24
    assert pro.get(f"{API}/auth/me").json()["profile"]["signature_photo_token"] == token
    pub = requests.get(f"{API}/public/signature-photo/{token}", timeout=15)
    assert pub.status_code == 200 and pub.headers["content-type"] == "image/jpeg"
    im = Image.open(io.BytesIO(pub.content))
    assert im.size == (160, 160)  # non-square upload is centre-cropped for round avatars
    assert requests.get(f"{API}/public/signature-photo/{token[:-1]}x", timeout=10).status_code == 404
    assert requests.get(f"{API}/public/signature-photo/short", timeout=10).status_code == 404
    # same token is kept when re-enabled; revoked when switched off
    assert pro.put(f"{API}/me/profile/signature-photo", json={"enabled": True}).json()["token"] == token
    assert pro.put(f"{API}/me/profile/signature-photo", json={"enabled": False}).json() == {"enabled": False, "token": None}
    assert requests.get(f"{API}/public/signature-photo/{token}", timeout=10).status_code == 404
    assert "signature_photo_token" not in pro.get(f"{API}/auth/me").json()["profile"]


def test_removing_headshot_revokes_public_photo():
    pro = new_user(API, "professional", "Sig Photo Pro 2")
    pro.post(f"{API}/me/profile/image/headshot", files={"file": ("me.png", _png(), "image/png")})
    token = pro.put(f"{API}/me/profile/signature-photo", json={"enabled": True}).json()["token"]
    assert requests.get(f"{API}/public/signature-photo/{token}", timeout=15).status_code == 200
    assert pro.delete(f"{API}/me/profile/image/headshot").status_code == 200
    assert requests.get(f"{API}/public/signature-photo/{token}", timeout=10).status_code == 404
    # court accounts cannot publish a signature photo (professionals and admins only)
    judge = new_user(API, "judge", "Sig Judge")
    assert judge.put(f"{API}/me/profile/signature-photo", json={"enabled": True}).status_code == 403
