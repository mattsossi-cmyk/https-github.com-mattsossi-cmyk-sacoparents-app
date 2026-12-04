"""Checks the challenge inside a Wix-style sandboxed embed, with and without photos, and measures the box height Wix needs.
Run: python3 tests/test_wix_embed.py"""
import os, pathlib, re, sys, urllib.parse
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "20-second-challenge-preview.html"
TESTS = ROOT / "tests"
SHOTS = ROOT / "screenshots"
EXE = next((p for p in ("/usr/lib/chromium/chromium", "/usr/bin/chromium") if os.path.exists(p)), None)
SANDBOX = "allow-same-origin allow-forms allow-popups allow-scripts allow-pointer-lock"  # Wix's documented flags
KEYS = ("banner", "reactive", "proactive", "communication", "strengths", "agreement")
MINE = "Running about 15 minutes behind. I will text when I am close."
# The longest reply the box allows (240 characters), to size the Wix box for the worst case.
LONGEST = ("I am sorry, I am running about fifteen minutes behind because of traffic on the highway. I will text you as soon as "
           "I am ten minutes away so you both know when to expect me, and I will make sure the handover is quick and calm for her today.")
assert len(LONGEST) == 240, len(LONGEST)
FB = "https://www.facebook.com/sharer/sharer.php?u=https%3A%2F%2Fwww.sacoparents.com%2F"
MONDAY = 20003  # days since 1970: Monday 7 October 2024
PIN = "Date.now = function () { return %d * 864e5 + 3600e3; }; Date.prototype.getTimezoneOffset = function () { return 0; };"


def stand_in(n):
    """A stand-in picture (not a real photo): a wide frame with a centred circle, to show how photos get cropped."""
    hue = n * 55
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 1000'><rect width='1600' height='1000' fill='hsl({hue} 35% 62%)'/>"
           f"<rect x='40' y='40' width='1520' height='920' fill='none' stroke='white' stroke-width='12'/>"
           f"<circle cx='800' cy='500' r='260' fill='hsl({hue} 40% 38%)'/>"
           f"<text x='800' y='540' font-size='120' text-anchor='middle' fill='white' font-family='Arial'>Photo {n}</text></svg>")
    return "data:image/svg+xml," + urllib.parse.quote(svg)


html = FILE.read_text()
with_photos = html
for n, key in enumerate(KEYS, 1):
    assert f'{key}: ""' in with_photos, key
    with_photos = with_photos.replace(f'{key}: ""', f'{key}: "{stand_in(n)}"', 1)
PHOTO_FILE = TESTS / "_with_photos.html"
PHOTO_FILE.write_text(with_photos)
# The file as it will be once the six draft scenarios are approved.
TEXTS = re.findall(r'\n      text: "([^"]+)"', html)
APPROVED_FILE = TESTS / "_approved.html"
APPROVED_FILE.write_text(with_photos.replace(", draft: true,", ","))


def harness(src, height):
    h = TESTS / "_wix_harness.html"
    h.write_text(f'<!DOCTYPE html><meta charset="utf-8"><body style="margin:0;background:#fff">'
                 f'<iframe id="embed" sandbox="{SANDBOX}" src="{src.as_uri()}" style="border:0;display:block;width:100%;height:{height}px"></iframe>')
    return h


results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS  " if cond else "FAIL  ") + name + (f"  -> {detail}" if detail and not cond else ""))


def frame(page):
    f = page.frame_locator("#embed")
    f.locator("#start").wait_for()
    return f


def popup_url(ctx, action):
    with ctx.expect_page() as info:
        action()
    pop = info.value
    try:
        pop.wait_for_url("https://**", timeout=5000)
    except Exception:  # noqa: BLE001
        pass
    url = pop.url or "(no url)"
    pop.close()
    return url


