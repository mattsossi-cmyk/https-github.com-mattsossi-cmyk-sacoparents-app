"""Checks the challenge inside a Wix-style sandboxed embed, and measures the box height Wix needs. Run: python3 tests/test_wix_embed.py"""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "20-second-challenge-preview.html"
HARNESS = ROOT / "tests" / "_wix_harness.html"
SANDBOX = "allow-same-origin allow-forms allow-popups allow-scripts allow-pointer-lock"  # Wix's documented flags
HARNESS.write_text(
    f'<!DOCTYPE html><meta charset="utf-8"><body style="margin:0">'
    f'<iframe id="embed" sandbox="{SANDBOX}" src="{FILE.as_uri()}" style="border:0;width:100%;height:1400px"></iframe>'
)
results = []


def check(name, cond, detail=""):
    results.append(bool(cond))
    print(("PASS  " if cond else "FAIL  ") + name + (f"  -> {detail}" if detail and not cond else ""))


def frame(page):
    page.wait_for_selector("#embed")
    f = page.frame_locator("#embed")
    f.locator("#tile-challenge").wait_for()
    return f


def popup_url(ctx, page, action):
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


with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    ctx = browser.new_context(viewport={"width": 390, "height": 900})
    ctx.route("https://**/*", lambda r: r.fulfill(status=200, body="<p>ok</p>", content_type="text/html"))
    page = ctx.new_page()
    page.goto(HARNESS.as_uri())
    f = frame(page)
    check("preview note hidden inside Wix", not f.locator("#preview-badge").is_visible())
    check("help-line links open a new tab", f.locator("footer.hotline a").first.get_attribute("target") == "_blank")
    for tile, path in (("#tile-self", "/self-journey"), ("#tile-court", "/court-ordered-path"), ("#tile-comm", "/communication-builder")):
        url = popup_url(ctx, page, lambda: f.locator(tile).click())
        check(f"{tile} opens sacoparents.com{path} in a new tab", url == "https://www.sacoparents.com" + path, url)
        check(f"{tile}: challenge stays on Pick your path", f.locator("#view-path").is_visible())
    f.locator("#tile-challenge").click()
    for _ in range(3):
        f.locator("#nav-next").click()
    url = popup_url(ctx, page, lambda: f.locator("#final-comm").click())
    check("final Communication Builder button opens /communication-builder", url == "https://www.sacoparents.com/communication-builder", url)
    check("...and the challenge resets to Pick your path", f.locator("#view-path").is_visible())
    f.locator("#tile-challenge").click()
    for _ in range(3):
        f.locator("#nav-next").click()
    url = popup_url(ctx, page, lambda: f.locator("#final-path").click())
    check("Back to Pick your path opens the sacoparents.com home page", url == "https://www.sacoparents.com/", url)
    f.locator("#tile-challenge").click()
    f.locator("#nav-next").click()
    f.locator("#timer-start").click()
    page.wait_for_timeout(1200)
    check("timer runs inside the Wix sandbox", f.locator("#timer-num").inner_text() in ("19", "18"))
    url = popup_url(ctx, page, lambda: f.locator("#quick-exit").click())
    check("Quick Exit opens a neutral site in a new tab", url.startswith("https://www.google.com/"), url)
    check("Quick Exit empties the challenge box", f.locator("body").inner_text().strip() == "")
    ctx.close()

    # Height Wix needs so nothing scrolls inside the box, per width.
    print("\nBox height needed (px):")
    for w in (320, 360, 390, 430, 560, 768):
        ctx = browser.new_context(viewport={"width": w, "height": 600})
        page = ctx.new_page()
        page.goto(FILE.as_uri())
        page.evaluate("document.getElementById('preview-badge').hidden = true")
        hs = {}
        measure = lambda: page.evaluate("Math.ceil(document.querySelector('main').getBoundingClientRect().height + document.querySelector('.topbar').offsetHeight + document.querySelector('footer.hotline').offsetHeight)")
        hs["path"] = measure()
        page.locator("#tile-challenge").click()
        for n in (1, 2, 3, 4):
            if n == 2:
                page.evaluate("document.getElementById('breath').textContent = 'Take a breath.'")
            hs[n] = measure()
            if n < 4:
                page.locator("#nav-next").click()
        print(f"  width {w}: tallest {max(hs.values())}  {hs}")
        ctx.close()
    browser.close()
HARNESS.unlink()
print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
