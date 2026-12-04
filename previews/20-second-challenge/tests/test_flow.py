"""Tests + screenshots for the 20-Second Challenge (interactive version). Run: python3 tests/test_flow.py"""
import os, pathlib, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = ROOT / "20-second-challenge-preview.html"
URL = FILE.as_uri()
SHOTS = ROOT / "screenshots"
SHOTS.mkdir(exist_ok=True)
EXE = next((p for p in ("/usr/lib/chromium/chromium", "/usr/bin/chromium") if os.path.exists(p)), None)

INCOMING = "You’re late again. You obviously don’t care about anyone’s schedule except your own."
REPLIES = ["You’re the one who is always causing problems.", "Whatever. I’m not dealing with you.",
           "I’m running 15 minutes late. I’ll let you know when I arrive."]
OWN_CHOICE = "Write my own reply"
SAFETY = ["Experiencing threats, coercive control or family violence? You do not need to engage with the other parent.",
          "Start with Safety First", "(opens in a new tab)"]
BANNER = ["Small Decisions. Big Differences.", "Can 20 Seconds Change Your Child’s Tomorrow?",
          "One message. One decision. An opportunity to reduce conflict.", "Take the Free 20-Second Challenge",
          "No registration required · Practice at your own pace"] + SAFETY
PATHS = ["The reactive path", "Increased tension", "Unresolved disagreements", "Greater emotional strain",
         "Potential for continued litigation", "The proactive path", "Clearer communication", "Better problem-solving",
         "Greater predictability", "Opportunities for agreement"]
ROWS = ["Potential conflict escalation", "Emotional strain", "Opportunity for problem-solving", "Child-focused communication"]
METER_NOTE = "Illustrative learning tool only. Not a validated assessment or prediction of family outcomes."

MINE = "Running about 15 minutes behind. I will text when I am close."
WRITE = ["Now try it in your own words.", INCOMING, "Your reply", "Practice only. Nothing you type is saved or sent to anyone.",
         "240 characters left", "See it beside the example"]
CHECKS = ["Does it give the information the other parent needs?", "Does it leave out blame and name-calling?",
          "Does it keep the focus on your child?", "Is it short enough to read in a few seconds?"]
COMPARE = ["Now try it in your own words.", "YOUR REPLY", "“" + MINE + "”", "THE PROACTIVE EXAMPLE", "“" + REPLIES[2] + "”",
           "A quick self-check", "Tick each one you can say yes to."] + CHECKS + [
           "For your own reflection. Nothing is scored or saved.", "Edit my reply"]

NEXT_HEAD = ["You’ve taken the first step. What’s next?"]
NEXT_INVITE = ["Want to say it in your own words?", "Write my own reply"]
NEXT_REPLY = ["YOUR REPLY", "“" + MINE + "”", "See it beside the example"]
NEXT_REST = ["Improve Your Communication", "Practice with the Communication Builder.", "Communication Builder", "(opens in a new tab)",
             "Understand Your Strengths", "Begin your Self Journey.", "Explore the SA CoParents App", "(opens in a new tab)",
             "Work Toward Agreement", "Explore child-focused mediation.", "SA CoParents Mediation", "(opens in a new tab)"] + SAFETY + [
             "Small Decisions. Big Differences."]
LINKS = {"next-communication": "https://www.sacoparents.com/communication-builder", "next-strengths": "https://www.sacoparents.com/self-journey",
         "next-agreement": "https://www.sacoparents.com/mediation", "next-safety-link": "https://www.sacoparents.com/safety-first",
         "banner-safety-link": "https://www.sacoparents.com/safety-first"}
