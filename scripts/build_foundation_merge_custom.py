"""One parent's Foundation Statement (kept first) followed by the Edition 2 supplement for one child, as .docx and .pdf.

Run:  python3 /app/scripts/build_foundation_merge_custom.py IN.docx OUT_BASENAME "Child name" "Child label" "Parent name"
(Private family files go only in the gitignored frontend/public/tmp-share/<token>/; public examples: build_foundation_examples.py.)
"""
from __future__ import annotations

import asyncio
import datetime
import html
import os
import re
import sys
import tempfile
from dataclasses import dataclass

import docx
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph
from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter

from build_foundation_statement_v2 import (BRANDS, CHOOSE_CHECKS, CLASS_CHECKS, CLASS_HEADERS, CLASS_LEGEND, CSS,
                                           EVENT_LEGEND, INFORM_CHECKS, PREP_JS, THERAPY_ROWS, checks, child_grid,
                                           classes_section, event_checks, footer, goals_table, header, lines, locate,
                                           overlay, privacy_checks, simple_table, therapy_section)

SCALE = "1 = really struggling · 2 = having a hard time · 3 = doing okay · 4 = doing well · 5 = thriving"
ACT_HEADERS = ["Activity", "Status", "Transportation", "Costs"]
EVENT_HEADERS, EVENT_WIDTHS = ["Event", "How often", "Which parent goes"], [46, 26, 28]
PHONE_CHECKS = ["Late-night phone use on school nights affecting sleep or grades.",
                "Inappropriate content and messages from strangers.",
                "Being used to pass messages between homes."]


@dataclass
class Who:
    child: str  # how sentences name the child, e.g. "A." or "my child"
    label: str  # Child box value ("" = typing box)
    parent: str  # Parent name box value ("" = typing box)
    other: str  # the other parent, e.g. "his mother"
    grid: str  # column heading in the per-child tables
    he: str = "he"
    his: str = "his"
    him: str = "him"
    young: bool = False  # a baby: no school counselor or phone yet

    @property
    def cap(self):
        return self.child[0].upper() + self.child[1:]

    @property
    def is_(self):
        return "are" if self.he == "they" else "is"

    @property
    def s(self):
        return "" if self.he == "they" else "s"

    def emo_rows(self):
        return [(f"How {self.he} {self.is_} doing (1–5)", ""),
                ("What I have noticed", "Things you have seen, for example changes in sleep, eating or mood"),
                (f"What helps {self.him} feel secure", "For example the same routine in both homes, or a comfort item")]

    def phone_rows(self):
        return [("Phone now", "None · uses a parent's phone to call the other parent · own phone"),
                ("Own smartphone", "At what age"),
                ("Social media", "Not before what age, and with which rules"),
                ("School-day screen time (not homework)", "For example under 1 hour"),
                ("Devices put away", "Overnight (charged outside the bedroom) · meals · homework"),
                ("Contact with the other parent", f"A scheduled call or video call at a set time · whenever {self.he} want{self.s}")]

    def phone_checks(self):
        return PHONE_CHECKS + [f"Location sharing being used to keep track of the other parent's home instead of for "
                               f"{self.his} safety."]

    def counselor_hint(self):
        if self.young:
            return f"{self.cap} is too young for a school counselor now. You can write your plans for later, or leave this blank."
        return ("A school counselor works at school and offers short check-ins. A therapist is a licensed professional "
                "outside school who offers regular sessions. Leave a row blank if it does not apply yet.")

    def when_hint(self):
        return f"For example: if sleep or mood changes last more than two weeks, or if {self.his} doctor or teacher recommends it."

    def phone_hint(self):
        if self.young:
            return f"{self.cap} is too young for a phone now. You can write your plans for later, or leave this blank."
        return "For example: the same phone and screen rules in both homes, with the same parental controls."

    def classes_intro(self):
        return (f"The classes and groups I have finished, am taking, or would take, and the events in {self.his} life "
                "I plan to go to.")


def plain(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s))


# ---------------------------------------------------------------- PDF (HTML) ----------
def id_box(key: str, value: str) -> str:
    v = (f'<div class="v"><span class="orig">{html.escape(value)}</span></div>' if value
         else f'<div class="v fx" data-k="t" data-tip="{html.escape(key.title())}"></div>')
    return f'<div class="idbox"><div class="k">{html.escape(key)}</div>{v}</div>'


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
                boxes = "".join(id_box(c.paragraphs[0].text, " ".join(x.text for x in c.paragraphs[1:]).strip()) for c in cells)
                out.append(f'<div class="idrow">{boxes}</div>')
            else:
                out.append('<div class="sig">' + "".join(
                    f'<div class="col"><div class="siglab">{html.escape(c.text.strip())}</div></div>' for c in cells) + "</div>")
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


def flow(section: str) -> str:
    """Keep a section's heading, intro and first table together; the rest follows on."""
    i = section.find("</table>")
    if i < 0:
        return f'<div class="keep">{section}</div>'
    i += len("</table>")
    return f'<div class="keep">{section[:i]}</div>{section[i:]}'