def to_futures(f, reply=1):
    f.locator("#start").click()
    f.locator("#skip-pause").click()
    f.locator(f'[data-testid="reply-{reply}"]').click()


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE) if EXE else p.chromium.launch()

    # ---------- as pasted today: no photo links yet ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 1150})
    ctx.route("https://**/*", lambda r: r.fulfill(status=200, body="<p>ok</p>", content_type="text/html"))
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(harness(FILE, 1150).as_uri())
    f = frame(page)
    reqs.clear()
    check("inside Wix: preview note hidden", not f.locator("#preview-badge").is_visible())
    check("inside Wix: the list for reviewing draft scenarios is not there", not f.locator("#preview-tools").is_visible() and f.locator(".pick").count() == 0)
    check("inside Wix with no photo links: no empty photo spaces are shown",
          f.locator(".photo").count() == 0 and f.locator("#view-banner.no-photo").count() == 1)
    check("help-line links open a new tab", all(a.get_attribute("target") == "_blank" for a in f.locator("footer.hotline a").all()))
    url = popup_url(ctx, lambda: f.locator('[data-testid="banner-safety-link"]').click())
    check("banner 'Start with Safety First' opens /safety-first in a new tab", url == "https://www.sacoparents.com/safety-first", url)
    url = popup_url(ctx, lambda: f.locator('[data-testid="hotline-safety-first"]').click())
    check("footer 'Safety First' opens /safety-first in a new tab", url == "https://www.sacoparents.com/safety-first", url)
    f.locator("#start").click()
    page.wait_for_timeout(1300)
    check("the pause counts down inside the Wix sandbox", f.locator("#timer-num").inner_text() in ("19", "18"), f.locator("#timer-num").inner_text())
    f.locator("#skip-pause").click()
    f.locator('[data-testid="reply-2"]').click()
    f.locator("#nav-next").click()
    check("meter works inside Wix (reply 2 = Neutral)", f.locator("#zones li.on .zone-name").inner_text() == "Neutral")
    f.locator("#nav-next").click()
    f.locator("#own-text").press_sequentially(MINE)
    f.locator("#own-compare").click()
    check("typing a reply works inside Wix and shows beside the example",
          f.locator("#own-shown").inner_text() == "“" + MINE + "”" and f.locator("#example-shown").is_visible())
    f.locator('[data-testid="check-2"]').check()
    check("self-check boxes tick inside Wix", f.locator('[data-testid="check-2"]').is_checked())
    f.locator("#nav-next").click()
    for tid, path in (("next-communication", "/communication-builder"), ("next-strengths", "/self-journey"),
                      ("next-agreement", "/mediation"), ("next-safety-link", "/safety-first")):
        url = popup_url(ctx, lambda: f.locator(f'[data-testid="{tid}"]').click())
        check(f"{tid} opens sacoparents.com{path} in a new tab", url == "https://www.sacoparents.com" + path, url)
        check(f"{tid}: the challenge stays where it was", f.locator('.screen[data-screen="5"]').is_visible())
    sent = [u for u in reqs if "sacoparents.com" not in u]
    check("no requests made by the box itself", sent == [], sent)
    check("the typed reply is in no web address", not any("15" in u or "minutes" in u for u in reqs), reqs)
    url = popup_url(ctx, lambda: f.locator('[data-testid="share-facebook"]').click())
    check("'Share on Facebook' opens Facebook's share window in a new tab, carrying only the site address", url == FB, url)
    check("sharing leaves the challenge where it was", f.locator('.screen[data-screen="5"]').is_visible())
    url = popup_url(ctx, lambda: f.locator("#quick-exit").click())
    check("Quick Exit opens a neutral site in a new tab", url.startswith("https://www.google.com/"), url)
    check("Quick Exit empties the challenge box, typed reply included",
          f.locator("body").inner_text().strip() == "" and f.locator("textarea").count() == 0)
    ctx.close()

    # ---------- daily scenarios: drafts stay off Wix until approved ----------
    def texts_by_day(src):
        out = []
        for d in range(7):
            c = browser.new_context(viewport={"width": 390, "height": 900})
            c.add_init_script(PIN % (MONDAY + d))
            pg = c.new_page()
            pg.goto(harness(src, 900).as_uri())
            out.append(frame(pg).locator("#incoming").text_content())
            c.close()
        return out

    check("the file holds seven scenarios, six still marked as drafts", len(TEXTS) == 7 and html.count("draft: true,") == 6, len(TEXTS))
    check("on Wix today: drafts never show, every day is the approved late-pickup text", texts_by_day(FILE) == [TEXTS[0]] * 7)
    check("once approved: Wix shows a different scenario each day, Monday to Sunday", texts_by_day(APPROVED_FILE) == TEXTS)

    # ---------- with photo links filled in ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 1150})
    page = ctx.new_page()
    page.goto(harness(PHOTO_FILE, 1150).as_uri())
    f = frame(page)
    check("with photo links: six photos, none left as a marked space",
          f.locator(".photo img").count() == 6 and f.locator(".photo.is-space").count() == 0)
    check("photos are decorative for screen readers (empty alt)", all(i.get_attribute("alt") == "" for i in f.locator(".photo img").all()))
    check("banner photo is displayed", f.locator(".hero-photo img").evaluate("i => i.complete && i.naturalWidth > 0 && i.getBoundingClientRect().height > 100"))
    ctx.close()

    # ---------- screenshots inside the box ----------
    for label, w, h in (("390", 390, 1150), ("desktop", 1280, 860)):
        for variant, src in (("photos", PHOTO_FILE), ("nophotos", FILE)):
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 500 else 1)
            page = ctx.new_page()
            page.goto(harness(src, h).as_uri())
            f = frame(page)

            def shot(name):
                page.wait_for_timeout(600)
                page.screenshot(path=str(SHOTS / f"wix-{variant}-{name}-{label}.png"))

            shot("0-banner")
            to_futures(f)
            shot("2-futures")
            f.locator("#nav-next").click()
            f.locator("#nav-next").click()
            f.locator("#own-text").fill(MINE)
            f.locator("#own-compare").click()
            shot("4-compare")
            f.locator("#nav-next").click()
            shot("5-next")
            ctx.close()

    # ---------- height Wix needs so nothing scrolls inside the box ----------
    def heights(src, w, day=None):
        ctx = browser.new_context(viewport={"width": w, "height": 400})
        if day is not None:
            ctx.add_init_script(PIN % day)
        page = ctx.new_page()
        page.goto(harness(src, 300).as_uri())
        f = frame(page)
        tall = lambda: f.locator("html").evaluate("e => e.scrollHeight")
        hs = {"banner": tall()}
        f.locator("#start").click()
        hs["pause"] = tall()
        f.locator("#skip-pause").click()
        hs["choices"] = tall()
        f.locator('[data-testid="reply-1"]').click()
        hs["futures"] = tall()
        f.locator("#nav-next").click()
        hs["meter"] = tall()
        f.locator("#nav-next").click()
        f.locator("#own-text").fill(LONGEST)
        hs["write"] = tall()
        f.locator("#own-compare").click()
        hs["compare"] = tall()
        f.locator("#nav-next").click()
        hs["next"] = tall()
        ctx.close()
        return hs

    today = {}
    for variant, src in (("with photos", PHOTO_FILE), ("no photos yet", FILE)):
        print(f"\nBox height needed, {variant} (px). 'compare' and 'next' use the longest reply allowed:")
        for w in (320, 360, 390, 430, 560, 768, 1024, 1280):
            hs = heights(src, w)
            today.setdefault(w, max(hs.values()))
            print(f"  width {w}: tallest {max(hs.values())}  {hs}")
    for w in (320, 1280):
        days = [max(heights(APPROVED_FILE, w, MONDAY + d).values()) for d in range(7)]
        check(f"once approved, no day's scenario needs a taller box than today at width {w}", max(days) <= today[w], days)
    browser.close()

for tmp in ("_wix_harness.html", "_with_photos.html", "_approved.html"):
    (TESTS / tmp).unlink()
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
