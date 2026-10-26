"""Merge a parent's own Foundation Statement (.docx, kept first and unchanged) with the Edition 2 new sections.

Produces, for one family (private files, never in /downloads):
    <out>.docx  the original Word file, untouched, plus a page break and the supplement in the same Word styling
    <out>.pdf   the same content in the SA CoParents look; the supplement pages have typing boxes

Run:  python3 /app/scripts/build_foundation_merge_custom.py IN.docx OUT_BASENAME "Child name" "Child label" "Parent name"
"""
from __future__ import annotations

import asyncio
import html
import os
import sys
import tempfile

import docx
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph
from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter

from build_foundation_statement_v2 import CSS, PREP_JS, checks, child_grid, goals_table, lines, locate, overlay, simple_table

SCALE = "1 = really struggling · 2 = having a hard time · 3 = doing okay · 4 = doing well · 5 = thriving"
EMO_ROWS = [
    ("How he is doing (1–5)", ""),
    ("What I have noticed", "Things you have seen, for example changes in sleep, eating or mood"),
    ("What helps him feel secure", "For example the same routine in both homes, or a comfort item"),
    ("School counselor", "As-needed check-ins · regular check-ins every ___ weeks · not needed now"),
    ("Therapy", "Start now (type, how often) · start if a professional recommends it · not now"),
    ("Choosing a provider", "Both parents agree in writing · other"),
]
PHONE_ROWS = [
    ("Phone now", "None · uses a parent's phone to call the other parent · own phone"),
    ("Own smartphone", "At what age"),
    ("Social media", "Not before what age, and with which rules"),
    ("School-day screen time (not homework)", "For example under 1 hour"),
    ("Devices put away", "Overnight (charged outside the bedroom) · meals · homework"),
    ("Contact with the other parent", "A scheduled call or video call at a set time · whenever he wants"),
]
EMO_CHECKS = ["Both parents should be able to speak with his counselors and therapists.",
              "Neither of us should ask him what was said in a session."]
ACT_CHECKS = ["Both parents may attend games and recitals, sitting apart and without discussing adult issues.",
              "A new activity that falls during both parents' time needs written agreement first."]
PHONE_CHECKS = ["Late-night phone use on school nights affecting sleep or grades.",
                "Inappropriate content and messages from strangers.",
                "Being used to pass messages between homes.",
                "Location sharing being used to keep track of the other parent's home instead of for his safety."]
ACT_HEADERS = ["Activity", "Status", "Transportation", "Costs"]


# ---------------------------------------------------------------- PDF (HTML) ----------
def original_html(doc) -> str:
    out = []
    for child in doc.element.body.iterchildren():
        tag = child.tag.split("}")[1]
        if tag == "p":
            p = Paragraph(child, doc)
            text = html.escape(p.text.strip())
            if not text:
                continue
            r = p.runs[0] if p.runs else None
            font = (r.font.name or "") if r else ""
            size = r.font.size.pt if r and r.font.size else 11
            color = str(r.font.color.rgb) if r and r.font.color and r.font.color.type else ""
            bold, italic = bool(r and r.bold), bool(r and r.italic)
            if p.style is not None and p.style.name == "List Paragraph":
                out.append(f"<li>{text}</li>")
                continue
            if bold and color.upper() == "2E8C82":
                out.append(f'<p class="kick">{text}</p>')
            elif bold and font == "Georgia" and size >= 18:
                out.append(f"<h1>{text}</h1>")
            elif bold and font == "Georgia":
                out.append(f"<h2>{text}</h2>")
            elif font == "Georgia" and italic:
                out.append(f'<p class="tagline">{text}</p>')
            elif italic and size <= 9:
                out.append(f'<p class="note">{text}</p>')
            elif size <= 9 and not out[1:]:
                out.append(f'<p class="sub">{text}</p>')
            else:
                out.append(f"<p>{text}</p>")
        elif tag == "tbl":
            t = Table(child, doc)
            cells = [c for c in t.rows[0].cells]
            if len(cells) == 3:
                boxes = "".join(
                    f'<div class="idbox"><div class="k">{html.escape(c.paragraphs[0].text)}</div>'
                    f'<div class="v"><span class="orig">{html.escape(" ".join(x.text for x in c.paragraphs[1:]).strip())}</span></div></div>'
                    for c in cells)
                out.append(f'<div class="idrow">{boxes}</div>')
            else:
                out.append('<div class="sig">' + "".join(
                    f'<div class="col"><div class="siglab">{html.escape(c.text.strip())}</div></div>' for c in cells) + "</div>")
    # wrap consecutive <li> into lists
    merged, ul = [], []
    for part in out + ["<end>"]:
        if part.startswith("<li>"):
            ul.append(part)
            continue
        if ul:
            merged.append('<ul class="orig-list">' + "".join(ul) + "</ul>")
            ul = []
        if part != "<end>":
            merged.append(part)
    return "".join(merged)


