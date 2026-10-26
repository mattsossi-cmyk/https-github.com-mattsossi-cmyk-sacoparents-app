"""Blank Child-Focused Foundation Statement, edition 2 (same look as the original, family details left blank).

Adds: Emotional wellness, school counseling and therapy (after Areas of Concern); Paths to growth,
Activities, and Smartphones and social media (before My Child's Future).

Run:     python3 /app/scripts/build_foundation_statement_v2.py
Output:  /app/frontend/public/downloads/sacoparents-foundation-statement-v2.pdf           (print)
         /app/frontend/public/downloads/sacoparents-foundation-statement-v2-fillable.pdf  (type on a phone)

The fill-in copy is the print PDF with typing boxes laid exactly over its blanks: every blank carries class
"fx"; a probe render paints each one a unique colour, pdfplumber finds those rectangles, and reportlab fields are
merged on top of the normal render.
"""
from __future__ import annotations

import asyncio
import base64
import os
import tempfile
from pathlib import Path

import pdfplumber
from playwright.async_api import async_playwright
from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

OUT = "/app/frontend/public/downloads/sacoparents-foundation-statement-v2.pdf"
OUT_FILL = "/app/frontend/public/downloads/sacoparents-foundation-statement-v2-fillable.pdf"
LOGO = base64.b64encode(Path("/app/scripts/assets/foundation-logo.png").read_bytes()).decode()
CHILDREN = ["Child A", "Child B", "Child C"]


def checks(items, other=True):
    rows = "".join(f'<li><span class="box fx" data-k="c"></span>{t}</li>' for t in items)
    if other:
        rows += ('<li><span class="box fx" data-k="c"></span>Other: '
                 '<span class="inline-line wide fx" data-k="t" data-tip="Other"></span></li>')
    return f'<ul class="checks">{rows}</ul>'


def lines(n):
    return '<div class="lines fx" data-k="m">' + "<div></div>" * n + "</div>"


def child_grid(rows):
    head = "".join(
        f"<th>{c}<br><span class='sub'>initials, age</span><div class='hline fx' data-k='t' data-tip='{c} initials and age'></div></th>"
        for c in CHILDREN
    )
    body = "".join(
        f"<tr><td class='lab'>{label}{f'<div class=opts>{opts}</div>' if opts else ''}</td>"
        + "".join(f"<td class='fx' data-k='m' data-tip='{label} - {c}'></td>" for c in CHILDREN) + "</tr>"
        for label, opts in rows
    )
    return f'<table class="grid"><thead><tr><th class="lab"></th>{head}</tr></thead><tbody>{body}</tbody></table>'


def goals_table():
    rows = ""
    for c in CHILDREN:
        for i, when in enumerate(("1 year", "2 years", "5 years")):
            first = (f"<td rowspan='3' class='who'>{c}<div class='hline fx' data-k='t' data-tip='{c} initials'></div></td>"
                     if i == 0 else "")
            cells = "".join(f"<td class='fx' data-k='m' data-tip='{c} {when} - {col}'></td>"
                            for col in ("Age then", "Where I want to see them", "Focus"))
            rows += (f"<tr>{first}<td class='when'>{when}<div class='when-date'>(month / year)</div>"
                     f"<div class='when-fill fx' data-k='t' data-tip='{c} {when} month and year'></div></td>{cells}</tr>")
    return (
        '<table class="grid goals"><thead><tr><th>Child</th><th>When</th><th>Age then</th>'
        "<th>Where I want to see them</th><th>Focus</th></tr></thead><tbody>" + rows + "</tbody></table>"
    )


def simple_table(headers, n, widths):
    cols = "".join(f'<col style="width:{w}%">' for w in widths)
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td class='fx' data-k='m' data-tip='{h} row {r + 1}'></td>" for h in headers) + "</tr>"
                   for r in range(n))
    return f'<table class="grid"><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


SCALE = ("1 = really struggling &middot; 2 = having a hard time &middot; 3 = doing okay &middot; "
         "4 = doing well &middot; 5 = thriving")

