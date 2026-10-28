# Playwright body: check the 5 new items in the Co-Parenting Agreement at 390px
# ruff: noqa: F821  (login, BASE, ack and NAMES come from the exec'd ui_statement_iter196.py)
exec(open('/app/backend/tests/ui_statement_iter196.py').read(), globals())


async def check_agreement(page, email, tag):
    await login(page, email)
    await page.goto(BASE + "/coparenting-agreement")
    await page.wait_for_timeout(5000)
    await ack(page)
    fr = next((f for f in page.frames if "coparenting-agreement.html" in f.url), None)
    if not fr:
        print(tag, "agreement iframe not found", [f.url for f in page.frames])
        return
    print(tag, "page scrollWidth", await page.evaluate("document.documentElement.scrollWidth"),
          "iframe scrollWidth", await fr.evaluate("document.documentElement.scrollWidth"))
    for n in NAMES:
        loc = fr.locator(f'#item-{n}')
        if await loc.count() == 0:
            print(tag, n, "MISSING")
            continue
        info = await loc.evaluate("""el => ({sec: (el.closest('section,[id^=sec],[data-sec]')||{}).id || '',
            h: ((el.closest('section,.topic,.sec')||el.parentElement).querySelector('h2,h3')||{}).textContent || '',
            pill: (el.querySelector('.pill')||{}).textContent, val: (el.querySelector('.item-value')||{}).textContent,
            cls: el.className, vis: !!el.offsetParent, w: el.scrollWidth, cw: el.clientWidth})""")
        print(tag, n, info)