def supplement_html(w: Who) -> str:
    kids, e = [w.grid], html.escape
    sections = [
        f"""<h2>Emotional Wellness</h2>
<h3>What I want for {e(w.child)}&rsquo;s emotional wellness</h3>
<p class="hint">For example: keep things as they are, more one-on-one time, or extra support around exchanges. Leave any
row blank that does not apply yet.</p>{lines(2, "Emotional wellness wishes")}
<p class="legend"><b>How {w.he} {w.is_} doing (1&ndash;5):</b> {e(SCALE)}</p>{child_grid(w.emo_rows(), kids)}""",
        therapy_section(child_grid(THERAPY_ROWS, kids), e(w.when_hint()), e(w.other), w.him, e(w.counselor_hint())),
        f"""<h2>Paths to Growth</h2>
<p>{e(w.cap)} has {w.his} own path. These are the goals I hope {e(w.other)} and I can share for {w.him}.</p>
<div class="strengths"><div class="sl">Strengths:<span class="fill fx" data-k="t" data-tip="{kids[0]} strengths"></span></div>
<div class="sl">Growing in:<span class="fill fx" data-k="t" data-tip="{kids[0]} growing in"></span></div></div>
<p class="legend"><b>Focus ideas:</b> emotional health &middot; school &middot; friendships &middot; talents &middot;
independence &middot; family</p>{goals_table(kids)}""",
        f"""<h2>Activities</h2>
<p>I want {e(w.child)} in no more than <span class="inline-line fx" data-k="t" data-tip="Most activities at a time"></span>
activities at a time, so there is still time for rest and family.</p>
<p class="legend"><b>Status:</b> continue &middot; begin (when) &middot; stop. <b>Costs:</b> for example 50 / 50.</p>
{simple_table(ACT_HEADERS, 5, [30, 26, 26, 18])}
{checks(["A new activity that falls during both parents' time needs written agreement first."], other=False)}""",
        classes_section(e(w.classes_intro()), f"{e(w.cap)}&rsquo;s extracurricular events", EVENT_HEADERS, EVENT_WIDTHS,
                        e(w.cap)),
        f"""<h2>Smartphones and Social Media</h2>
<h3>What I want for phones and screens in both homes as {e(w.child)} grows</h3>
<p class="hint">{e(w.phone_hint())}</p>{lines(2, "Phones and screens wishes")}
{child_grid(w.phone_rows(), kids)}<h3>My concerns</h3>{checks([e(c) for c in w.phone_checks()], other_tip="Other concern")}""",
    ]
    return f"""<div class="supp">
<p class="kick">Supplement &middot; Child Wellness &amp; Growth</p>
<h1>Supplement: Child Wellness &amp; Growth</h1>
<p class="tagline">Adds to the Child-Focused Foundation Statement above</p>
<div class="idrow">{id_box("Parent name", w.parent)}{id_box("Child", w.label)}{id_box("Date", "")}</div>
{''.join(flow(s) for s in sections)}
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
.supp table.grid { break-inside: avoid; }
.sig { margin-top: 10mm; padding-top: 10mm; }
"""


