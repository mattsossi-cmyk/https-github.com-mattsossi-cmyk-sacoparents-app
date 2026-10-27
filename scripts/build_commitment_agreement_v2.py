"""Co-Parenting Commitment Agreement, edition 2 (adds Child Wellness & Growth Provisions, sections 15-21).

Builds two files from the same content so they never drift apart:
    /app/frontend/public/downloads/coparent-commitment-agreement-v2.pdf           (print / handwrite)
    /app/frontend/public/downloads/coparent-commitment-agreement-v2-fillable.pdf  (type on a phone)

Run:  python3 /app/scripts/build_commitment_agreement_v2.py
"""
from __future__ import annotations

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = A4
MARGIN_L = 18 * mm
MARGIN_R = 18 * mm
MARGIN_TOP = 24 * mm
MARGIN_BOTTOM = 22 * mm
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

INK = HexColor("#1A1330")
INK_DIM = HexColor("#4B4567")
ACCENT = HexColor("#3D1A78")
ACCENT_LIGHT = HexColor("#F5F1FB")
RULE = HexColor("#D6CFE8")
FIELD_BORDER = HexColor("#B8AED0")
FIELD_BG = HexColor("#FBFAFD")
WHITE = HexColor("#FFFFFF")
VALUE_INK = HexColor("#1F3A93")

DOWNLOADS = "/app/frontend/public/downloads"
BRANDS = {
    "sacoparents": {"org": "SA CoParents", "web": "sacoparentsapp.online", "tagline": "", "prefix": "coparent-commitment-agreement-v2"},
    "align": {"org": "SA CoParents Align", "web": "sacoparentsalign.com", "tagline": "Compare \u2022 Understand \u2022 Align",
              "prefix": "sacoparentsalign-commitment-agreement-v2"},
}
BRAND = BRANDS["sacoparents"]
TITLE = "SA CoParents  Co-Parenting Commitment Agreement"
EDITION = "Edition 2 - October 2026 - includes Child Wellness & Growth Provisions (sections 15-21)"
F = object()  # marker type for inline blanks
EXAMPLE_RIBBON = "EXAMPLE  \u00b7  built from the father's and mother's example Foundation Statements  \u00b7  initials only"


def blank(width_mm: float, tip: str):
    return (F, width_mm, tip)


def wrap(text: str, max_w: float, c: canvas.Canvas, font: str, size: float):
    out = []
    for para in (text or "").split("\n"):
        line = ""
        for w in para.split(" "):
            cand = f"{line} {w}".strip()
            if c.stringWidth(cand, font, size) <= max_w or not line:
                line = cand
            else:
                out.append(line)
                line = w
        out.append(line)
    return out or [""]