# (zone, line under the reply, card with the badge, meter levels)
LEANS = [("Reactive", "This reply leans toward the reactive path.", "reactive", ["Higher", "Higher", "Lower", "Lower"]),
         ("Neutral", "This reply sits between the two paths.", None, ["Medium"] * 4),
         ("Proactive", "This reply leans toward the proactive path.", "proactive", ["Lower", "Lower", "Higher", "Higher"])]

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
  window[n] = function () { window.__writes.push('net.' + n); return n === 'fetch' ? O.apply(window, arguments) : Reflect.construct(O, arguments); };
});
var sb = navigator.sendBeacon && navigator.sendBeacon.bind(navigator);
if (sb) navigator.sendBeacon = function () { window.__writes.push('net.beacon'); return sb.apply(null, arguments); };
"""
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name + (("  -> " + str(detail)) if detail and not cond else ""))


def lines(loc):
    return [l.strip() for l in loc.inner_text().splitlines() if l.strip()]


def new_page(browser, w, h, scheme="light", url=URL, **kw):
    ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, device_scale_factor=2 if w < 500 else 1, **kw)
    ctx.add_init_script(INIT)
    page = ctx.new_page()
    reqs = []
    page.on("request", lambda r: reqs.append(r.url))
    page.goto(url)
    reqs.clear()  # ignore the load of the file itself
    return ctx, page, reqs


def st(page, expr):
    return page.evaluate("__challengeState." + expr)


def screen(page, n):
    return page.locator(f'.screen[data-screen="{n}"]')


def no_overflow(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def small_targets(page):
    return page.evaluate("""Array.from(document.querySelectorAll('button, a.next, a.safety-link, label.check, textarea'))
        .filter(b => b.offsetParent).map(b => [b.textContent.trim().slice(0, 24), b.getBoundingClientRect()])
        .filter(([t, r]) => r.height < 44 || r.width < 44).map(([t]) => t)""")


def common(page, label):
    check(f"{label}: Quick Exit + hotline footer visible",
          page.locator("#quick-exit").is_visible() and "In danger?" in page.locator("footer.hotline").inner_text())
    check(f"{label}: no horizontal overflow at 360px", no_overflow(page))
    check(f"{label}: tap targets >= 44px", small_targets(page) == [], small_targets(page))


def pressed(page):
    return [b.get_attribute("aria-pressed") for b in page.locator(".reply").all()]


def typed(page):
    return page.locator("#own-text").input_value()


def to_choices(page):
    page.locator("#start").click()
    page.locator("#skip-pause").click()


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=EXE) if EXE else p.chromium.launch()

    # ---------- functional run at 360px ----------
    ctx, page, reqs = new_page(browser, 360, 740)
    check("opens on the banner", page.locator("#view-banner").is_visible() and not page.locator("#view-flow").is_visible())
    check("banner text exact", lines(page.locator("#view-banner")) == BANNER, lines(page.locator("#view-banner")))
    check("top line reads SA COPARENTS / THE 20-SECOND CHALLENGE",
          [l.upper() for l in lines(page.locator(".brand"))] == ["SA COPARENTS", "THE 20-SECOND CHALLENGE"], lines(page.locator(".brand")))
    check("preview: six marked photo spaces, no images loaded",
          page.locator(".photo.is-space").count() == 6 and page.locator("img").count() == 0)
    common(page, "banner")

    # The pause: full countdown 20 -> 0, then the replies appear.
    page.evaluate("""() => {
      window.__seen = []; window.__said = [];
      new MutationObserver(() => __seen.push(Number(document.getElementById('timer-num').textContent)))
        .observe(document.getElementById('timer-num'), {childList: true, characterData: true, subtree: true});
      new MutationObserver(() => { var t = document.getElementById('timer-live').textContent; if (t) __said.push(t); })
        .observe(document.getElementById('timer-live'), {childList: true, characterData: true, subtree: true});
    }""")
    t0 = time.time()
    page.locator("#start").click()
    check("button opens screen 1 with the pause running",
          page.locator("#view-flow").is_visible() and st(page, "screen") == 1 and st(page, "phase") == "pause" and st(page, "running"))
    check("screen 1 text exact (pause)",
          lines(screen(page, 1)) == ["You just received a text from your co-parent.", INCOMING,
                                     "Pause. Reflect. Think about your child.", "20", "Skip the pause"], lines(screen(page, 1)))
    check("replies are hidden during the pause", not page.locator("#choose").is_visible() and not page.locator("#nav-next").is_visible())
    check("step label 1 of 5", page.locator("#step-label").inner_text() == "1 of 5")
    common(page, "screen 1 (pause)")
    page.wait_for_function("__challengeState.phase === 'choose'", timeout=30000)
    elapsed = time.time() - t0
    seen = [20] + page.evaluate("__seen")
    dedup = [v for i, v in enumerate(seen) if i == 0 or v != seen[i - 1]]
    check("timer counts 20 to 0, every second", dedup == list(range(20, -1, -1)), dedup)
    check("countdown takes ~20 seconds", 19.5 <= elapsed <= 21.5, round(elapsed, 2))
    check("screen reader hears only '20 seconds' and '10 seconds'", page.evaluate("__said") == ["20 seconds", "10 seconds"], page.evaluate("__said"))
    check("replies appear when the pause ends, timer stopped",
          page.locator("#choose").is_visible() and not page.locator("#pause").is_visible() and not st(page, "running"))
    check("focus moves to 'How would you respond?'", page.evaluate("document.activeElement.id") == "choose-title")
    check("screen 1 text exact (choices): three replies, then 'Write my own reply'",
          lines(screen(page, 1)) == ["You just received a text from your co-parent.", INCOMING, "How would you respond?"] + REPLIES + [OWN_CHOICE],
          lines(screen(page, 1)))
    check("Next stays hidden until a reply is chosen", not page.locator("#nav-next").is_visible())
    common(page, "screen 1 (choices)")

    # Each reply -> its path, its place on the meter.
    for i, (zone, line, card, levels) in enumerate(LEANS):
        page.locator(f'[data-testid="reply-{i + 1}"]').click()
        check(f"reply {i + 1}: goes to screen 2", st(page, "screen") == 2 and st(page, "choice") == i)
        check(f"reply {i + 1}: screen 2 shows the reply and '{line}'",
              lines(page.locator(".your-reply")) == ["YOUR REPLY", "“" + REPLIES[i] + "”", line], lines(page.locator(".your-reply")))
        badges = {k: page.locator(f'.path[data-path="{k}"] .badge').is_visible() for k in ("reactive", "proactive")}
        check(f"reply {i + 1}: 'Your reply leans here' on {card or 'neither path'}", badges == {"reactive": card == "reactive", "proactive": card == "proactive"}, badges)
        if i == 0:
            check("screen 2 text exact",
                  lines(screen(page, 2)) == ["20 Seconds. Two Choices. Two Different Outcomes.", "YOUR REPLY",
                      "“" + REPLIES[0] + "”", line, PATHS[0], "Your reply leans here"] + PATHS[1:] + ["Possible outcomes, not guaranteed results."],
                  lines(screen(page, 2)))
            common(page, "screen 2")
        page.locator("#nav-next").click()
        check(f"reply {i + 1}: meter marks {zone} in words, not only colour",
              lines(page.locator("#zones li.on")) == ["Your reply", zone] and page.locator("#zones .pin:visible").count() == 1
              and page.locator("#zones li[aria-current]").count() == 1, lines(page.locator("#zones")))
        check(f"reply {i + 1}: meter levels {levels}", page.locator(".impact-level").all_inner_texts() == levels,
              page.locator(".impact-level").all_inner_texts())
        pips = page.evaluate("Array.from(document.querySelectorAll('#impact li')).map(r => r.querySelectorAll('.pips i.on').length)")
        check(f"reply {i + 1}: meter bars match the words", pips == [{"Lower": 1, "Medium": 2, "Higher": 3}[x] for x in levels], pips)
        if i == 0:
            check("screen 3 text exact",
                  lines(screen(page, 3)) == ["Conflict Impact Meter", "Your reply", "Reactive", "Neutral", "Proactive",
                      ROWS[0], "Higher", ROWS[1], "Higher", ROWS[2], "Lower", ROWS[3], "Lower", METER_NOTE, "Try another reply"],
                  lines(screen(page, 3)))
            common(page, "screen 3")
        page.locator("#try-another").click()
        check(f"reply {i + 1}: 'Try another reply' returns to the choices with no new countdown",
              st(page, "screen") == 1 and st(page, "phase") == "choose" and not st(page, "running") and page.locator("#choose").is_visible())
        check(f"reply {i + 1}: the chosen reply is marked", pressed(page) == ["true" if n == i else "false" for n in range(4)], pressed(page))

    # ---------- step 4: write your own (after the meter) ----------
    check("Next shows on screen 1 once a reply is chosen", page.locator("#nav-next").is_visible())
    for _ in range(3):
        page.locator("#nav-next").click()
    check("after the meter comes step 4 of 5, 'Now try it in your own words.'",
          st(page, "screen") == 4 and page.locator("#step-label").inner_text() == "4 of 5")
    check("screen 4 text exact (writing)", lines(screen(page, 4)) == WRITE, lines(screen(page, 4)))
    check("the proactive example is hidden until the parent has written", not page.locator("#own-result").is_visible())
    check("the step can be skipped (Next is shown)", page.locator("#nav-next").is_visible())
    box = page.locator("#own-text")
    check("text box: 240-character limit, no autofill, no spell-check service",
          [box.get_attribute(a) for a in ("maxlength", "autocomplete", "spellcheck")] == ["240", "off", "false"])
    check("text box has a visible label", page.locator('label[for="own-text"]').inner_text() == "Your reply")
    common(page, "screen 4 (writing)")
    page.locator("#own-compare").click()
    check("empty reply: asks the parent to type first, stays on the text box",
          page.locator("#own-hint").inner_text() == "Type your reply first." and page.locator("#own-write").is_visible()
          and page.evaluate("document.activeElement.id") == "own-text")
    box.fill("   \n  ")
    page.locator("#own-compare").click()
    check("spaces only count as empty", page.locator("#own-hint").inner_text() == "Type your reply first." and not page.locator("#own-result").is_visible())
    box.fill(MINE)
    check("typing clears the hint and counts down the characters left",
          page.locator("#own-hint").inner_text() == "" and page.locator("#own-count").inner_text() == f"{240 - len(MINE)} characters left",
          page.locator("#own-count").inner_text())
    page.locator("#own-compare").click()
    check("shows the reply beside the proactive example", page.locator("#own-result").is_visible() and not page.locator("#own-write").is_visible())
    check("screen 4 text exact (comparison + self-check)", lines(screen(page, 4)) == COMPARE, lines(screen(page, 4)))
    common(page, "screen 4 (comparison)")
    before = lines(page.locator("#own-result"))
    page.locator('[data-testid="check-1"]').check()
    page.locator(".check").nth(2).click()  # tapping the row ticks its box
    ticks = [c.is_checked() for c in page.locator(".check input").all()]
    check("self-check boxes tick, by box or by row", ticks == [True, False, True, False], ticks)
    check("ticking shows no score or verdict", lines(page.locator("#own-result")) == before)
    page.locator("#own-edit").click()
    check("'Edit my reply' reopens the text box with the reply, ticks cleared",
          page.locator("#own-write").is_visible() and typed(page) == MINE and page.evaluate("document.activeElement.id") == "own-text"
          and not any(c.is_checked() for c in page.locator(".check input").all()))
    box.fill('<img src=x onerror="window.__xss=1"><b>bold</b>')
    page.locator("#own-compare").click()
    page.wait_for_timeout(300)
    check("typed text is shown as plain text, never run as code",
          page.locator("#own-shown").inner_text() == '“<img src=x onerror="window.__xss=1"><b>bold</b>”'
          and page.locator("#own-shown *").count() == 0 and page.evaluate("window.__xss === undefined"))
    page.locator("#own-edit").click()
    box.fill("")
    box.press_sequentially("W" * 250)
    check("typing stops at 240 characters", len(typed(page)) == 240 and page.locator("#own-count").inner_text() == "0 characters left",
          (len(typed(page)), page.locator("#own-count").inner_text()))
    page.locator("#own-compare").click()
    check("a 240-letter word with no spaces still fits at 360px", no_overflow(page))
    page.locator("#own-edit").click()
    box.fill("  " + MINE + "\n")
    page.locator("#own-compare").click()
    check("spaces around the reply are trimmed", page.locator("#own-shown").inner_text() == "“" + MINE + "”")

    # ---------- step 5: what's next ----------
    page.locator("#nav-next").click()
    check("screen 5 text exact, with the parent's reply above the three cards",
          lines(screen(page, 5)) == NEXT_HEAD + NEXT_REPLY + NEXT_REST, lines(screen(page, 5)))
    check("step label 5 of 5, Next hidden, 'Try the challenge again' shown",
          page.locator("#step-label").inner_text() == "5 of 5" and not page.locator("#nav-next").is_visible() and page.locator("#nav-again").is_visible())
    for tid, href in LINKS.items():
        a = page.locator(f'[data-testid="{tid}"]')
        check(f"{tid} -> {href} in a new tab", a.get_attribute("href") == href and a.get_attribute("target") == "_blank" and a.get_attribute("rel") == "noopener")
    common(page, "screen 5")
    page.locator("#own-row-btn").click()
    check("last step: 'See it beside the example' opens the comparison", st(page, "screen") == 4 and page.locator("#own-result").is_visible())
    page.locator("#nav-next").click()
    for n in (4, 3, 2, 1):
        page.locator("#nav-back").click()
        check(f"Back goes to screen {n}", st(page, "screen") == n)
    check("Back to screen 1 shows the choices, not a new countdown", st(page, "phase") == "choose" and not st(page, "running"))
    page.locator("#nav-back").click()
    check("Back on screen 1 returns to the banner and resets",
          page.locator("#view-banner").is_visible() and st(page, "screen") == 0 and st(page, "choice") is None)
    check("returning to the banner wipes the typed reply", typed(page) == "" and st(page, "own") == "" and not st(page, "compared"))

    # ---------- 'Write my own reply' as the fourth choice ----------
    to_choices(page)
    check("Skip the pause shows the replies at once", st(page, "phase") == "choose" and not st(page, "running") and page.locator("#choose").is_visible())
    check("a new run starts with no reply marked", page.locator('.reply[aria-pressed="true"]').count() == 0)
    page.locator('[data-testid="reply-own"]').click()
    check("fourth choice goes straight to step 4, skipping the paths and the meter",
          st(page, "screen") == 4 and st(page, "choice") == "own" and page.locator("#step-label").inner_text() == "4 of 5")
    check("fourth choice opens an empty text box", lines(screen(page, 4)) == WRITE and typed(page) == "", lines(screen(page, 4)))
    page.locator("#nav-back").click()
    check("Back from step 4 returns to the choices, with 'Write my own reply' marked",
          st(page, "screen") == 1 and pressed(page) == ["false", "false", "false", "true"], pressed(page))
    page.locator("#nav-next").click()
    check("Next from the choices returns to step 4", st(page, "screen") == 4)
    page.locator("#nav-next").click()
    check("skipping the text box: last step invites the parent to write",
          lines(screen(page, 5)) == NEXT_HEAD + NEXT_INVITE + NEXT_REST, lines(screen(page, 5)))
    common(page, "screen 5 (invitation)")
    page.locator("#own-row-btn").click()
    check("last step: 'Write my own reply' opens the text box", st(page, "screen") == 4 and page.locator("#own-write").is_visible())
    box.fill(MINE)
    page.locator("#nav-next").click()
    check("a reply typed without comparing still shows on the last step", lines(page.locator(".own-row")) == NEXT_REPLY, lines(page.locator(".own-row")))
    page.locator("#own-row-btn").click()
    check("...and opens straight on the comparison", page.locator("#own-result").is_visible() and page.locator("#own-shown").inner_text() == "“" + MINE + "”")
    page.locator("#own-edit").click()
    page.keyboard.press("Escape")
    check("Escape while typing does not close the challenge or lose the reply", st(page, "screen") == 4 and typed(page) == MINE)
    page.locator("#nav-back").click()
    page.locator('[data-testid="reply-3"]').click()
    for _ in range(3):
        page.locator("#nav-next").click()
    check("choosing a preset reply afterwards walks all five steps", st(page, "screen") == 5 and st(page, "choice") == 2)
    page.locator("#nav-again").click()
    check("'Try the challenge again' restarts at the pause with no reply chosen",
          st(page, "screen") == 1 and st(page, "phase") == "pause" and st(page, "running") and st(page, "choice") is None
          and page.locator("#timer-num").inner_text() == "20")
    check("'Try the challenge again' wipes the typed reply", typed(page) == "" and st(page, "own") == "")
    page.wait_for_timeout(2300)
    check("countdown is running after a restart", 16 <= st(page, "remaining") <= 18, st(page, "remaining"))
    page.keyboard.press("Escape")
    check("Escape closes to the banner and stops the timer",
          page.locator("#view-banner").is_visible() and not st(page, "running") and st(page, "remaining") == 20)

    # ---------- privacy ----------
    check("no network requests during the whole run", reqs == [], reqs)
    check("no storage / cookie / network API calls", page.evaluate("__writes") == [], page.evaluate("__writes"))
    check("localStorage, sessionStorage and cookies are empty",
          page.evaluate("localStorage.length === 0 && sessionStorage.length === 0 && document.cookie === ''"))
    check("the typed reply is left nowhere on the page", page.evaluate("t => document.documentElement.innerHTML.indexOf(t) === -1", MINE))
    html = FILE.read_text()
    check("no external scripts, styles, fonts or images in the file",
          all(s not in html for s in ("<script src", "<link", "@import", "url(", "<img", "@font-face")))
    ctx.close()

    # ---------- reduced motion ----------
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    page = ctx.new_page()
    page.goto(URL)
    page.locator("#start").click()
    check("reduced motion: no transitions or animations",
          page.evaluate("""['#ring-bar', '.screen:not([hidden])', '#view-flow'].every(function (sel) {
              var s = getComputedStyle(document.querySelector(sel));
              return (s.transitionDuration === '0s' || s.transitionProperty === 'none') && s.animationName === 'none'; })"""))
    ctx.close()

    # ---------- a different scenario each day, once there is more than one ----------
    two = ROOT / "tests" / "_two_scenarios.html"
    two.write_text(html.replace("var SCENARIOS = [", 'var SCENARIOS = [{ text: "SECOND", replies: [{ text: "x", lean: "proactive" }] },', 1))
    shown = []
    for d in (20000, 20001, 20002):
        ctx = browser.new_context()
        ctx.add_init_script(f"Date.now = function () {{ return {d} * 864e5 + 3600e3; }}; Date.prototype.getTimezoneOffset = function () {{ return 0; }};")
        page = ctx.new_page()
        page.goto(two.as_uri())
        shown.append((page.locator("#incoming").inner_text(), page.locator("#example-shown").text_content()))
        ctx.close()
    two.unlink()
    check("with two scenarios, the text and its proactive example change from one day to the next",
          shown == [("SECOND", "“x”"), (INCOMING, "“" + REPLIES[2] + "”"), ("SECOND", "“x”")], shown)

    # ---------- screenshots ----------
    for label, w, h, scheme in (("390", 390, 844, "light"), ("desktop", 1280, 800, "light"), ("390-dark", 390, 844, "dark")):
        ctx, page, reqs = new_page(browser, w, h, scheme)

        def shot(name, ok):
            page.wait_for_timeout(700)
            check(f"renders at {label}: {name}, no overflow", ok and no_overflow(page))
            page.screenshot(path=str(SHOTS / f"{name}-{label}.png"), full_page=True)

        shot("0-banner", page.locator("#view-banner").is_visible())
        page.locator("#start").click()
        page.wait_for_timeout(6000)
        shot("1-pause", page.locator("#pause").is_visible())
        page.locator("#skip-pause").click()
        shot("1-choices", page.locator("#choose").is_visible())
        page.locator('[data-testid="reply-3"]').click()
        shot("2-futures", screen(page, 2).is_visible())
        page.locator("#nav-next").click()
        shot("3-meter", screen(page, 3).is_visible())
        page.locator("#nav-next").click()
        page.locator("#own-text").fill(MINE)
        shot("4-write", page.locator("#own-write").is_visible())
        page.locator("#own-compare").click()
        page.locator('[data-testid="check-1"]').check()
        page.locator('[data-testid="check-4"]').check()
        shot("4-compare", page.locator("#own-result").is_visible())
        page.locator("#nav-next").click()
        shot("5-next", screen(page, 5).is_visible())
        ctx.close()
    browser.close()

failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
