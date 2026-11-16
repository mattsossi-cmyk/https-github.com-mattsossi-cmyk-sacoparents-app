"""Public share card for the SA CoParents app: a crawler-readable landing page (Open Graph / Twitter tags) + a 1200x630 PNG card."""
import io
import os
from functools import lru_cache
from html import escape

from fastapi import APIRouter, Response
from fastapi.responses import HTMLResponse
from PIL import Image, ImageDraw, ImageFont

from core import app_url

APP_SITE = "https://sacoparentsapp.online"
TITLE = "SA CoParents"
TAGLINE = "Begin with reflection. Build alignment. Create better agreements."
BLURB = ("Helps separated parents identify their child's needs, find shared understanding, "
         "name differences without blame, and explore options for moving forward.")
_STATIC = os.path.join(os.path.dirname(__file__), "static")
_FONT = "/usr/share/fonts/truetype/liberation/LiberationSans-{}.ttf"


def _font(style: str, size: int):
    try:
        return ImageFont.truetype(_FONT.format(style), size)
    except OSError:
        return ImageFont.load_default()


def _wrap(draw, text: str, font, width: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def _qr(url: str, size: int) -> Image.Image:
    import qrcode
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=1)
    q.add_data(url)
    q.make(fit=True)
    return q.make_image(fill_color="#3D1A78", back_color="white").convert("RGB").resize((size, size), Image.NEAREST)


@lru_cache(maxsize=1)
def qr_png() -> bytes:
    out = io.BytesIO()
    _qr(APP_SITE, 600).save(out, "PNG")
    return out.getvalue()


@lru_cache(maxsize=1)
def card_png() -> bytes:
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), "#3D1A78")
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 14, W, H], fill="#F5B52E")
    logo = Image.open(os.path.join(_STATIC, "sacoparents-app-logo.png")).convert("RGBA").resize((240, 240))
    mask = Image.new("L", logo.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, 240, 240], radius=48, fill=255)
    im.paste(logo, (110, 70), Image.composite(logo, Image.new("RGBA", logo.size, (0, 0, 0, 0)), mask).split()[3])
    d.rounded_rectangle([110, 340, 350, 580], radius=18, fill="#FFFFFF")
    im.paste(_qr(APP_SITE, 216), (122, 352))
    d.text((230, 586), "Scan to open the app", font=_font("Regular", 20), fill="#E9E2F5", anchor="mt")
    x = 440
    d.text((x, 130), TITLE, font=_font("Bold", 92), fill="#FFFFFF")
    y = 250
    for line in _wrap(d, TAGLINE, _font("Bold", 42), W - x - 70):
        d.text((x, y), line, font=_font("Bold", 42), fill="#F5B52E")
        y += 54
    y += 14
    for line in _wrap(d, BLURB, _font("Regular", 27), W - x - 70)[:3]:
        d.text((x, y), line, font=_font("Regular", 27), fill="#E9E2F5")
        y += 36
    d.text((x, max(y + 22, H - 90)), "sacoparentsapp.online", font=_font("Regular", 30), fill="#FFFFFF")
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True)
    return out.getvalue()


def build_router() -> APIRouter:
    r = APIRouter()

    @r.get("/share/sacoparents/card.png")
    async def share_card():
        return Response(content=card_png(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    @r.get("/share/sacoparents/qr.png")
    async def share_qr():
        return Response(content=qr_png(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    @r.get("/share/sacoparents/handout", response_class=HTMLResponse)
    async def share_handout():
        """Printable one-page handout: logo, tagline, big QR code and the address."""
        base = app_url()
        t, tag, blurb = escape(TITLE), escape(TAGLINE), escape(BLURB)
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{t} — handout</title>
<style>@page{{size:letter;margin:0.6in}}body{{margin:0;font-family:Arial,Helvetica,sans-serif;color:#1F2A44;background:#fff}}
.sheet{{max-width:7.3in;margin:0 auto;padding:32px 24px;text-align:center}}.logo{{width:140px;height:140px;border-radius:28px}}
h1{{font-size:40px;margin:18px 0 6px;color:#3D1A78}}.tag{{font-size:20px;font-weight:bold;color:#8a5a00;margin:0 0 14px}}p{{font-size:16px;line-height:1.5;max-width:520px;margin:0 auto 22px}}
.qr{{width:300px;height:300px;border:10px solid #3D1A78;border-radius:18px;padding:8px}}.url{{font-size:26px;font-weight:bold;color:#3D1A78;margin-top:16px}}
.bar{{height:10px;background:#F5B52E;margin:28px auto 0;max-width:520px;border-radius:5px}}.np{{margin:18px 0}}@media print{{.np{{display:none}}}}
button{{font:inherit;padding:10px 18px;border-radius:999px;border:0;background:#3D1A78;color:#fff;font-weight:bold;cursor:pointer}}</style></head>
<body><div class="sheet"><img class="logo" src="{base}/api/share/sacoparents/logo.png" alt="{t} logo"><h1>{t}</h1><div class="tag">{tag}</div><p>{blurb}</p>
<img class="qr" src="{base}/api/share/sacoparents/qr.png" alt="QR code to {APP_SITE}" data-testid="handout-qr"><div class="url">{APP_SITE.replace("https://", "")}</div>
<div class="bar"></div><div class="np"><button onclick="window.print()" data-testid="handout-print">Print this handout</button></div></div></body></html>"""

    @r.get("/share/sacoparents/logo.png")
    async def share_logo():
        with open(os.path.join(_STATIC, "sacoparents-app-logo.png"), "rb") as f:
            return Response(content=f.read(), media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})

    @r.get("/share/sacoparents", response_class=HTMLResponse)
    async def share_page():
        """What texts, email clients and social apps unfurl; people are sent on to the app."""
        base = app_url()
        page, img = f"{base}/api/share/sacoparents", f"{base}/api/share/sacoparents/card.png"
        t, tag, blurb = escape(TITLE), escape(TAGLINE), escape(BLURB)
        return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t} — {tag}</title>
<meta name="description" content="{blurb}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{t}"><meta property="og:url" content="{page}">
<meta property="og:title" content="{t} — {tag}"><meta property="og:description" content="{blurb}">
<meta property="og:image" content="{img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{t} logo and tagline">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{t} — {tag}"><meta name="twitter:description" content="{blurb}"><meta name="twitter:image" content="{img}">
<meta name="theme-color" content="#3D1A78"><link rel="canonical" href="{page}">
<meta http-equiv="refresh" content="2; url={APP_SITE}">
<style>body{{margin:0;font-family:Arial,Helvetica,sans-serif;background:#3D1A78;color:#fff;display:flex;min-height:100vh;align-items:center;justify-content:center;text-align:center;padding:24px}}
a{{color:#F5B52E;font-weight:bold}}img{{max-width:100%;border-radius:16px;box-shadow:0 12px 40px rgba(0,0,0,.35)}}</style></head>
<body><main><img src="{img}" width="600" alt="{t} share card"><p>Taking you to <a href="{APP_SITE}" data-testid="share-page-link">{APP_SITE.replace("https://", "")}</a>…</p></main></body></html>"""

    return r