class Doc:
    def __init__(self, path: str, fillable: bool, values=None, ticks=None) -> None:
        self.fillable = fillable
        self.values, self.ticks, self.sec = values, ticks or {}, "cover"
        self.c = canvas.Canvas(path, pagesize=A4)
        self.c.setTitle(TITLE + (" (Fillable)" if fillable else ""))
        self.c.setAuthor(BRAND["org"])
        self.c.setSubject("Child-focused co-parenting agreement template, edition 2")
        self.page = 1
        self.y = PAGE_H - MARGIN_TOP
        self.n = 0
        self.fields = 0
        self._header()

    # ---------------- example values ----------------
    def value(self, tip: str) -> str:
        if self.values is None:
            return ""
        return self.values.get(f"{self.sec}|{tip}", self.values.get(tip, ""))

    def write_value(self, x, y, w, h, tip: str, multiline: bool, cell: bool, lines_hint=0) -> None:
        text = self.value(tip)
        if not text:
            return
        size = 8.2 if cell else 9.2
        self.c.setFont("Helvetica-Oblique", size)
        self.c.setFillColor(VALUE_INK)
        if not (multiline or cell):
            self.c.drawString(x + 1 * mm, y + 1.6 * mm, text)
            return
        rows = wrap(text, w - 3 * mm, self.c, "Helvetica-Oblique", size)
        if cell:
            for i, line in enumerate(rows):
                self.c.drawString(x + 1.5 * mm, y + h - 3.4 * mm - i * 3.4 * mm, line)
            return
        step = h / max(1, lines_hint)  # sit each line on its own ruled line
        for i, line in enumerate(rows):
            self.c.drawString(x + 1 * mm, y + h - (i + 1) * step + 1 + 1.4 * mm, line)

    def ribbon(self, text: str) -> None:
        w = self.c.stringWidth(text, "Helvetica-Bold", 8) + 8 * mm
        self.c.setFillColor(HexColor("#FFF4D6"))
        self.c.setStrokeColor(HexColor("#E8B64A"))
        self.c.roundRect(MARGIN_L, self.y - 2 * mm, w, 6.5 * mm, 3 * mm, stroke=1, fill=1)
        self.c.setFillColor(HexColor("#7A4E00"))
        self.c.setFont("Helvetica-Bold", 8)
        self.c.drawString(MARGIN_L + 4 * mm, self.y, text)
        self.ln(10)

    # ---------------- page furniture ----------------
    def _header(self) -> None:
        self.c.setFont("Helvetica", 8)
        self.c.setFillColor(INK_DIM)
        self.c.drawString(MARGIN_L, PAGE_H - 12 * mm, TITLE)
        self.c.drawRightString(PAGE_W - MARGIN_R, PAGE_H - 12 * mm, f"Page {self.page}")
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.3)
        self.c.line(MARGIN_L, PAGE_H - 14 * mm, PAGE_W - MARGIN_R, PAGE_H - 14 * mm)

    def _footer(self) -> None:
        self.c.setFont("Helvetica-Oblique", 7.5)
        self.c.setFillColor(INK_DIM)
        self.c.drawCentredString(
            PAGE_W / 2, 12 * mm,
            "This template is a child-focused planning document. It is not a court order or a binding legal "
            "agreement. Consult a qualified family-law attorney where required.",
        )
        self.c.setFont("Helvetica-Oblique", 6.5)
        self.c.drawCentredString(PAGE_W / 2, 8 * mm, f"\u00a9 2026 {BRAND['org']} \u00b7 {BRAND['web']} \u00b7 All rights reserved.")

    def new_page(self) -> None:
        self._footer()
        self.c.showPage()
        self.page += 1
        self.y = PAGE_H - MARGIN_TOP
        self._header()

    def need(self, h_mm: float) -> None:
        if self.y - h_mm * mm < MARGIN_BOTTOM:
            self.new_page()

    def ln(self, h_mm: float) -> None:
        self.y -= h_mm * mm

    def save(self) -> None:
        self._footer()
        self.c.save()

    # ---------------- blanks ----------------
    def _name(self, base: str) -> str:
        self.n += 1
        safe = "".join(ch if ch.isalnum() else "_" for ch in base)[:40].strip("_") or "field"
        return f"{safe}_{self.n}"

    def field(self, x, y, w, h, tip: str, multiline=False, lines_hint=0, cell=False) -> None:
        if self.fillable:
            self.fields += 1
            self.c.acroForm.textfield(
                name=self._name(tip), tooltip=tip, x=x, y=y, width=w, height=h,
                borderStyle="inset", borderColor=FIELD_BORDER, fillColor=None if cell else FIELD_BG,
                textColor=INK, forceBorder=True, fieldFlags="multiline" if multiline else "",
                fontSize=9 if cell else 10,
            )
            return
        if cell:
            self.write_value(x, y, w, h, tip, multiline, cell)
            return  # table grid already drawn
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.35)
        if multiline:
            step = h / max(1, lines_hint)
            for i in range(1, lines_hint + 1):
                self.c.line(x, y + h - i * step + 1, x + w, y + h - i * step + 1)
        else:
            self.c.line(x, y + 1, x + w, y + 1)
        self.write_value(x, y, w, h, tip, multiline, cell, lines_hint)

    def box(self, x, y, tip: str) -> None:
        size = 3.5 * mm
        if self.fillable:
            self.fields += 1
            self.c.acroForm.checkbox(
                name=self._name("cb_" + tip), tooltip=tip, x=x, y=y, size=size, borderColor=ACCENT,
                fillColor=None, textColor=ACCENT, borderStyle="solid", borderWidth=1, forceBorder=True,
                checked=False,
            )
        else:
            self.c.setStrokeColor(ACCENT)
            self.c.setLineWidth(0.8)
            self.c.rect(x, y, size, size)
            picked = self.ticks.get(self.sec, [])
            if picked == "*" or any(tip.startswith(t) for t in picked):
                self.c.setStrokeColor(VALUE_INK)
                self.c.setLineWidth(1.3)
                self.c.line(x + 0.7 * mm, y + 1.8 * mm, x + 1.5 * mm, y + 0.8 * mm)
                self.c.line(x + 1.5 * mm, y + 0.8 * mm, x + 3 * mm, y + 3 * mm)

    # ---------------- text ----------------
    def h1(self, text: str) -> None:
        self.sec = text.split(".")[0] if text[0].isdigit() else text
        self.need(22)
        self.c.setFont("Helvetica-Bold", 19)
        self.c.setFillColor(ACCENT)
        self.c.drawString(MARGIN_L, self.y, text)
        self.ln(10)

    def kicker(self, text: str) -> None:
        self.need(30)
        self.c.setFont("Helvetica-Bold", 8)
        self.c.setFillColor(INK_DIM)
        self.c.drawString(MARGIN_L, self.y, text.upper())
        self.ln(6)

    def h3(self, text: str) -> None:
        self.need(10)
        self.ln(1)
        self.c.setFont("Helvetica-Bold", 10.5)
        self.c.setFillColor(INK)
        for line in wrap(text, CONTENT_W, self.c, "Helvetica-Bold", 10.5):
            self.c.drawString(MARGIN_L, self.y, line)
            self.ln(5)
        self.ln(0.5)

    def body(self, text: str, italic=False, size=10, color=INK, x=MARGIN_L) -> None:
        font = "Helvetica-Oblique" if italic else "Helvetica"
        self.c.setFont(font, size)
        self.c.setFillColor(color)
        for line in wrap(text, PAGE_W - MARGIN_R - x, self.c, font, size):
            self.need(6)
            self.c.setFont(font, size)
            self.c.setFillColor(color)
            self.c.drawString(x, self.y, line)
            self.ln(size * 0.5)
        self.ln(0.8)

    def hint(self, text: str) -> None:
        self.body(text, italic=True, size=9, color=INK_DIM)

    def callout(self, text: str) -> None:
        lines = wrap(text, CONTENT_W - 8 * mm, self.c, "Helvetica", 9.5)
        h = (4 + len(lines) * 4.6) * mm
        self.need(h / mm + 4)
        top = self.y + 3 * mm
        self.c.setFillColor(ACCENT_LIGHT)
        self.c.setStrokeColor(RULE)
        self.c.setLineWidth(0.3)
        self.c.rect(MARGIN_L, top - h, CONTENT_W, h, stroke=1, fill=1)
        self.c.setFillColor(INK)
        self.c.setFont("Helvetica", 9.5)
        y = top - 5 * mm
        for line in lines:
            self.c.drawString(MARGIN_L + 4 * mm, y, line)
            y -= 4.6 * mm
        self.y = top - h - 4 * mm

    # ---------------- form rows ----------------
    def fill_line(self, label: str, width_mm: float | None = None, tip: str | None = None) -> None:
        self.need(10)
        self.c.setFont("Helvetica", 10)
        self.c.setFillColor(INK)
        self.c.drawString(MARGIN_L, self.y, label)
        x = MARGIN_L + self.c.stringWidth(label, "Helvetica", 10) + 2
        end = PAGE_W - MARGIN_R if width_mm is None else min(PAGE_W - MARGIN_R, x + width_mm * mm)
        self.field(x, self.y - 1.8 * mm, end - x, 6 * mm, tip or label.strip(" :"))
        self.ln(8.5)

    def area(self, label: str, lines=3, tip: str | None = None) -> None:
        if label:
            self.h3(label)
        h = lines * 6.5 * mm
        self.need(lines * 6.5 + 3)
        self.field(MARGIN_L, self.y - h + 3 * mm, CONTENT_W, h, tip or label.strip(" :"), multiline=True, lines_hint=lines)
        self.y -= h + 1.5 * mm

    def check(self, label: str, indent_mm: float = 0) -> None:
        x = MARGIN_L + indent_mm * mm
        lines = wrap(label, PAGE_W - MARGIN_R - x - 6.5 * mm, self.c, "Helvetica", 10)
        self.need(len(lines) * 4.8 + 2)
        self.box(x, self.y - 1.2 * mm, label[:80])
        self.c.setFont("Helvetica", 10)
        self.c.setFillColor(INK)
        for i, line in enumerate(lines):
            self.c.drawString(x + 6.5 * mm, self.y, line)
            self.ln(4.8)
        self.ln(1.2)

    def checks(self, items) -> None:
        for it in items:
            self.check(it)

    def clause(self, num: int, *parts) -> None:
        """Numbered clause; string parts are text, blank(...) parts become inline write-in blanks."""
        size = 10
        x0 = MARGIN_L + 7 * mm
        right = PAGE_W - MARGIN_R
        space = self.c.stringWidth(" ", "Helvetica", size)
        tokens = []  # (kind, value, width, space_before)
        for p in parts:
            if isinstance(p, tuple) and p[0] is F:
                tokens.append(("f", p[2], p[1] * mm, True))
                continue
            words = p.split(" ")
            for i, w in enumerate(words):
                if not w:
                    continue
                sb = i > 0 or (p[:1] == " ") or not (w[0] in ".,;:)%'" or w.startswith("'s"))
                tokens.append(("t", w, self.c.stringWidth(w, "Helvetica", size), sb))
        lines, cur, cur_w = [], [], 0.0
        for t in tokens:
            add = t[2] + (space if cur and t[3] else 0)
            if cur and x0 + cur_w + add > right:
                lines.append(cur)
                cur, cur_w = [], 0.0
                add = t[2]
            cur.append(t)
            cur_w += add
        if cur:
            lines.append(cur)
        line_h = 6.2 if any(t[0] == "f" for t in tokens) else 5
        self.need(len(lines) * line_h + 2)
        self.c.setFont("Helvetica", size)
        self.c.setFillColor(INK)
        self.c.drawString(MARGIN_L, self.y, f"{num}.")
        for line in lines:
            x = x0
            for j, t in enumerate(line):
                if j and t[3]:
                    x += space
                if t[0] == "t":
                    self.c.setFont("Helvetica", size)
                    self.c.setFillColor(INK)
                    self.c.drawString(x, self.y, t[1])
                else:
                    self.field(x, self.y - 1.6 * mm, t[2], 5.4 * mm, t[1])
                x += t[2]
            self.ln(line_h)
        self.ln(1)

    def table(self, headers, widths_mm, rows=4, row_h=9.0, labels=None, tip_prefix="") -> None:
        """Header row + rows. If `labels` is given, column 0 shows that printed label instead of a blank."""
        widths = [w * mm for w in widths_mm]
        total = sum(widths)
        label_lines = []
        n_rows = len(labels) if labels else rows
        for r in range(n_rows):
            lab = labels[r] if labels else ""
            ls = wrap(lab, widths[0] - 3 * mm, self.c, "Helvetica", 8.5) if lab else []
            label_lines.append(ls)
        heights = [max(row_h, len(ls) * 3.7 + 3) * mm for ls in label_lines]
        if self.values is not None:
            for r in range(n_rows):
                row_name = (labels[r] if labels else f"row {r + 1}")[:40]
                for i, head in enumerate(headers):
                    if i == 0 and labels:
                        continue
                    n = len(wrap(self.value(f"{tip_prefix}{head or 'Value'} - {row_name}"), widths[i] - 3 * mm, self.c,
                                 "Helvetica-Oblique", 8.2))
                    heights[r] = max(heights[r], (n * 3.4 + 2.6) * mm)

        def draw_header():
            top = self.y
            self.c.setFillColor(ACCENT)
            self.c.setStrokeColor(ACCENT)
            self.c.rect(MARGIN_L, top - 6.5 * mm, total, 6.5 * mm, stroke=1, fill=1)
            self.c.setFillColor(WHITE)
            self.c.setFont("Helvetica-Bold", 8.8)
            x = MARGIN_L
            for i, h in enumerate(headers):
                self.c.drawString(x + 1.8 * mm, top - 4.5 * mm, h)
                x += widths[i]
            self.ln(6.5)

        self.need(6.5 + heights[0] / mm + 2)
        draw_header()
        for r in range(n_rows):
            h = heights[r]
            if self.y - h < MARGIN_BOTTOM:
                self.new_page()
                draw_header()
            x = MARGIN_L
            y = self.y - h
            for i, w in enumerate(widths):
                self.c.setStrokeColor(RULE)
                self.c.setLineWidth(0.4)
                self.c.rect(x, y, w, h)
                if i == 0 and labels:
                    self.c.setFillColor(ACCENT_LIGHT)
                    self.c.rect(x, y, w, h, stroke=1, fill=1)
                    self.c.setFillColor(INK)
                    self.c.setFont("Helvetica", 8.5)
                    ty = self.y - 3.8 * mm
                    for line in label_lines[r]:
                        self.c.drawString(x + 1.5 * mm, ty, line)
                        ty -= 3.7 * mm
                else:
                    head = headers[i] or "Value"
                    row_name = (labels[r] if labels else f"row {r + 1}")[:40]
                    self.field(x + 0.4 * mm, y + 0.4 * mm, w - 0.8 * mm, h - 0.8 * mm,
                               f"{tip_prefix}{head} - {row_name}", multiline=True, cell=True)
                x += w
            self.y = y
        self.ln(7)

    def signature(self, role: str) -> None:
        self.need(36)
        self.c.setFont("Helvetica-Bold", 11)
        self.c.setFillColor(ACCENT)
        self.c.drawString(MARGIN_L, self.y, role)
        self.ln(7)
        for label, w in (("Name:", 110), ("Signature:", 110), ("Date:", 60)):
            self.c.setFont("Helvetica", 10)
            self.c.setFillColor(INK)
            self.c.drawString(MARGIN_L, self.y, label)
            self.field(MARGIN_L + 24 * mm, self.y - 1.8 * mm, w * mm, 6 * mm, f"{role} {label.rstrip(':')}")
            self.ln(9)
        self.ln(3)