def supplement_html(child: str, child_label: str, parent: str) -> str:
    kids = [child]
    sec = []
    sec.append(f"""<div class="lead"><h2>Emotional Wellness, School Counseling and Therapy</h2>
<h3>What I want for {html.escape(child)}&rsquo;s emotional wellness</h3>
<p class="hint">For example: keep things as they are, or start counseling if it would help. Leave any row blank that
does not apply yet.</p>{lines(2, "Emotional wellness wishes")}
<p class="legend"><b>How he is doing (1&ndash;5):</b> {html.escape(SCALE)}</p></div>
{child_grid(EMO_ROWS, kids)}{checks(EMO_CHECKS, other=False)}""")
    sec.append(f"""<div class="lead"><h2>Paths to Growth</h2>
<p>{html.escape(child)} has his own path. These are the goals I hope his mother and I can share for him.</p>
<div class="strengths"><div class="sl">Strengths:<span class="fill fx" data-k="t" data-tip="{child} strengths"></span></div>
<div class="sl">Growing in:<span class="fill fx" data-k="t" data-tip="{child} growing in"></span></div></div>
<p class="legend"><b>Focus ideas:</b> emotional health &middot; school &middot; friendships &middot; talents &middot;
independence &middot; family</p></div>{goals_table(kids)}""")
    sec.append(f"""<div class="lead"><h2>Activities</h2>
<p>I want {html.escape(child)} in no more than <span class="inline-line fx" data-k="t" data-tip="Most activities at a time"></span>
activities at a time, so there is still time for rest and family.</p>
<p class="legend"><b>Status:</b> continue &middot; begin (when) &middot; stop. <b>Costs:</b> for example 50 / 50.</p></div>
{simple_table(ACT_HEADERS, 5, [30, 26, 26, 18])}{checks(ACT_CHECKS, other=False)}""")
    sec.append(f"""<div class="lead"><h2>Smartphones and Social Media</h2>
<h3>What I want for phones and screens in both homes as {html.escape(child)} grows</h3>
<p class="hint">He is too young for a phone now. You can write your plans for later, or leave this blank.</p>
{lines(2, "Phones and screens wishes")}</div>
{child_grid(PHONE_ROWS, kids)}<h3>My concerns</h3>{checks(PHONE_CHECKS, other_tip="Other concern")}""")
    return f"""<div class="supp">
<p class="kick">Supplement &middot; Child Wellness &amp; Growth</p>
<h1>Supplement: Child Wellness &amp; Growth</h1>
<p class="tagline">Adds to the Child-Focused Foundation Statement above</p>
<div class="idrow">
  <div class="idbox"><div class="k">Parent name</div><div class="v"><span class="orig">{html.escape(parent)}</span></div></div>
  <div class="idbox"><div class="k">Child</div><div class="v"><span class="orig">{html.escape(child_label)}</span></div></div>
  <div class="idbox"><div class="k">Date</div><div class="v fx" data-k="t" data-tip="Supplement date"></div></div>
</div>
{''.join(sec)}
<div class="keep"><div class="sig"><div class="col"><div class="sigfill fx" data-k="t" data-tip="Parent signature"></div><div class="siglab">PARENT SIGNATURE</div></div>
<div class="col"><div class="sigfill fx" data-k="t" data-tip="Signature date"></div><div class="siglab">DATE</div></div></div>
<p class="note">This supplement is part of the Foundation Statement above. It reflects the personal goals and commitments of
the parent named above and is not itself a legal agreement or court order.</p></div></div>"""


EXTRA_CSS = """
.kick { font-weight: bold; color: #2E8C82; font-size: 8.4pt; letter-spacing: .06em; margin: 0 0 1mm; }
.sub { color: #666; font-size: 8.4pt; border-bottom: 1px solid #3D2B6B; padding-bottom: 3mm; margin-bottom: 5mm; }
h1 { text-align: left; }
.tagline { text-align: left; }
.orig { font-family: 'Liberation Serif', Georgia, serif; font-size: 11pt; color: #222; display: block; padding-top: 1mm; }
.idbox .v { border-bottom: none; height: auto; min-height: 7mm; }
.idbox .v.fx { border-bottom: 1px solid #8A80A8; height: 7mm; }
ul.orig-list { margin: 0 0 3mm; padding-left: 6mm; }
ul.orig-list li { margin: 0 0 1.3mm; }
.note { font-style: italic; color: #666; font-size: 7.8pt; margin-top: 6mm; }
.supp { break-before: page; }
.sig { margin-top: 10mm; padding-top: 10mm; }
"""

