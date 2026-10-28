"""Prints the new Mother's and Father's Foundation Statements (frontend/public/foundation/*.html) to US Letter PDFs,
exactly as the statement's own "Print / Save PDF" lays them out, blank.

Run: cd /app && python scripts/build_foundation_statement_html_pdf.py
Out: frontend/public/downloads/sacoparents-{mother|father}-foundation-statement.pdf
"""
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "frontend/public/foundation"
OUT = ROOT / "frontend/public/downloads"


async def main() -> None:
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
        page = await browser.new_page()
        for role in ("mother", "father"):
            await page.goto((SRC / f"{role}-foundation-statement.html").as_uri() + "?embed=1", wait_until="networkidle")
            await page.emulate_media(media="print")
            out = OUT / f"sacoparents-{role}-foundation-statement.pdf"
            await page.pdf(path=str(out), format="Letter", print_background=True, prefer_css_page_size=True)
            print(out.name, out.stat().st_size)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