HTML = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: Letter; margin: 30mm 18mm 18mm 18mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: 'Liberation Sans', Arial, sans-serif; color: #1F1A2E; font-size: 9.6pt; line-height: 1.5; margin: 0; }}
h1 {{ font-family: 'Liberation Serif', Georgia, serif; text-align: center; font-size: 22pt; margin: 4mm 0 1mm; color: #1A1330; }}
h1 .accent {{ color: #3D1A78; }}
.tagline {{ font-family: 'Liberation Serif', Georgia, serif; font-style: italic; color: #0F8C8C; text-align: center; margin: 0 0 5mm; }}
.idrow {{ display: flex; gap: 3.5mm; margin-bottom: 2mm; }}
.idbox {{ flex: 1; background: #F3F1F8; border-radius: 2mm; padding: 2.5mm 3mm 3mm; text-align: center; }}
.idbox .k {{ font-size: 6.6pt; letter-spacing: .14em; color: #4B4567; text-transform: uppercase; }}
.idbox .v {{ border-bottom: 1px solid #8A80A8; height: 7mm; margin: 1mm 2mm 0; }}
.privacy {{ font-size: 8.2pt; color: #4B4567; font-style: italic; text-align: center; margin: 1mm 0 4mm; }}
h2 {{ font-family: 'Liberation Serif', Georgia, serif; color: #3D1A78; font-size: 12.5pt; margin: 6mm 0 2mm; padding-bottom: 1.5mm;
      border-bottom: 1px solid #E2DDEE; break-after: avoid; }}
h3 {{ font-size: 9.6pt; margin: 3mm 0 1mm; color: #1A1330; break-after: avoid; }}
p {{ margin: 0 0 2mm; }}
.hint {{ font-style: italic; color: #4B4567; font-size: 8.6pt; }}
ul.checks {{ list-style: none; padding: 0; margin: 1mm 0 2mm; }}
ul.checks li {{ margin: 0 0 1.4mm; display: flex; align-items: baseline; gap: 2.2mm; break-inside: avoid; }}
.box {{ display: inline-block; width: 3.2mm; height: 3.2mm; border: 1.2px solid #0F8C8C; border-radius: .6mm; flex: none; transform: translateY(.5mm); }}
.inline-line {{ display: inline-block; border-bottom: 1px solid #8A80A8; width: 22mm; height: 3.5mm; }}
.inline-line.wide {{ width: 90mm; }}
.lines div {{ border-bottom: 1px solid #C9C2DA; height: 7.5mm; }}
.lines {{ margin-bottom: 3mm; }}
table.grid {{ width: 100%; border-collapse: collapse; margin: 1.5mm 0 3mm; font-size: 8.4pt; table-layout: fixed; }}
table.grid th {{ background: #3D1A78; color: #fff; text-align: left; font-weight: bold; padding: 1.6mm 2mm; vertical-align: top; }}
table.grid th .sub {{ font-weight: normal; font-size: 7pt; opacity: .85; }}
table.grid th .hline {{ border-bottom: 1px solid rgba(255,255,255,.7); height: 4.5mm; margin-top: .5mm; }}
table.grid td {{ border: 1px solid #D6CFE8; height: 12mm; padding: 1.4mm 2mm; vertical-align: top; }}
table.grid td.lab {{ background: #F5F1FB; width: 31%; font-weight: bold; }}
table.grid th.lab {{ width: 31%; }}
table.grid td.lab .opts {{ font-weight: normal; font-size: 7.4pt; color: #4B4567; margin-top: .6mm; }}
table.grid tr {{ break-inside: avoid; }}
table.goals td {{ height: 10mm; }}
table.goals td.who {{ background: #F5F1FB; font-weight: bold; width: 15%; }}
table.goals td.who .hline {{ border-bottom: 1px solid #8A80A8; height: 5mm; margin-top: 1mm; }}
table.goals td.when {{ width: 15%; }}
.when-date {{ font-size: 7pt; color: #4B4567; }}
.when-fill {{ border-bottom: 1px solid #C9C2DA; height: 4.5mm; }}
.legend {{ font-size: 8pt; color: #4B4567; margin: 0 0 1mm; }}
.strengths {{ display: grid; grid-template-columns: 1fr; gap: 1.5mm; margin: 1mm 0 2mm; }}
.strengths .sl {{ display: flex; align-items: flex-end; gap: 2mm; height: 7mm; font-size: 8.6pt; color: #4B4567; }}
.strengths .sl span.fill {{ flex: 1; border-bottom: 1px solid #C9C2DA; height: 6mm; }}
.section {{ break-inside: auto; }}
.keep {{ break-inside: avoid; }}
.sig {{ display: flex; gap: 10mm; margin-top: 12mm; border-top: 1px solid #E2DDEE; padding-top: 12mm; }}
.sig .col {{ flex: 1; }}
.sig .col:last-child {{ flex: .8; }}
.sig .sigfill {{ height: 8mm; margin-top: -9mm; margin-bottom: 1mm; }}
.sig .siglab {{ border-top: 1.2px solid #1A1330; padding-top: 1.5mm; font-size: 7pt; letter-spacing: .14em; color: #4B4567; }}
.contact {{ display: flex; gap: 10mm; margin-top: 8mm; border-top: 1px solid #E2DDEE; padding-top: 4mm; font-size: 7.4pt; break-inside: avoid; }}
.contact .addr {{ flex: 1; }}
.contact .note {{ flex: 1.3; font-style: italic; color: #6B6585; }}
.pagebreak {{ break-before: page; }}
</style></head><body>

<h1><span class="accent">Child-Focused</span> Foundation Statement</h1>
<p class="tagline">A parent&rsquo;s commitment to their child&rsquo;s well-being</p>
<div class="idrow">
  <div class="idbox"><div class="k">Parent name</div><div class="v fx" data-k="t" data-tip="Parent name"></div></div>
  <div class="idbox"><div class="k">Children (initials &amp; ages)</div><div class="v fx" data-k="t" data-tip="Children initials and ages"></div></div>
  <div class="idbox"><div class="k">Date</div><div class="v fx" data-k="t" data-tip="Date"></div></div>
</div>
<p class="privacy">Use each child&rsquo;s initials, not their full name. Leave anything blank you are not ready to answer.</p>

<h2>Our Shared Purpose</h2>
<p>Regardless of the circumstances that brought our family to this point, our child deserves parents who make decisions
based on the child&rsquo;s needs rather than our disagreements. This Foundation Statement reflects the goals, values,
and priorities I believe will best support my child&rsquo;s healthy development and long-term well-being.</p>

<h2>My Vision for My Child</h2>
<p>I want my child to grow up feeling safe, loved, and supported by both parents. I want them to know that they never
have to choose between us and that they are free to love each parent without guilt or pressure.</p>
<p>I hope they develop confidence, resilience, healthy relationships, and a strong sense of security as they grow into
adulthood.</p>
<h3>Anything I would add</h3>
{lines(2)}

<h2>My Parenting Priorities</h2>
<p>The following priorities will guide my parenting decisions:</p>
{checks([
    "Protect my child from adult conflict.",
    "Maintain consistent routines between both homes whenever possible.",
    "Support my child&rsquo;s emotional, physical, educational, and medical needs.",
    "Encourage respectful communication between parents whenever it is safe and appropriate.",
    "Make decisions based on my child&rsquo;s best interests rather than past disagreements.",
])}

<h2>My Child&rsquo;s Strengths</h2>
<p class="hint">For each child, write their initials and what they are good at or enjoy (for example: kind, creative, curious).</p>
<div class="strengths"><div class="sl">Child A:<span class="fill fx" data-k="t" data-tip="Child A strengths"></span></div><div class="sl">Child B:<span class="fill fx" data-k="t" data-tip="Child B strengths"></span></div><div class="sl">Child C:<span class="fill fx" data-k="t" data-tip="Child C strengths"></span></div></div>

<h2>My Child&rsquo;s Current Needs</h2>
<p>Based on my observations, my child currently benefits from:</p>
{checks([
    "Stable daily routines.",
    "Consistent expectations in both homes.",
    "Calm transitions between parents.",
    "Emotional reassurance during times of change.",
    "Open communication with teachers and healthcare providers.",
    "Opportunities to participate in extracurricular activities.",
])}

<h2>Areas of Concern</h2>
<p>The greatest challenges currently affecting our child include:</p>
{checks([
    "Ongoing conflict between parents.",
    "Differences in parenting styles.",
    "Difficulty communicating about school and medical decisions.",
    "Increased stress during parenting exchanges.",
])}
<p>These concerns should be addressed with solutions that reduce conflict and increase predictability for my child.</p>

<h2>Emotional Wellness, School Counseling and Therapy</h2>
<h3>What I want for my child&rsquo;s emotional wellness</h3>
<p class="hint">For example: start therapy now, see the school counselor regularly, or keep things as they are.</p>
{lines(2)}
<p class="legend"><b>How they are doing (1&ndash;5):</b> {SCALE}</p>
{child_grid([
    ("How they are doing (1&ndash;5)", ""),
    ("What I have noticed", "Things you have seen, for example worry before exchanges or trouble sleeping"),
    ("What helps them feel secure", "For example the same routine in both homes, or a comfort item"),
    ("School counselor", "As-needed check-ins &middot; regular check-ins every ___ weeks &middot; not needed now"),
    ("Therapy", "Start now (type, how often) &middot; start if the school counselor recommends it &middot; not now"),
    ("Choosing a provider", "Both parents agree in writing &middot; other"),
])}
{checks([
    "Both parents should be able to speak with the counselors and therapists.",
    "Neither of us should ask a child what was said in a session.",
], other=False)}

<h2>Commitments I Am Making</h2>
<p>I commit to:</p>
{checks([
    "Keeping my child out of adult disagreements.",
    "Speaking respectfully about their other parent in their presence.",
    "Sharing important information regarding school, health, and activities.",
    "Remaining open to problem-solving when disagreements arise.",
    "Continuing to learn and improve my co-parenting skills.",
])}

<h2>Goals for the Next 12 Months</h2>
<p>Over the next year, I hope we can:</p>
{checks([
    "Reduce conflict during communication.",
    "Create more consistent routines between homes.",
    "Improve cooperation regarding school and healthcare.",
    "Support my child&rsquo;s emotional well-being during transitions.",
    "Build a healthier co-parenting relationship focused on our child.",
])}

<h2>Paths to Growth</h2>
<p>Each child has their own path. These are the goals I hope my co-parent and I can share for each of them.</p>
<h3>Strengths and growing areas</h3>
<div class="strengths">
  <div class="sl">Child A &mdash; strengths:<span class="fill fx" data-k="t" data-tip="Child A strengths"></span>growing in:<span class="fill fx" data-k="t" data-tip="Child A growing in"></span></div>
  <div class="sl">Child B &mdash; strengths:<span class="fill fx" data-k="t" data-tip="Child B strengths"></span>growing in:<span class="fill fx" data-k="t" data-tip="Child B growing in"></span></div>
  <div class="sl">Child C &mdash; strengths:<span class="fill fx" data-k="t" data-tip="Child C strengths"></span>growing in:<span class="fill fx" data-k="t" data-tip="Child C growing in"></span></div>
</div>
<p class="legend"><b>Focus ideas:</b> emotional health &middot; school &middot; friendships &middot; talents &middot; independence &middot; family</p>
{goals_table()}

<h2>Activities</h2>
<p>I want each child in no more than <span class="inline-line fx" data-k="t" data-tip="Most activities at a time"></span> activities at a time, so there is still time for
homework, rest and family.</p>
<p class="legend"><b>Status:</b> continue &middot; begin (when) &middot; stop. <b>Costs:</b> for example 50 / 50.</p>
{simple_table(["Child", "Activity", "Status", "Transportation", "Costs"], 6, [12, 28, 22, 22, 16])}
{checks([
    "Both parents may attend games and recitals, sitting apart and without discussing adult issues.",
    "A new activity that falls during both parents&rsquo; time needs written agreement first.",
], other=False)}

<h2>Smartphones and Social Media</h2>
<h3>What I want for phones and screens in both homes</h3>
<p class="hint">For example: the same phone and screen rules in both homes, with the same parental controls.</p>
{lines(2)}
{child_grid([
    ("Phone now", "None &middot; uses a parent&rsquo;s phone to call the other parent &middot; own smartphone (controls set?)"),
    ("Own smartphone", "At what age, or keeps the phone they have"),
    ("Social media", "Not before what age, and with which rules"),
    ("School-day screen time (not homework)", "For example under 1 hour"),
    ("Devices put away", "Overnight (charged outside the bedroom) &middot; meals &middot; homework"),
    ("Contact with the other parent", "A scheduled call or video call at a set time &middot; calls and texts whenever they want"),
])}
<h3>My concerns</h3>
{checks([
    "Late-night phone use on school nights affecting sleep or grades.",
    "Inappropriate content and messages from strangers.",
    "A child being used to pass messages between homes.",
    "Location sharing being used to keep track of the other parent&rsquo;s home instead of for the child&rsquo;s safety.",
])}

<h2>My Child&rsquo;s Future</h2>
<p>When my child looks back on this period of their life, I hope they remember that both of their parents loved them
deeply and worked to put their needs first. I want them to feel secure, valued, and confident that the adults in their
life chose cooperation over conflict whenever possible.</p>
<div class="sig"><div class="col"><div class="sigfill fx" data-k="t" data-tip="Parent signature"></div><div class="siglab">PARENT SIGNATURE</div></div><div class="col"><div class="sigfill fx" data-k="t" data-tip="Signature date"></div><div class="siglab">DATE</div></div></div>
<div class="contact">
  <div class="addr">SA CoParents<br>16607 Blanco #703, San Antonio, TX 78232<br>mattsossi@bsossi.com &middot; 210-224-1667<br>sacoparentsapp.online</div>
  <div class="note">This Foundation Statement is a personal, child-focused commitment. It is not a legal agreement.
  Consult a family-law attorney before signing any custody or parenting-plan document.</div>
</div>
</body></html>"""

HEADER = f"""<div style="width:100%;margin:0 18mm;font-family:'Liberation Serif',Georgia,serif;display:flex;align-items:center;
border-bottom:1px solid #E2DDEE;padding-bottom:2.5mm;-webkit-print-color-adjust:exact;">
<img src="data:image/png;base64,{LOGO}" style="width:9mm;height:9mm;border-radius:1.5mm;margin-right:3mm">
<div style="flex:1"><div style="font-size:12pt;color:#3D1A78">SA <b>CoParents</b></div>
<div style="font-family:Arial,sans-serif;font-size:6pt;letter-spacing:.16em;color:#4B4567">FOUNDATION STATEMENT &middot; EDITION 2</div></div>
<div style="font-family:Arial,sans-serif;font-size:6.5pt;letter-spacing:.18em;color:#3D1A78">PAGE <span class="pageNumber"></span></div></div>"""

FOOTER = """<div style="width:100%;text-align:center;font-family:Arial,sans-serif;font-style:italic;font-size:6.5pt;color:#8A80A8;">
&copy; 2026 SA CoParents &middot; sacoparentsapp.online &middot; All rights reserved.</div>"""


PROBE_JS = """(probe) => [...document.querySelectorAll('.fx')].map((el, i) => {
  const sec = el.closest('.keep')?.querySelector('h2')?.textContent.trim() || 'About me';
  let tip = el.dataset.tip || '';
  if (el.dataset.k === 'c') tip = el.parentElement.textContent.trim();
  if (!tip && el.dataset.k === 'm') {
    let p = el.previousElementSibling;
    while (p && !/^H[23]$/.test(p.tagName)) p = p.previousElementSibling;
    tip = p ? p.textContent.trim() : 'Notes';
  }
  if (probe) {
    el.style.setProperty('background-color', `rgb(${8 + (i % 30) * 8}, ${8 + Math.floor(i / 30) * 8}, 3)`, 'important');
    el.style.setProperty('border-radius', '0', 'important');
  }
  return { k: el.dataset.k, tip: (sec === tip ? sec : `${sec} - ${tip}`).slice(0, 120) };
})"""

FIELD_BORDER = HexColor("#B8AED0")
FIELD_BG = HexColor("#FBFAFD")
INK = HexColor("#1A1330")
ACCENT = HexColor("#3D1A78")


def wrapped_html() -> str:
    head, rest = HTML.split("<h2>", 1)
    body, tail = ("<h2>" + rest).rsplit("</body>", 1)
    chunks = ["<h2>" + c for c in body.split("<h2>") if c]
    return head + "".join(f'<div class="keep">{c}</div>' for c in chunks) + "</body>" + tail


async def render(path: str, probe: bool):
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
        page = await browser.new_page()
        await page.set_content(wrapped_html(), wait_until="load")
        await page.emulate_media(media="print")
        meta = await page.evaluate(PROBE_JS, probe)
        await page.pdf(path=path, format="Letter", print_background=True, display_header_footer=True,
                       header_template=HEADER, footer_template=FOOTER,
                       margin={"top": "30mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
        await browser.close()
    return meta


def locate(probe_pdf: str, count: int):
    """Map each blank index to (page, x0, top, x1, bottom) by its unique probe colour."""
    found = {}
    with pdfplumber.open(probe_pdf) as pdf:
        for pno, page in enumerate(pdf.pages):
            for r in page.rects:
                col = r.get("non_stroking_color")
                if not col or len(col) != 3 or abs(col[2] * 255 - 3) > 1.5:
                    continue
                ri = round((col[0] * 255 - 8) / 8)
                gi = round((col[1] * 255 - 8) / 8)
                idx = gi * 30 + ri
                if 0 <= idx < count and r["width"] > 2 and r["height"] > 2:
                    box = (pno, r["x0"], r["top"], r["x1"], r["bottom"])
                    prev = found.get(idx)
                    if not prev or (box[3] - box[1]) * (box[4] - box[2]) > (prev[3] - prev[1]) * (prev[4] - prev[2]):
                        found[idx] = box
    return found


def overlay(path: str, meta, boxes, pages: int) -> int:
    c = canvas.Canvas(path, pagesize=letter)
    H = letter[1]
    made = 0
    for pno in range(pages):
        for idx, m in enumerate(meta):
            b = boxes.get(idx)
            if not b or b[0] != pno:
                continue
            _, x0, top, x1, bottom = b
            w, h, y = x1 - x0, bottom - top, H - bottom
            name = f"f{idx:03d}_" + "".join(ch if ch.isalnum() else "_" for ch in m["tip"])[:40]
            if m["k"] == "c":
                size = min(w, h) + 1
                c.acroForm.checkbox(name=name, tooltip=m["tip"], x=x0 - 0.5, y=y - 0.5, size=size, borderColor=ACCENT,
                                    fillColor=None, textColor=ACCENT, borderStyle="solid", borderWidth=1,
                                    forceBorder=True, checked=False)
            else:
                multi = m["k"] == "m"
                c.acroForm.textfield(name=name, tooltip=m["tip"], x=x0 + 0.6, y=y + 0.6, width=w - 1.2,
                                     height=h - 1.2, borderStyle="inset", borderColor=FIELD_BORDER,
                                     fillColor=FIELD_BG, textColor=INK, forceBorder=True,
                                     fieldFlags="multiline" if multi else "", fontSize=9 if multi else 10)
            made += 1
        c.showPage()
    c.save()
    return made


async def main() -> None:
    meta = await render(OUT, probe=False)
    print("Wrote", OUT)
    with tempfile.TemporaryDirectory() as tmp:
        probe_pdf, fields_pdf = f"{tmp}/probe.pdf", f"{tmp}/fields.pdf"
        await render(probe_pdf, probe=True)
        boxes = locate(probe_pdf, len(meta))
        missing = [m["tip"] for i, m in enumerate(meta) if i not in boxes]
        if missing:
            raise SystemExit(f"Could not place {len(missing)} blanks, e.g. {missing[:5]}")
        base = PdfReader(OUT)
        made = overlay(fields_pdf, meta, boxes, len(base.pages))
        writer = PdfWriter(clone_from=fields_pdf)
        for i, page in enumerate(writer.pages):
            page.merge_page(base.pages[i], over=False)
        writer.add_metadata({"/Title": "SA CoParents - Child-Focused Foundation Statement (Fillable)",
                             "/Author": "SA CoParents"})
        with open(OUT_FILL, "wb") as fh:
            writer.write(fh)
    print("Wrote", OUT_FILL, "fields", made, "pages", len(base.pages))


if __name__ == "__main__":
    asyncio.run(main())
