"""Renders the Legal Lens Report pages (HTML from lens_v3_html) to a US Letter PDF with PyMuPDF Story.

One generated page = one PDF page. If a page's content does not fit, it spills onto an extra PDF page (nothing is lost)
and its fit percentage goes above 100 — the builder shows the chip in red and finalize is blocked."""
import io

import pymupdf

from lens_v3_html import story_css

W, H = 612.0, 792.0
LEFT, RIGHT = 0.6 * 72, W - 0.6 * 72
TOP, CONTENT_H = 0.68 * 72, 9.4 * 72
INK, MUTED, RULE = (0.12, 0.14, 0.19), (0.29, 0.31, 0.38), (0.79, 0.80, 0.84)


def _chrome(page, meta: dict) -> None:
    y = 0.45 * 72
    page.insert_text((LEFT, y), meta["left"], fontsize=7.5, fontname="helv", color=MUTED)
    title = meta["title"]
    tw = pymupdf.get_text_length(title, fontname="hebo", fontsize=7.5)
    page.insert_text(((W - tw) / 2, y), title, fontsize=7.5, fontname="hebo", color=INK)
    rw = pymupdf.get_text_length(meta["right"], fontname="helv", fontsize=7.5)
    page.insert_text((RIGHT - rw, y), meta["right"], fontsize=7.5, fontname="helv", color=MUTED)
    page.draw_line((LEFT, 0.58 * 72), (RIGHT, 0.58 * 72), color=RULE, width=0.6)
    fw = pymupdf.get_text_length(meta["foot"], fontname="helv", fontsize=7)
    page.insert_text(((W - fw) / 2, 10.55 * 72), meta["foot"], fontsize=7, fontname="helv", color=MUTED)


def render_pdf(pages: list[str], metas: list[dict]) -> tuple[bytes, list[int]]:
    """Returns (pdf bytes, fit percentage per generated page)."""
    css, buf, fits, chrome = story_css(), io.BytesIO(), [], []
    writer = pymupdf.DocumentWriter(buf)
    for html, meta in zip(pages, metas):
        story = pymupdf.Story(html=html, user_css=css)
        total, more, n = 0.0, True, 0
        while more and n < 4:
            dev = writer.begin_page(pymupdf.paper_rect("letter"))
            rect = pymupdf.Rect(LEFT, TOP, RIGHT, TOP + CONTENT_H)
            more, filled = story.place(rect)
            filled = pymupdf.Rect(filled)
            total += max(0.0, filled.y1 - rect.y0) if not filled.is_empty else 0.0
            story.draw(dev)
            writer.end_page()
            chrome.append(meta)
            n += 1
        fits.append(int(round(100 * total / CONTENT_H)))
    writer.close()
    doc = pymupdf.open(stream=buf.getvalue(), filetype="pdf")
    for page, meta in zip(doc, chrome):
        _chrome(page, meta)
    out = doc.tobytes(garbage=3, deflate=True)
    doc.close()
    return out, fits