HEADER = """<div style="width:100%;margin:0 18mm;font-family:Arial,sans-serif;display:flex;justify-content:space-between;
font-size:6.5pt;letter-spacing:.18em;color:#3D2B6B;border-bottom:1px solid #E2DDEE;padding-bottom:2mm;">
<span>CHILD-FOCUSED FOUNDATION STATEMENT</span><span>PAGE <span class="pageNumber"></span> OF <span class="totalPages"></span></span></div>"""


async def build_pdf(doc, child, child_label, parent, out_pdf):
    page_html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{EXTRA_CSS}</style></head><body>'
                 f"{original_html(doc)}{supplement_html(child, child_label, parent)}</body></html>")

    async def render(path, mode):
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
            pg = await b.new_page()
            await pg.set_content(page_html, wait_until="load")
            await pg.emulate_media(media="print")
            meta = await pg.evaluate(PREP_JS, [mode, {}, []])
            await pg.pdf(path=path, format="Letter", print_background=True, display_header_footer=True,
                         header_template=HEADER, footer_template="<span></span>",
                         margin={"top": "22mm", "bottom": "16mm", "left": "18mm", "right": "18mm"})
            await b.close()
        return meta

    with tempfile.TemporaryDirectory() as tmp:
        flat, probe, fields = f"{tmp}/flat.pdf", f"{tmp}/probe.pdf", f"{tmp}/fields.pdf"
        meta = await render(flat, "print")
        await render(probe, "probe")
        boxes = locate(probe, len(meta))
        missing = [m["tip"] for i, m in enumerate(meta) if i not in boxes]
        if missing:
            raise SystemExit(f"Could not place {len(missing)} blanks, e.g. {missing[:5]}")
        base = PdfReader(flat)
        made = overlay(fields, meta, boxes, len(base.pages))
        w = PdfWriter(clone_from=fields)
        for i, page in enumerate(w.pages):
            page.merge_page(base.pages[i], over=False)
        w.add_metadata({"/Title": f"Child-Focused Foundation Statement with Supplement - {parent}"})
        with open(out_pdf, "wb") as fh:
            w.write(fh)
    return len(base.pages), made


# ---------------------------------------------------------------- DOCX ----------
PURPLE, INK, GREY, TEAL = "3D2B6B", "222222", "666666", "2E8C82"


def _run(p, text, font="Calibri", size=11, color=INK, bold=False, italic=False):
    r = p.add_run(text)
    r.font.name = font
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    r.bold, r.italic = bold, italic
    return r


def _spacing(p, before=0, after=160):
    pPr = p._p.get_or_add_pPr()
    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), str(before))
    sp.set(qn("w:after"), str(after))
    pPr.append(sp)


def _bottom_border(p, color="CCCCCC", sz="4"):
    pPr = p._p.get_or_add_pPr()
    bdr = OxmlElement("w:pBdr")
    b = OxmlElement("w:bottom")
    for k, v in (("w:val", "single"), ("w:color", color), ("w:sz", sz), ("w:space", "4")):
        b.set(qn(k), v)
    bdr.append(b)
    pPr.append(bdr)