async def build_pdf(original: str, w: Who, out_pdf: str, brand_key="sacoparents", kicker="CHILD-FOCUSED FOUNDATION STATEMENT",
                    title="Child-Focused Foundation Statement with Supplement"):
    brand = {**BRANDS[brand_key], "kicker": kicker}
    page_html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{EXTRA_CSS}</style></head><body>'
                 f"{original}{supplement_html(w)}</body></html>")

    async def render(path, mode):
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
            pg = await b.new_page()
            await pg.set_content(page_html, wait_until="load")
            await pg.emulate_media(media="print")
            meta = await pg.evaluate(PREP_JS, [mode, {}, []])
            await pg.pdf(path=path, format="Letter", print_background=True, display_header_footer=True,
                         header_template=header(brand), footer_template=footer(brand),
                         margin={"top": "30mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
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
        wr = PdfWriter(clone_from=fields)
        for i, page in enumerate(wr.pages):
            page.merge_page(base.pages[i], over=False)
        wr.add_metadata({"/Title": f"{brand['org']} - {title}", "/Author": brand["org"]})
        with open(out_pdf, "wb") as fh:
            wr.write(fh)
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
            el = OxmlElement(f"w:{edge}")
            for k, v in (("w:val", "single"), ("w:sz", "4"), ("w:color", "D6CFE8")):
                el.set(qn(k), v)
            borders.append(el)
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


def brand_docx(d, brand_key="sacoparents", title="Child-Focused Foundation Statement"):
    b = BRANDS[brand_key]
    sec = d.sections[0]
    for part, text, size in ((sec.header, f"{b['org']} · {b['web']}", 8),
                             (sec.footer, f"© 2026 {b['org']} · {b['web']} · All rights reserved.", 7)):
        p = part.paragraphs[0]
        p.text = ""
        _run(p, text, size=size, color=PURPLE if part is sec.header else GREY, italic=part is sec.footer)
    cp = d.core_properties
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
    cp.author, cp.last_modified_by, cp.title, cp.comments, cp.subject, cp.keywords = b["org"], "", title, "", "", ""
    cp.created, cp.modified, cp.revision = now, now, 1


def supplement_docx(d, w: Who):
    x = DocxWriter(d)
    pb = d.add_paragraph()
    pb.add_run().add_break(WD_BREAK.PAGE)
    x.para("SUPPLEMENT · CHILD WELLNESS & GROWTH", size=9, color=TEAL, bold=True, after=40)
    p = x.para("Adds to the Child-Focused Foundation Statement above", size=9, color=GREY, after=300)
    _bottom_border(p, PURPLE, "6")
    x.para("Supplement: Child Wellness & Growth", font="Georgia", size=20, color=PURPLE, bold=True, after=120)
    x.table(["PARENT NAME", "CHILD", "DATE"], [[w.parent, w.label, ""]], label_first=False)

    def grid(rows):
        x.table(["", w.grid], [[f"{lab}\n{plain(opt)}" if opt else lab, ""] for lab, opt in rows])

    x.heading("Emotional Wellness")
    x.h3(f"What I want for {w.child}'s emotional wellness")
    x.hint("For example: keep things as they are, more one-on-one time, or extra support around exchanges. "
           "Leave any row blank that does not apply yet.")
    x.write_lines(2)
    x.hint(f"How {w.he} {w.is_} doing (1–5): {SCALE}")
    grid(w.emo_rows())

    x.heading("Therapy and School Counselor")
    x.hint(w.counselor_hint())
    grid(THERAPY_ROWS)
    x.h3("When I would want therapy or counseling to start")
    x.hint(w.when_hint())
    x.write_lines(2)
    x.h3("Choosing a provider")
    for c in CHOOSE_CHECKS + ["Other: ______________________________________________"]:
        x.check(c)
    x.h3("Keeping both parents informed")
    for c in INFORM_CHECKS:
        x.check(c)
    x.para("The parent who goes to a meeting shares a short written update within ____ hours.")
    x.h3("Protecting privacy in sessions")
    for c in privacy_checks(w.him):
        x.check(c)
    x.h3("Paying for therapy")
    x.para(f"Costs not covered by insurance: ____ % by me and ____ % by {w.other}.")

    x.heading("Paths to Growth")
    x.para(f"{w.cap} has {w.his} own path. These are the goals I hope {w.other} and I can share for {w.him}.")
    x.para("Strengths: ______________________________________________", after=80)
    x.para("Growing in: _____________________________________________")
    x.hint("Focus ideas: emotional health · school · friendships · talents · independence · family")
    x.table(["When", "Month / year", "Age then", "Where I want to see them", "Focus"],
            [[when, "", "", "", ""] for when in ("1 year", "2 years", "5 years")])

    x.heading("Activities")
    x.para(f"I want {w.child} in no more than ____ activities at a time, so there is still time for rest and family.")
    x.hint("Status: continue · begin (when) · stop. Costs: for example 50 / 50.")
    x.table(ACT_HEADERS, [["", "", "", ""] for _ in range(5)], label_first=False)
    x.check("A new activity that falls during both parents' time needs written agreement first.")

    x.heading("Classes, Support Groups and Events for Parents")
    x.para(w.classes_intro())
    x.h3("Parenting classes and support groups")
    x.hint(plain(CLASS_LEGEND))
    x.table(CLASS_HEADERS, [["", "", "", ""] for _ in range(4)], label_first=False)
    for c in CLASS_CHECKS:
        x.check(c)
    x.h3(f"{w.cap}'s extracurricular events")
    x.hint(plain(EVENT_LEGEND))
    x.table(EVENT_HEADERS, [["", "", ""] for _ in range(4)], label_first=False)
    for c in event_checks(w.cap) + ["Other: ______________________________________________"]:
        x.check(c)

    x.heading("Smartphones and Social Media")
    x.h3(f"What I want for phones and screens in both homes as {w.child} grows")
    x.hint(w.phone_hint())
    x.write_lines(2)
    grid(w.phone_rows())
    x.h3("My concerns")
    for c in w.phone_checks() + ["Other: ______________________________________________"]:
        x.check(c)

    x.para("", after=400)
    x.table(["PARENT SIGNATURE", "DATE"], [["", ""]], label_first=False)
    x.para("This supplement is part of the Foundation Statement above. It reflects the personal goals and commitments of "
           "the parent named above and is not itself a legal agreement or court order.",
           size=8, italic=True, color=GREY, before=200)


def build_docx(d, w: Who, out_docx, brand_key="sacoparents", title="Child-Focused Foundation Statement"):
    supplement_docx(d, w)
    brand_docx(d, brand_key, title)
    d.save(out_docx)


def new_letter_doc():
    d = docx.Document()
    sec = d.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Inches(0.75))
    return d


async def main():
    src, out, child, child_label, parent = sys.argv[1:6]
    w = Who(child=child, label=child_label, parent=parent, other="his mother", grid=child_label or child)
    build_docx(docx.Document(src), w, f"{out}.docx")
    pages, fields = await build_pdf(original_html(docx.Document(src)), w, f"{out}.pdf")
    print(f"Wrote {out}.docx and {out}.pdf ({pages} pages, {fields} typing boxes)")


if __name__ == "__main__":
    asyncio.run(main())
