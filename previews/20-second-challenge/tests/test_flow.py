"""Tests + screenshots for the 20-Second Challenge preview. Run: python3 tests/test_flow.py"""
import pathlib, sys, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "20-second-challenge-preview.html").as_uri()
SHOTS = ROOT / "screenshots"
SHOTS.mkdir(exist_ok=True)
EXPECTED = {
    1: ["What can you do in 20 seconds?", "You can start an argument.",
        "You can send an angry text.", "You can make an already difficult situation worse."],
    2: ["Or you can choose a different direction.", "Pause. Reflect. Think about your child.",
        "20", "Start 20 seconds"],
    3: ["Change an accusation into a question.",
        "Change a complaint into a constructive suggestion.",
        "Choose cooperation over conflict when it is safe to do so."],
    4: ["Twenty seconds may not change your relationship overnight, but it can change what happens next.",
        "Take the SA CoParents 20-Second Challenge.",
        "Because better decisions today can create a better tomorrow for your child.",
        "SA CoParents — Alignment into Agreement.",
        "Back to Pick your path", "Open the Communication Builder"],
}
INIT = """
window.__writes = [];
['setItem','removeItem','clear'].forEach(function (m) {
  var o = Storage.prototype[m];
  Storage.prototype[m] = function () { window.__writes.push('storage.' + m); return o.apply(this, arguments); };
});
var d = Object.getOwnPropertyDescriptor(Document.prototype, 'cookie');
Object.defineProperty(document, 'cookie', {
  get: function () { return d.get.call(document); },
  set: function (v) { window.__writes.push('cookie'); d.set.call(document, v); }
});
var io = indexedDB.open.bind(indexedDB);
indexedDB.open = function () { window.__writes.push('indexedDB'); return io.apply(null, arguments); };
['fetch','XMLHttpRequest','WebSocket','EventSource'].forEach(function (n) {
  var O = window[n]; if (!O) return;
  window[n] = function () { window.__writes.push('net.' + n); return Reflect.construct ? (n === 'fetch' ? O.apply(window, arguments) : Reflect.construct(O, arguments)) : O.apply(window, arguments); };
});
var sb = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
if (sb) navigator.sendBeacon = function () { window.__writes.push('net.beacon'); return sb.apply(null, arguments); };
"""
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS  " if cond else "FAIL  ") + name + (("  -> " + str(detail)) if detail and not cond else ""))
def lines(page):
    txt = page.locator(".screen:not([hidden])").inner_text()
    return [l.strip() for l in txt.splitlines() if l.strip()]
def new_page(browser, w, h, scheme="light"):
    ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, device_scale_factor=2 if w < 500 else 1)
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(URL)
    reqs.clear()  # ignore the load of the file itself
    return ctx, page, reqs