class DocxWriter:
    def __init__(self, d):
        self.d = d

    def para(self, text="", **kw):
        after = kw.pop("after", 160)
        before = kw.pop("before", 0)
        p = self.d.add_paragraph()
        _spacing(p, before, after)
        if text:
            _run(p, text, **kw)
        return p

    def heading(self, text):
        p = self.para(text, font="Georgia", size=13, color=PURPLE, bold=True, before=300, after=120)
        _bottom_border(p)

    def h3(self, text):
        self.para(text, bold=True, size=10.5, before=120, after=60)

    def hint(self, text):
        self.para(text, italic=True, size=9.5, color=GREY, after=80)

    def write_lines(self, n):
        for _ in range(n):
            p = self.para("", after=60)
            _bottom_border(p, "BBBBBB", "4")

    def check(self, text):
        p = self.para("", after=80)
        p.paragraph_format.left_indent = Pt(14)
        p.paragraph_format.first_line_indent = Pt(-14)
        _run(p, "\u2610  ", font="Segoe UI Symbol", color=TEAL)
        _run(p, text)

    def table(self, headers, rows, label_first=True):
        t = self.d.add_table(rows=1 + len(rows), cols=len(headers))
        tblPr = t._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{edge}")
            for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:color", "D6CFE8")):
                e.set(qn(k), v)
            borders.append(e)
        tblPr.append(borders)
        for i, h in enumerate(headers):
            self._cell(t.cell(0, i), h, fill=PURPLE, color="FFFFFF", bold=True)
        for r, row in enumerate(rows, 1):
            for i, v in enumerate(row):
                self._cell(t.cell(r, i), v, fill="F5F1FB" if (label_first and i == 0) else None, bold=label_first and i == 0)
        self.para("", after=80)

    @staticmethod
    def _cell(cell, text, fill=None, color=INK, bold=False):
        cell.paragraphs[0].text = ""
        lines_ = text.split("\n")
        _run(cell.paragraphs[0], lines_[0], size=9.5, color=color, bold=bold)
        for extra in lines_[1:]:
            _run(cell.add_paragraph(), extra, size=8.5, color=GREY)
        if fill:
            tcPr = cell._tc.get_or_add_tcPr()
            shd = OxmlElement("w:shd")
            for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", fill)):
                shd.set(qn(k), v)
            tcPr.append(shd)


def build_docx(src, child, child_label, parent, out_docx):
    d = docx.Document(src)
    w = DocxWriter(d)
    pb = d.add_paragraph()
    pb.add_run().add_break(WD_BREAK.PAGE)
    w.para("SUPPLEMENT · CHILD WELLNESS & GROWTH", size=9, color=TEAL, bold=True, after=40)
    p = w.para("Adds to the Child-Focused Foundation Statement above", size=9, color=GREY, after=300)
    _bottom_border(p, PURPLE, "6")
    w.para("Supplement: Child Wellness & Growth", font="Georgia", size=20, color=PURPLE, bold=True, after=120)
    w.table(["PARENT NAME", "CHILD", "DATE"], [[parent, child_label, ""]], label_first=False)

    w.heading("Emotional Wellness, School Counseling and Therapy")
    w.h3(f"What I want for {child}'s emotional wellness")
    w.hint("For example: keep things as they are, or start counseling if it would help. Leave any row blank that does not apply yet.")
    w.write_lines(2)
    w.hint(f"How he is doing (1–5): {SCALE}")
    w.table(["", child], [[f"{lab}\n{opt}" if opt else lab, ""] for lab, opt in EMO_ROWS])
    for c in EMO_CHECKS:
        w.check(c)

    w.heading("Paths to Growth")
    w.para(f"{child} has his own path. These are the goals I hope his mother and I can share for him.")
    w.para("Strengths: ______________________________________________", after=80)
    w.para("Growing in: _____________________________________________")
    w.hint("Focus ideas: emotional health · school · friendships · talents · independence · family")
    w.table(["When", "Month / year", "Age then", "Where I want to see him", "Focus"],
            [[when, "", "", "", ""] for when in ("1 year", "2 years", "5 years")])

    w.heading("Activities")
    w.para(f"I want {child} in no more than ____ activities at a time, so there is still time for rest and family.")
    w.hint("Status: continue · begin (when) · stop. Costs: for example 50 / 50.")
    w.table(ACT_HEADERS, [["", "", "", ""] for _ in range(5)], label_first=False)
    for c in ACT_CHECKS:
        w.check(c)

    w.heading("Smartphones and Social Media")
    w.h3(f"What I want for phones and screens in both homes as {child} grows")
    w.hint("He is too young for a phone now. You can write your plans for later, or leave this blank.")
    w.write_lines(2)
    w.table(["", child], [[f"{lab}\n{opt}", ""] for lab, opt in PHONE_ROWS])
    w.h3("My concerns")
    for c in PHONE_CHECKS:
        w.check(c)
    w.check("Other: ______________________________________________")

    w.para("", after=400)
    w.table(["PARENT SIGNATURE", "DATE"], [["", ""]], label_first=False)
    w.para("This supplement is part of the Foundation Statement above. It reflects the personal goals and commitments of "
           "the parent named above and is not itself a legal agreement or court order.",
           size=8, italic=True, color=GREY, before=200)
    d.save(out_docx)


async def main():
    src, out, child, child_label, parent = sys.argv[1:6]
    build_docx(src, child, child_label, parent, f"{out}.docx")
    pages, fields = await build_pdf(docx.Document(src), child, child_label, parent, f"{out}.pdf")
    print(f"Wrote {out}.docx and {out}.pdf ({pages} pages, {fields} typing boxes)")


if __name__ == "__main__":
    asyncio.run(main())
