"""Original Foundation Statement + Child Wellness & Growth supplement, in one PDF.

The original 3-page Foundation Statement is kept exactly as it is; the four Edition 2 sections (Emotional wellness,
Paths to growth, Activities, Smartphones and social media) are appended as blank supplement pages in the same look.

Run:     python3 /app/scripts/build_foundation_supplement.py
Output:  /app/frontend/public/downloads/sacoparents-foundation-statement-with-supplement.pdf
"""
from __future__ import annotations

import asyncio
import os
import tempfile

from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter

from build_foundation_statement_v2 import BRANDS, CSS, DOWNLOADS, body_html, footer, header

ORIGINAL = f"{DOWNLOADS}/sacoparents-foundation-statement.pdf"
OUT = f"{DOWNLOADS}/sacoparents-foundation-statement-with-supplement.pdf"
BRAND = BRANDS["sacoparents"]


def supplement_html() -> str:
    full = body_html(BRAND)
    emotional = full[full.index("<h2>Emotional Wellness"):full.index("<h2>Commitments I Am Making")]
    rest = full[full.index("<h2>Paths to Growth"):full.index("<h2>My Child&rsquo;s Future")]
    sections = []
    for c in (emotional + rest).split("<h2>")[1:]:
        c = "<h2>" + c
        i = c.find("<table")
        sections.append(f'<div class="lead">{c[:i]}</div>{c[i:]}' if i >= 0 else f'<div class="keep">{c}</div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<h1><span class="accent">Supplement:</span> Child Wellness &amp; Growth</h1>
<p class="tagline">Adds to the Child-Focused Foundation Statement on the previous pages</p>
<div class="idrow">
  <div class="idbox"><div class="k">Parent name</div><div class="v"></div></div>
  <div class="idbox"><div class="k">Children (initials &amp; ages)</div><div class="v"></div></div>
  <div class="idbox"><div class="k">Date</div><div class="v"></div></div>
</div>
<p class="privacy">This supplement adds six sections: emotional wellness; therapy and school counselor; paths to growth;
activities; classes, support groups and events for parents; and smartphones and social media. Use each child&rsquo;s
initials, not their full name, and leave anything blank you are not ready to answer.</p>
{''.join(sections)}
<div class="keep">
<div class="sig"><div class="col"><div class="siglab">PARENT SIGNATURE</div></div><div class="col"><div class="siglab">DATE</div></div></div>
<div class="contact">
  <div class="addr">{BRAND['org']}<br>16607 Blanco #703, San Antonio, TX 78232<br>mattsossi@bsossi.com &middot; 210-224-1667<br>{BRAND['web']}</div>
  <div class="note">This supplement is part of a personal, child-focused commitment. It is not a legal agreement.
  Consult a family-law attorney before signing any custody or parenting-plan document.</div>
</div>
</div>
</body></html>"""


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        supp = f"{tmp}/supplement.pdf"
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
            page = await browser.new_page()
            await page.set_content(supplement_html(), wait_until="load")
            await page.emulate_media(media="print")
            hdr = header(BRAND).replace("FOUNDATION STATEMENT &middot; EDITION 2",
                                        "FOUNDATION STATEMENT &middot; CHILD WELLNESS &amp; GROWTH SUPPLEMENT")
            hdr = hdr.replace("PAGE <span", "SUPPLEMENT PAGE <span")
            await page.pdf(path=supp, format="Letter", print_background=True, display_header_footer=True,
                           header_template=hdr, footer_template=footer(BRAND),
                           margin={"top": "30mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
            await browser.close()
        writer = PdfWriter()
        for src in (ORIGINAL, supp):
            for pg in PdfReader(src).pages:
                writer.add_page(pg)
        writer.add_metadata({"/Title": "SA CoParents - Child-Focused Foundation Statement with Child Wellness & Growth Supplement",
                             "/Author": "SA CoParents"})
        with open(OUT, "wb") as fh:
            writer.write(fh)
        print("Wrote", OUT, "pages", len(writer.pages), "(original", len(PdfReader(ORIGINAL).pages),
              "+ supplement", len(PdfReader(supp).pages), ")")


if __name__ == "__main__":
    asyncio.run(main())