def no_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    # ---------- functional run at 360px ----------
    ctx, page, reqs = new_page(browser, 360, 740)
    tiles = page.locator(".tile .tile-title").all_inner_texts()
    check("new tile sits directly below Communication Builder",
          tiles.index("20-Second Challenge") == tiles.index("Communication Builder") + 1, tiles)
    t = page.locator("#tile-challenge")
    check("tile text exact",
          [s.strip() for s in t.inner_text().splitlines() if s.strip()] ==
          ["20-Second Challenge", "Pause before you reply.", "Only on your screen. Nothing is saved."],
          t.inner_text())
    check("path page: no horizontal overflow at 360px", no_overflow(page))
    t.click()
    check("tile opens the flow on screen 1",
          page.locator("#view-flow").is_visible() and page.evaluate("__challengeState.screen") == 1)
    for n in (1, 2, 3, 4):
        check(f"screen {n} exact text", lines(page) == EXPECTED[n], lines(page))
        check(f"screen {n}: Quick Exit + hotline footer visible",
              page.locator("#quick-exit").is_visible() and page.locator("footer.hotline").is_visible()
              and "In danger?" in page.locator("footer.hotline").inner_text())
        check(f"screen {n}: Back and Skip present",
              page.locator("#nav-back").is_visible() and page.locator("#nav-skip").is_visible())
        check(f"screen {n}: no horizontal overflow at 360px", no_overflow(page))
        small = page.evaluate("""Array.from(document.querySelectorAll('#view-flow button, .quick-exit'))
            .filter(b => b.offsetParent).map(b => b.getBoundingClientRect())
            .filter(r => r.height < 44 || r.width < 44).length""")
        check(f"screen {n}: tap targets >= 44px", small == 0, small)
        if n < 4:
            page.locator("#nav-next").click()
    check("Next is not shown on the last screen", not page.locator("#nav-next").is_visible())
    # Back walks 4 -> 1, then leaves the flow
    for n in (3, 2, 1):
        page.locator("#nav-back").click()
        check(f"Back goes to screen {n}", page.evaluate("__challengeState.screen") == n)
    page.locator("#nav-back").click()
    check("Back on screen 1 returns to Pick your path", page.locator("#view-path").is_visible())
    # Skip from each of screens 1-4 closes and resets
    for n in (1, 2, 3, 4):
        page.locator("#tile-challenge").click()
        for _ in range(n - 1):
            page.locator("#nav-next").click()
        page.locator("#nav-skip").click()
        check(f"Skip on screen {n} closes the flow and resets",
              page.locator("#view-path").is_visible()
              and page.evaluate("__challengeState.screen === 0 && __challengeState.remaining === 20 && !__challengeState.running"))
    # Next works before the timer ends; no auto-advance; reopening resets
    page.locator("#tile-challenge").click(); page.locator("#nav-next").click()
    page.locator("#timer-start").click()
    page.wait_for_timeout(2300)
    mid = page.evaluate("__challengeState.remaining")
    check("timer is counting down after start", 16 <= mid <= 18, mid)
    page.locator("#nav-next").click()
    check("Next works before the timer ends", page.evaluate("__challengeState.screen") == 3)
    page.keyboard.press("Escape")
    page.locator("#tile-challenge").click()
    check("closing resets: reopens on screen 1", page.evaluate("__challengeState.screen") == 1)
    page.locator("#nav-next").click()
    check("closing resets: timer back to 20, not running",
          page.locator("#timer-num").inner_text() == "20" and not page.evaluate("__challengeState.running"))
    # Full countdown 20 -> 0, with announcements only at 20, 10, 0
    page.evaluate("""() => {
      window.__seen = []; window.__said = [];
      new MutationObserver(() => __seen.push(Number(document.getElementById('timer-num').textContent)))
        .observe(document.getElementById('timer-num'), {childList: true, characterData: true, subtree: true});
      new MutationObserver(() => { var t = document.getElementById('timer-live').textContent; if (t) __said.push(t); })
        .observe(document.getElementById('timer-live'), {childList: true, characterData: true, subtree: true});
    }""")
    t0 = time.time()
    page.locator("#timer-start").click()
    check("Start button shows a non-colour 'busy' state (aria-disabled)",
          page.locator("#timer-start").get_attribute("aria-disabled") == "true")
    page.wait_for_function("__challengeState.remaining === 0", timeout=30000)
    elapsed = time.time() - t0
    seen = [20] + page.evaluate("__seen")
    dedup = [v for i, v in enumerate(seen) if i == 0 or v != seen[i - 1]]
    check("timer counts 20 to 0, every second", dedup == list(range(20, -1, -1)), dedup)
    check("countdown takes ~20 seconds", 19.5 <= elapsed <= 21.5, round(elapsed, 2))
    check('"Take a breath." shown at 0', page.locator("#breath").inner_text() == "Take a breath.")
    said = page.evaluate("__said")
    check("screen reader announcements only at 20, 10 and 0",
          said == ["20 seconds", "10 seconds", "Take a breath."], said)
    page.wait_for_timeout(2500)
    check("does not auto-advance at 0", page.evaluate("__challengeState.screen") == 2)
    page.screenshot(path=str(SHOTS / "screen-2-timer-done-390.png")) if False else None
    # Final buttons
    page.locator("#nav-next").click(); page.locator("#nav-next").click()
    page.locator("#final-comm").click()
    check('"Open the Communication Builder" opens it and resets the flow',
          page.locator("#view-comm").is_visible() and page.evaluate("__challengeState.screen") == 0)
    page.locator("#comm-back").click()
    page.locator("#tile-challenge").click()
    for _ in range(3): page.locator("#nav-next").click()
    page.locator("#final-path").click()
    check('"Back to Pick your path" returns and resets',
          page.locator("#view-path").is_visible() and page.evaluate("__challengeState.screen") == 0)
    # Privacy
    check("no network requests during the flow", reqs == [], reqs)
    check("no storage / cookie / network API calls", page.evaluate("__writes") == [], page.evaluate("__writes"))
    check("localStorage, sessionStorage and cookies are empty",
          page.evaluate("localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ''"))
    html = (ROOT / "20-second-challenge-preview.html").read_text()
    check("no external scripts, styles, fonts or images in the file",
          all(s not in html for s in ("<script src", "<link", "@import", "url(", "<img", "@font-face")))
    ctx.close()
    # ---------- reduced motion ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page(); page.goto(URL)
    page.locator("#tile-challenge").click(); page.locator("#nav-next").click()
    check("reduced motion: ring has no transition or animation",
          page.evaluate("""(() => { var s = getComputedStyle(document.getElementById('ring-bar'));
              return (s.transitionDuration === '0s' || s.transitionProperty === 'none') && s.animationName === 'none'; })()"""))
    ctx.close()
    # ---------- screenshots ----------
    for label, w, h, scheme in (("390", 390, 844, "light"), ("desktop", 1280, 800, "light"), ("390-dark", 390, 844, "dark")):
        ctx, page, reqs = new_page(browser, w, h, scheme)
        check(f"renders at {label}: path page, no overflow", no_overflow(page))
        page.screenshot(path=str(SHOTS / f"path-{label}.png"), full_page=True)
        page.locator("#tile-challenge").click()
        for n in (1, 2, 3, 4):
            check(f"renders at {label}: screen {n} visible, no overflow",
                  page.locator(f'.screen[data-screen="{n}"]').is_visible() and no_overflow(page))
            page.screenshot(path=str(SHOTS / f"screen-{n}-{label}.png"), full_page=True)
            if n < 4: page.locator("#nav-next").click()
        ctx.close()
    # timer finished state, 390
    ctx, page, reqs = new_page(browser, 390, 844)
    page.locator("#tile-challenge").click(); page.locator("#nav-next").click()
    page.locator("#timer-start").click()
    page.wait_for_timeout(8300)
    page.screenshot(path=str(SHOTS / "screen-2-running-390.png"), full_page=True)
    page.wait_for_function("__challengeState.remaining === 0", timeout=30000)
    page.wait_for_timeout(1200)
    page.screenshot(path=str(SHOTS / "screen-2-done-390.png"), full_page=True)
    ctx.close()
    browser.close()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