CHILD_COLS = ["", "Child A", "Child B", "Child C"]
CHILD_W = [56, 39, 39, 40]


def content(d: Doc) -> None:
    # ---------- Cover ----------
    d.ln(16)
    d.c.setFont("Helvetica-Bold", 26)
    d.c.setFillColor(ACCENT)
    d.c.drawString(MARGIN_L, d.y, BRAND["org"])
    d.ln(11)
    if BRAND["tagline"]:
        d.c.setFont("Helvetica", 10)
        d.c.setFillColor(INK_DIM)
        d.c.drawString(MARGIN_L, d.y + 4 * mm, BRAND["tagline"].upper())
        d.ln(4)
        d.c.setFont("Helvetica-Bold", 22)
        d.c.setFillColor(ACCENT)
    d.c.setFont("Helvetica-Bold", 22)
    d.c.drawString(MARGIN_L, d.y, "Co-Parenting Commitment Agreement")
    d.ln(8)
    d.body(EDITION, italic=True, size=9, color=INK_DIM)
    d.ln(2)
    if d.values is not None:
        d.ribbon(EXAMPLE_RIBBON)
    d.body("A child-focused planning document that converts both parents' shared goals, concerns, and priorities "
           "into practical, day-to-day commitments.")
    d.body("This template follows completion of both parents' Foundation Statements. Shared priorities flow into "
           "commitments; unresolved issues stay clearly labelled as items still requiring discussion or mediation. "
           "Completing this form does not create a court order or binding legal agreement.", italic=True)
    d.ln(2)
    d.callout(
        "How to use this template alongside a Foundation Statement:\n"
        "1. Complete a Foundation Statement for each parent separately.\n"
        "2. Fill in sections 1 to 22 of this form together, or reconcile section by section from each parent's "
        "Foundation Statement.\n"
        "3. Only items that both parents accept flow into the final Reconciled Summary on the last page. Everything "
        "else stays labelled as 'requires discussion' or 'requires mediation'.\n"
        "4. Use each child's initials, not their full name. Leave a blank empty, or write 'To be decided', "
        "if you have not agreed yet."
    )
    d.fill_line("Prepared for: ")
    d.fill_line("Date prepared: ", 80)

    # ---------- 1. Family Information ----------
    d.new_page(); d.h1("1. Family Information")
    d.fill_line("Parent 1: ")
    d.fill_line("Parent 2: ")
    d.ln(1)
    d.h3("Child or children")
    d.hint("Use initials only (for example E.S.), not full names.")
    d.table(["Child's initials", "Age", "School / grade", "Important needs"], [40, 16, 46, 72], rows=4, row_h=10)
    d.fill_line("Date prepared: ", 80)
    d.h3("Purpose of this agreement")
    d.checks([
        "Improve everyday co-parenting",
        "Prepare for mediation",
        "Address a specific parenting concern",
        "Create greater consistency between homes",
        "Support a child with educational, medical, or psychological needs",
        "Other",
    ])
    d.fill_line("Other: ")

    # ---------- 2. Our Shared Foundation ----------
    d.new_page(); d.h1("2. Our Shared Foundation")
    d.h3("Our shared goal for our child")
    d.body("We agree that our primary goal is to support our child's safety, stability, healthy development, and "
           "continuing relationship with each parent when appropriate.")
    d.area("Our additional shared goals:", 3)
    d.h3("What our child needs most from us")
    d.hint("Select the needs identified in both parents' Foundation Statements.")
    d.checks([
        "Safety", "Stability and predictable routines", "Freedom from parental conflict",
        "Healthy relationships with both parents", "Educational support", "Medical care",
        "Emotional or psychological support", "Consistent expectations between homes",
        "Support for special or developmental needs", "Meaningful family and community connections", "Other",
    ])
    d.fill_line("Other: ")
    d.h3("Our child-focused commitment")
    d.callout("Even when we disagree, we will make reasonable efforts to keep our child's needs at the centre of our "
              "decisions. We will not ask our child to carry messages, choose sides, gather information, or manage "
              "adult conflict.")

    # ---------- 3. Areas of Alignment ----------
    d.new_page(); d.h1("3. Areas of Alignment")
    d.hint("Tick the priorities that appear in BOTH Foundation Statements.")
    d.h3("We agree on the following")
    d.checks([
        "Our child's immediate needs", "Educational priorities", "Medical priorities",
        "Emotional or psychological needs", "Daily routines", "Activities and special events",
        "Important relationships", "Communication expectations", "Other",
    ])
    d.fill_line("Other: ")
    d.area("Our strongest areas of agreement are:", 3)
    d.area("We want our child to experience:", 3)

    # ---------- 4. Areas Requiring Further Discussion ----------
    d.new_page(); d.h1("4. Areas Requiring Further Discussion")
    d.body("These subjects are important but are not yet fully resolved. They do NOT flow into the Reconciled "
           "Summary unless the status is later changed to 'Agreement reached'.")
    d.table(["Topic", "Parent 1's concern", "Parent 2's concern", "Child-focused question"], [36, 45, 45, 48],
            rows=5, row_h=14)
    d.h3("Status of each issue")
    d.checks(["Agreement reached", "Temporary solution selected", "More information needed",
              "Professional guidance needed", "Refer to mediation", "Refer to attorneys or the court"])

    # ---------- 5. Parent Communication Agreement ----------
    d.new_page(); d.h1("5. Parent Communication Agreement")
    d.h3("Communication method")
    d.body("We will ordinarily communicate through:")
    d.checks(["Co-parenting application", "Email", "Text message", "Telephone", "Scheduled meeting",
              "Communication through an agreed professional", "Other"])
    d.fill_line("Other: ")
    d.h3("Expected response time")
    d.fill_line("Routine matters: within ", 30)
    d.fill_line("Time-sensitive child matters: within ", 30)
    d.body("Emergencies: as soon as reasonably possible.")
    d.h3("Communication commitments")
    d.body("We agree to:")
    d.checks([
        "Keep messages brief, informative, focused, and respectful.",
        "Discuss the child rather than past relationship grievances.",
        "Clearly identify requests, deadlines, and proposed solutions.",
        "Share important information within a reasonable time.",
        "Avoid insults, threats, excessive messaging, and hostile language.",
        "Pause a non-urgent conversation if it becomes unproductive.",
        "Preserve emergency communication for genuine emergencies.",
    ])
    d.area("Additional communication boundaries:", 3)

    # ---------- 6. Parenting-Time Transitions ----------
    d.new_page(); d.h1("6. Parenting-Time Transitions")
    d.h3("Regular exchange arrangements")
    d.fill_line("Location: ")
    d.fill_line("Time: ")
    d.fill_line("Transportation responsibility: ")
    d.fill_line("Authorised pickup persons: ")
    d.h3("We agree to")
    d.checks([
        "Prepare the child and necessary belongings on time.",
        "Keep exchanges calm and focused on the child.",
        "Avoid discussing disputed issues during exchanges.",
        "Notify the other parent promptly about significant delays.",
        "Never use the child to communicate complaints or schedule changes.",
    ])
    d.area("Special safety or transition arrangements:", 3)

    # ---------- 7. Education Agreement ----------
    d.new_page(); d.h1("7. Education Agreement")
    d.body("We agree to:")
    d.checks([
        "Share report cards, school notices, schedules, and important communications.",
        "Notify one another of parent-teacher conferences, ARD meetings, IEP or 504 meetings, disciplinary "
        "concerns, and significant academic changes.",
        "Permit both parents to participate in school matters when allowed.",
        "Support homework, attendance, tutoring, and agreed educational services.",
        "Avoid placing the child between different parental expectations.",
    ])
    d.fill_line("Primary school contact: ")
    d.area("Educational priorities:", 3)
    d.area("Decisions requiring joint discussion:", 3)

    # ---------- 8. Medical and Psychological Care ----------
    d.new_page(); d.h1("8. Medical and Psychological Care")
    d.body("We agree to share reasonably necessary information concerning:")
    d.checks(["Appointments", "Diagnoses", "Prescriptions and medication changes", "Treatment recommendations",
              "Insurance information", "Significant injuries or illnesses", "Counselling or psychological services",
              "Follow-up instructions"])
    d.h3("Current providers")
    d.table(["Type of provider", "Provider's name", "Contact information"], [50, 55, 69], rows=4, row_h=10)
    d.area("Medication-sharing plan:", 2)
    d.area("Emergency notification plan:", 2)
    d.area("Decisions requiring consultation:", 2)

    # ---------- 9-14 (unchanged from edition 1) ----------
    d.new_page(); d.h1("9. Activities and Special Events")
    d.body("We will make reasonable efforts to share information about:")
    d.checks(["Sports and extracurricular activities", "School programmes", "Performances",
              "Religious or cultural events", "Birthdays and celebrations", "Graduations and awards",
              "Travel affecting the child's schedule"])
    d.fill_line("How expenses will be discussed: ")
    d.fill_line("How schedule conflicts will be handled: ")
    d.h3("Conduct at shared events")
    d.callout("We will remain respectful, avoid confrontation, and allow our child to enjoy important events "
              "without feeling responsible for parental tension.")

    d.new_page(); d.h1("10. Consistency Between Homes")
    d.body("We agree that our homes do not have to be identical. When practical, we will seek consistency "
           "concerning:")
    d.checks(["School attendance and homework", "Bedtime and daily routines", "Medication", "Screen time",
              "Discipline and behavioural expectations", "Dietary or allergy needs", "Therapy recommendations",
              "Transportation safety", "Other"])
    d.fill_line("Other: ")
    d.area("The three areas where consistency matters most are:", 3)

    d.new_page(); d.h1("11. Problem-Solving Process")
    d.body("When a disagreement occurs, we will:")
    for i, s in enumerate(["Identify the specific issue.", "Exchange relevant information.",
                           "State the child's needs or interests.", "Offer reasonable options.",
                           "Select an option, temporary plan, or next step.", "Record the agreement in writing.",
                           "Review the outcome when appropriate."], 1):
        d.clause(i, s)
    d.h3("If we cannot reach agreement, we will consider")
    d.checks(["A scheduled co-parenting discussion", "Consultation with the child's provider",
              "Parent coordination or facilitation", "Mediation", "Consultation with attorneys", "Another process"])
    d.fill_line("Another process: ")
    d.fill_line("Agreed professional or mediator: ")

    d.new_page(); d.h1("12. Safety and Conflict Boundaries")
    d.callout("If direct communication is unsafe or subject to court restrictions, the safety plan or court order "
              "controls this agreement. This section does not require either parent to disclose confidential "
              "safety information to the other parent.")
    d.h3("Appropriate alternatives may include")
    d.checks(["Written-only communication", "A co-parenting application", "Neutral exchange locations",
              "Third-party exchanges", "Communication through professionals",
              "Supervised exchanges or parenting time", "Separate participation in meetings or mediation"])
    d.area("Applicable safety boundaries:", 3)

    d.new_page(); d.h1("13. Specific Action Plan")
    d.hint("Turn shared commitments into concrete actions. One row per commitment.")
    d.table(["Commitment", "Parent", "Deadline", "Confirmed by"], [70, 30, 34, 40], rows=8, row_h=11)

    d.new_page(); d.h1("14. Review Date")
    d.body("We will review this agreement:")
    d.checks(["In 30 days", "In 60 days", "In 90 days", "At the beginning of each school year",
              "After a significant change in the child's needs", "On a specific date"])
    d.fill_line("On: ", 80)
    d.h3("At the review, we will consider")
    for q in ["What is working?", "What is not working?", "Has our child's situation changed?",
              "Does any commitment need clarification?", "Is professional assistance needed?"]:
        d.body(f"-  {q}")

    # ================= Child Wellness & Growth Provisions (new in edition 2) =================
    d.new_page()
    d.kicker("Child Wellness & Growth Provisions")
    d.h1("15. Emotional Wellness")
    d.clause(1, "The parents agree that each child's emotional well-being is as important as education and "
                "physical health.")
    d.clause(2, "Both homes will keep a predictable routine for bedtime, homework and meals, and give",
             blank(14, "Hours of written notice for schedule changes"), "hours' written notice of any schedule change.")
    d.clause(3, "Each child's comfort items will travel with them between homes. Child's initials and items:",
             blank(70, "Comfort items by child"))
    d.clause(4, "Each parent will set aside one-on-one time with each child during their parenting time.")
    d.clause(5, "If either parent sees signs that a child is struggling (sleep problems, withdrawal, anger, falling "
                "grades), that parent will tell the other in writing within",
             blank(14, "Hours to tell the other parent"), "hours.")

    d.ln(2)
    d.h1("16. School Counseling")
    d.hint("Plan options: as needed (when the child, a teacher or either parent asks), regularly during the school "
           "year, or not needed now.")
    d.table(["Child's initials", "School counselor plan", "How often"], [40, 80, 54], rows=3, row_h=9)
    d.clause(1, "Each child will meet with their school counselor as set out in the table above.")
    d.clause(2, "Each parent may contact the counselor directly.")
    d.clause(3, "Both parents will sign any release the school requires so the counselor shares the same "
                "information with both parents.")

    d.new_page(); d.h1("17. Therapy and Counseling")
    d.hint("Plan options: begin now, begin if the school counselor recommends it, or not needed now.")
    d.table(["Child's initials", "Plan", "Type of therapy", "Frequency"], [34, 52, 48, 40], rows=3, row_h=9)
    d.clause(1, "If a school counselor recommends therapy for a child, the parents will act on that recommendation "
                "within", blank(14, "Days to act on a recommendation"), "days.")
    d.clause(2, "The parents will choose each therapist together, in writing.")
    d.clause(3, "The parent whose time it is takes the child to appointments. Telehealth is used when possible for:",
             blank(60, "Children who use telehealth"))
    d.clause(4, "Costs not covered by insurance are shared", blank(14, "Parent 1 percent"), "% by Parent 1 and",
             blank(14, "Parent 2 percent"), "% by Parent 2.")
    d.clause(5, "Both parents may speak with each child's therapist and school counselor.")
    d.clause(6, "Neither parent will ask a therapist to take sides or to testify about the other parent.")
    d.clause(7, "Neither parent will ask a child what was said in therapy.")
    d.clause(8, "If the parents later decide counseling is no longer needed, either parent may raise it again at "
                "any review or sooner if concerns arise.")
    d.clause(9, "These provisions are subject to any court order that assigns the right to consent to psychological "
                "or counseling treatment. If they conflict, the court order controls.")

    d.new_page(); d.h1("18. Individual Paths to Growth")
    d.clause(1, "The parents agree that each child has their own strengths and their own path, and will support "
                "each child's goals in both homes.")
    d.clause(2, "The shared goals below come from the areas both parents chose for each child. Each parent may keep "
                "their own wording in their Foundation Statement.")
    d.clause(3, "Each", blank(30, "Review month"), "(month), the parents will review these goals, note progress, "
                "and set the next year's goals together.")
    d.hint("Focus ideas: emotional health, learning at school, friendships, talents, independence, close "
           "relationships with both parents.")
    for child in ("A",) if d.values is not None else ("A", "B", "C"):
        d.need(62)
        d.h3(f"Child {child}")
        d.fill_line("Initials: ", 30, tip=f"Child {child} initials")
        d.fill_line("Strengths: ", tip=f"Child {child} strengths")
        d.fill_line("Growing in: ", tip=f"Child {child} growing in")
        d.table(["When", "Month / year", "Age then", "Shared goal", "Focus"], [26, 26, 18, 66, 38],
                labels=["1 year", "2 years", "5 years"], row_h=10, tip_prefix=f"Child {child} ")

    d.new_page(); d.h1("19. Sports and Group Activities")
    d.clause(1, "The parents plan to include each child in sports and group activities that build friendships and "
                "confidence, with no more than", blank(12, "Most activities at a time"), "activities at a time.")
    d.clause(2, "The parent whose time it is makes sure the child gets to scheduled practices, games and events, "
                "unless the table below says otherwise.")
    d.clause(3, "Both parents may attend games, recitals and public events, sitting apart and without discussing "
                "adult issues.")
    d.clause(4, "A new activity that falls during both parents' time requires written agreement before enrollment.")
    d.hint("Plan: continue, begin (when), or stop. Costs: for example 50% / 50%. Last column: does it fall during "
           "both parents' time? Yes or no.")
    d.table(["Child", "Activity", "Plan", "Transport", "Costs", "Both parents' time?"],
            [16, 32, 32, 26, 26, 42], rows=7, row_h=10)

    d.new_page(); d.h1("20. Smartphones, Devices and Social Media")
    d.table(CHILD_COLS, CHILD_W, labels=[
        "Child's initials",
        "Own smartphone (keeps it now, or from what age)",
        "Until then, how they call the other parent",
        "Social media (from what age)",
        "Recreational screen time on school days",
        "Devices put away (overnight and charged outside the bedroom, homework, meals)",
        "Contact with the other parent (a set daily call time, or whenever they want)",
        "Parental controls",
    ], row_h=10, tip_prefix="Phones ")
    d.clause(1, "Both parents will know the name of every social media account a child has.")
    d.clause(2, "In both homes, devices are put away as set out in the table above.")
    d.clause(3, "Neither parent will use a child or a child's device to carry messages, documents or schedule "
                "requests to the other parent.")
    d.clause(4, "Neither parent will use a child's device, accounts or location sharing to monitor the other "
                "parent's household. Any location sharing is for the child's own safety and is known to both parents.")
    d.clause(5, "Each parent will tell the other in writing, within", blank(14, "Hours to report device concerns"),
             "hours, about any contact from an unknown adult or harmful content found on a child's device.")

    d.new_page(); d.h1("21. Protecting Our Children's Feelings")
    d.clause(1, "Neither parent will speak badly about the other parent in front of either child.")
    d.clause(2, "Neither parent will use a child as a messenger, to report on the other home, or to settle "
                "disagreements.")
    d.clause(3, "Neither parent will discuss adult disputes or disagreements about this agreement with the children "
                "or within their hearing.")
    d.clause(4, "Both parents will support each child's love for the other parent, without guilt or pressure.")
    d.clause(5, "If a child is upset after a transition, the parents will check in with each other when the time "
                "is right.")

    # ---------- 22. Parent Acknowledgment ----------
    d.new_page(); d.h1("22. Parent Acknowledgment")
    d.body("This agreement reflects our present intentions and our commitment to child-focused co-parenting. "
           "Completing or signing this form does not replace an existing court order. We understand that legal "
           "provisions should be reviewed by qualified attorneys and, when required, approved by the court.")
    d.ln(4)
    d.signature("Parent 1")
    d.signature("Parent 2")

    # ---------- Reconciled Summary ----------
    d.new_page(); d.h1("Reconciled Summary")
    d.body("This is the polished output of the agreement. Only items that BOTH parents have accepted appear in the "
           "first three sections. Everything unresolved stays clearly labelled below in 'What still requires "
           "mediation' - the agreement should never make unresolved issues appear to be agreements.")
    for title, tip in [
        ("What We Agree On", "Pull from sections 3, 5-11 and 15-21 where BOTH parents ticked the same box or wrote "
                             "compatible language."),
        ("What Our Child Needs", "Pull from section 2 'What our child needs most' plus any child-specific "
                                 "priorities from both Foundation Statements."),
        ("What Each Parent Will Do", "Pull from section 13 (Specific Action Plan) - one commitment per row, with "
                                     "the responsible parent and deadline."),
        ("What Still Requires Mediation", "Pull ONLY from section 4 rows whose status is anything other than "
                                          "'Agreement reached', plus any section 11 escalation triggers that fired."),
    ]:
        d.h3(title)
        d.hint(tip)
        d.area("", 5, tip=title)


def build(fillable: bool, brand: str = "sacoparents") -> str:
    global BRAND, TITLE
    BRAND = BRANDS[brand]
    TITLE = f"{BRAND['org']}  Co-Parenting Commitment Agreement"
    path = f"{DOWNLOADS}/{BRAND['prefix']}{'-fillable' if fillable else ''}.pdf"
    d = Doc(path, fillable)
    content(d)
    d.save()
    return f"{path}  pages={d.page} fields={d.fields}"


def build_example() -> str:
    """Filled-in example built from the father's and mother's example Foundation Statements."""
    global BRAND, TITLE
    from agreement_v2_example import TICKS, VALUES
    BRAND = BRANDS["sacoparents"]
    TITLE = f"{BRAND['org']}  Co-Parenting Commitment Agreement  -  Example"
    path = f"{DOWNLOADS}/{BRAND['prefix']}-example.pdf"
    d = Doc(path, False, VALUES, TICKS)
    content(d)
    d.save()
    return f"{path}  pages={d.page}"


if __name__ == "__main__":
    for b in BRANDS:
        print(build(False, b))
        print(build(True, b))
    print(build_example())
