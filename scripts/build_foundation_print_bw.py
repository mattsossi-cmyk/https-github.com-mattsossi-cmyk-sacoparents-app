"""Black-and-white print copies of the blank Mother's and Father's Foundation Statements (lines to write on by hand).

Writes to /app/frontend/public/downloads/: sacoparents-foundation-statement-mother|father-print.pdf
Run:  python3 /app/scripts/build_foundation_print_bw.py
"""
from __future__ import annotations

import asyncio
import os

from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter

from build_foundation_examples import BLANK_KICKERS, PREFIX, ROLES, blank_html
from build_foundation_merge_custom import EXTRA_CSS, Who, supplement_html
from build_foundation_statement_v2 import BRANDS, CSS, DOWNLOADS, footer, header

BW_CSS = """
body, h1, h1 .accent, h2, h3, p, .kick, .tagline, table.grid th { color: #111 !important; }
.hint, .note, .legend, .sub, .siglab, .when-date, .idbox .k, .privacy, table.grid td.lab .opts { color: #444 !important; }
h2 { border-bottom-color: #888 !important; }
.sub { border-bottom-color: #555 !important; }
.idbox { background: none !important; border: 1px solid #bbb; }
.idbox .v, .idbox .v.fx { border-bottom: 1px solid #999 !important; height: 9mm !important; }
.lines div { border-bottom: 1px solid #bbb !important; height: 8.5mm !important; }
.box { border-color: #666 !important; }
.inline-line, .when-fill, .strengths .sl span.fill, table.grid th .hline, table.goals td.who .hline {
  border-bottom: 1px solid #999 !important; }
table.grid th { background: none !important; border: 1px solid #999; }
table.grid td { border-color: #bbb !important; height: 11mm !important; }
table.grid td.lab, table.goals td.who { background: none !important; }
table.goals td.who.cont { border-top-color: #fff !important; }
table.goals tr.first td { border-top-color: #888 !important; }
.sig { border-top-color: #bbb !important; }
.sig .siglab { border-top-color: #111 !important; }
"""


def bw(template: str) -> str:
    for c in ("#3D1A78", "#4B4567", "#8A80A8"):
        template = template.replace(c, "#333")
    return template.replace("#E2DDEE", "#999").replace("border-radius:1.5mm", "border-radius:1.5mm;filter:grayscale(1)")


async def main():
    brand = BRANDS["sacoparents"]
    for role, r in ROLES.items():
        w = Who(child="my child", label="", parent="", other=f"their {r['other']}", grid="My child", he="they",
                his="their", him="them")
        b = {**brand, "kicker": BLANK_KICKERS["sacoparents"].format(ROLE=r["Title"].upper()) + " &middot; PRINT"}
        page = (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{EXTRA_CSS}{BW_CSS}</style></head><body>'
                f"{blank_html(r)}{supplement_html(w)}</body></html>")
        out = f"{DOWNLOADS}/{PREFIX['sacoparents']}-{role}-print.pdf"
        async with async_playwright() as p:
            br = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
            pg = await br.new_page()
            await pg.set_content(page, wait_until="load")
            await pg.emulate_media(media="print")
            await pg.pdf(path=out, format="Letter", print_background=False, display_header_footer=True,
                         header_template=bw(header(b)), footer_template=bw(footer(b)),
                         margin={"top": "30mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
            await br.close()
        wr = PdfWriter(clone_from=out)
        wr.add_metadata({"/Title": f"{brand['org']} - Child-Focused Foundation Statement - {r['Title']}'s version (print)",
                         "/Author": brand["org"]})
        with open(out, "wb") as fh:
            wr.write(fh)
        print(f"{out}: {len(PdfReader(out).pages)} pages")


if __name__ == "__main__":
    asyncio.run(main())
