# Playwright body (exec'd by browser_automation): tick 5 new health/school checkboxes in a statement at 390px
BASE = open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0].strip()
NAMES = ["school_messages", "school_conferences", "school_iep504", "med_doctors", "med_medicines"]


async def login(page, email):
    await page.goto(BASE + "/login")
    await page.evaluate("localStorage.setItem('sac_legal_ack_v1','1')")
    await page.goto(BASE + "/login")
    await page.click('[data-testid="login-show-email-toggle"]')
    await page.fill('input[type="email"]', email)
    await page.fill('input[type="password"]', "TestPass123!")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(3000)
    await ack(page)


async def ack(page):
    if await page.locator('[data-testid="legal-ack-checkbox"]').count():
        await page.click('[data-testid="legal-ack-checkbox"]')
        await page.click('[data-testid="legal-ack-continue-button"]')
        await page.wait_for_timeout(1500)


async def goto_visible(fr, name):
    # click Next in the stepper until the checkbox is visible
    loc = fr.locator(f'input[name="{name}"]')
    for _ in range(15):
        if await loc.is_visible():
            return loc
        nxt = fr.locator('section.sheet.is-current .btn-step-next')
        if await nxt.count() == 0:
            break
        await nxt.click()
        await fr.wait_for_timeout(400)
    return loc
