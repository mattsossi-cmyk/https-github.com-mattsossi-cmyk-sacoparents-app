"""True PDF of the Order of Referral.

The PDF is produced from the very same template HTML that is hashed when the judge signs (the document of record), so the legal
text has a single source of truth. Only the small vocabulary of tags/classes used by referral_order_template.py is understood."""
import re
from html.parser import HTMLParser
from pathlib import Path

from fpdf import FPDF

_FONT_DIR = Path(__file__).resolve().parent / "fonts"
LINE = 5.0            # mm, body leading at 11pt
BODY_PT = 11
INK = (0, 0, 0)
GRAY = (90, 90, 90)
RED = (180, 35, 24)
_VOID_TAGS = {"meta", "br", "link", "img"}
_INLINE = {"b", "strong", "i", "em", "span", "br", "u"}


class _N:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.children, self.parent = tag, attrs, [], parent

    @property
    def cls(self):
        return (self.attrs.get("class") or "").split()

    @property
    def style(self):
        return self.attrs.get("style") or ""

    def text(self):
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def kids(self):
        return [c for c in self.children if isinstance(c, _N)]

    def find(self, cls):
        for c in self.kids():
            if cls in c.cls:
                return c
            hit = c.find(cls)
            if hit:
                return hit
        return None


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _N("root", {}, None)
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        n = _N(tag, dict(attrs), self.cur)
        self.cur.children.append(n)
        if tag not in _VOID_TAGS:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        n = self.cur
        while n is not None and n.tag != tag:
            n = n.parent
        if n is not None and n.parent is not None:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.children.append(data)


def _px(style: str, prop: str) -> float:
    m = re.search(prop + r"\s*:\s*(-?[\d.]+)px", style)
    return float(m.group(1)) if m else 0.0


def _pt(style: str) -> float | None:
    m = re.search(r"font-size\s*:\s*([\d.]+)pt", style)
    return float(m.group(1)) if m else None


def _blank_underscores(style: str) -> str:
    m = re.search(r"min-width\s*:\s*([\d.]+)(px|%)", style)
    if not m:
        return "_" * 20
    n = 40 if m.group(2) == "%" else int(float(m.group(1)) / 6.2)
    return "_" * max(6, min(n, 48))


def _inline(node) -> str:
    """Our HTML inline markup -> fpdf2 markdown (**bold**, __italic__, --underline--)."""
    if isinstance(node, str):
        return re.sub(r"[ \t\r\n]+", " ", node).replace("\xa0", " ").replace("**", "* *").replace("__", "_ _").replace("--", "- -")
    if node.tag == "br":
        return "\n"
    if node.tag == "span" and "box" in node.cls:
        return ""
    inner = "".join(_inline(c) for c in node.children)
    if node.tag == "span" and "blank" in node.cls:
        value = inner.strip()
        return f"--**{value}**--" if value else _blank_underscores(node.style)
    if node.tag in ("b", "strong"):
        return f"**{inner}**" if inner.strip() else inner
    if node.tag in ("i", "em"):
        return f"__{inner}__" if inner.strip() else inner
    return inner


def _is_inline(c) -> bool:
    return isinstance(c, str) or c.tag in _INLINE


class _OrderPDF(FPDF):
    watermark: str | None = None
    watermark_rgb = (235, 235, 235)
    footer_lines: list[str] = []

    def header(self):  # drawn first, so the watermark sits under the text
        if self.watermark:
            self.set_font("serif", "B", 92)
            self.set_text_color(*self.watermark_rgb)
            with self.rotation(38, self.w / 2, self.h / 2):
                self.text(self.w / 2 - self.get_string_width(self.watermark) / 2, self.h / 2 + 15, self.watermark)
            self.set_text_color(*INK)

    def footer(self):
        self.set_font("sans", "", 7)
        heights = [self.multi_cell(0, 3.4, line, align="C", dry_run=True, output="HEIGHT") for line in self.footer_lines]
        self.set_y(-6 - sum(heights) - 3.4)
        self.set_text_color(*GRAY)
        for line in self.footer_lines:
            self.multi_cell(0, 3.4, line, align="C", new_x="LMARGIN", new_y="NEXT")
        self.cell(0, 3.4, f"Page {self.page_no()} of {{nb}}", align="C")
        self.set_text_color(*INK)


def _new_pdf() -> _OrderPDF:
    pdf = _OrderPDF(format="letter", unit="mm")
    for st, f in (("", "Regular"), ("B", "Bold"), ("I", "Italic"), ("BI", "BoldItalic")):
        pdf.add_font("serif", st, str(_FONT_DIR / f"LiberationSerif-{f}.ttf"))
    pdf.add_font("sans", "", str(_FONT_DIR / "DejaVuSans.ttf"))
    pdf.add_font("sans", "B", str(_FONT_DIR / "DejaVuSans-Bold.ttf"))
    pdf.set_margins(19, 19, 19)
    pdf.set_auto_page_break(auto=True, margin=24)
    pdf.set_author("SA CoParents Align · sacoparentsalign.com")
    pdf.set_creator("sacoparentsalign.com")
    pdf.set_title("Order of Referral to SA CoParents Align")
    return pdf


class _Renderer:
    def __init__(self, pdf: _OrderPDF, measuring: bool = False):
        self.pdf = pdf
        self.measuring = measuring
        self.scratch: _OrderPDF | None = None

    # ---- helpers
    @property
    def width(self) -> float:
        return self.pdf.w - self.pdf.l_margin - self.pdf.r_margin

    def para(self, md: str, *, size=BODY_PT, style="", align="J", indent=0.0, w=None, after=1.8):
        md = md.strip()
        if not md:
            return
        if align == "J" and "____" in md:  # blank rules must not be stretched by justification
            align = "L"
        p = self.pdf
        p.set_font("serif", style, size)
        p.set_text_color(*INK)
        p.set_x(p.l_margin + indent)
        p.multi_cell((w or self.width) - indent, LINE * size / BODY_PT, md, markdown=True, align=align, new_x="LMARGIN", new_y="NEXT")
        if after:
            p.ln(after)

    def measure(self, node) -> float:
        """Height this block would take, by rendering it on a scratch document."""
        if self.scratch is None:
            self.scratch = _new_pdf()
        s = self.scratch
        s.add_page()
        y0 = s.get_y()
        page = s.page
        _Renderer(s, measuring=True).block(node)
        return (s.get_y() - y0) if s.page == page else 10_000

    def keep(self, node):
        if self.measuring:
            return
        need = self.measure(node)
        p = self.pdf
        if need < (p.h - p.b_margin - p.t_margin) and p.get_y() + need > p.h - p.b_margin:
            p.add_page()

    # ---- blocks
    def block(self, node):
        if isinstance(node, str):
            self.para(_inline(node))
            return
        tag, cls = node.tag, node.cls
        if tag in ("head", "style", "title", "script"):
            return
        if tag in ("html", "body", "main", "root"):
            self.container(node)
        elif tag == "h2":
            p = self.pdf
            p.ln(3)
            p.set_draw_color(*INK)
            p.set_line_width(0.4)
            p.line(p.l_margin, p.get_y(), p.w - p.r_margin, p.get_y())
            p.ln(1.5)
            self.para(_inline(node).upper(), size=13, style="B", align="C", after=1.2)
            p.line(p.l_margin, p.get_y(), p.w - p.r_margin, p.get_y())
            p.set_line_width(0.2)
            p.ln(3)
        elif tag == "p":
            st = node.style
            top = _px(st, "margin-top")
            if top:
                self.pdf.ln(top * 0.26)
            self.para(_inline(node), indent=_px(st, "margin-left") * 0.26, after=0.6 if "margin:0" in st.replace(" ", "") else 1.8)
        elif tag == "ol":
            self.ordered_list(node)
        elif tag == "ul":
            self.ordered_list(node, bullets=True)
        elif tag == "div":
            self.div(node)
        else:
            self.container(node)

    def container(self, node, *, align="J", bold=False):
        """Render children; consecutive inline children become one paragraph."""
        run = []
        for c in node.children:
            if _is_inline(c):
                run.append(c)
                continue
            self.flush(run, align, bold)
            run = []
            self.block(c)
        self.flush(run, align, bold)

    def flush(self, run, align, bold):
        md = "".join(_inline(c) for c in run).strip()
        if md:
            self.para(f"**{md}**" if bold else md, align=align, after=1.2)

    def div(self, node):
        cls, st = node.cls, node.style
        if "caption" in cls:
            self.caption(node)
        elif "callout" in cls:
            self.callout(node)
        elif "opt" in cls:
            self.option(node)
        elif "keep" in cls:
            self.keep(node)
            self.container(node)
        elif "sig" in cls:
            self.signature(node)
        elif "meta" in cls:
            self.pdf.ln(5)
            p = self.pdf
            p.set_draw_color(150, 150, 150)
            p.line(p.l_margin, p.get_y(), p.w - p.r_margin, p.get_y())
            p.ln(1.5)
            p.set_text_color(*GRAY)
            p.set_font("sans", "", 7.5)
            p.multi_cell(self.width, 3.6, _inline(node).strip().replace("**", "").replace("--", ""), align="L", new_x="LMARGIN", new_y="NEXT")
            p.set_text_color(*INK)
        elif node.find("grid2") is not None and "grid2" not in cls:
            self.approved_block(node)
        elif "h" in cls:
            self.pdf.ln(2.5)
            self.para(f"**{_inline(node)}**", size=11.5, align="L", after=0.8)
        elif "sh" in cls:
            self.pdf.ln(1.5)
            self.para(f"**{_inline(node)}**", size=11, align="L", after=0.6)
        elif "border" in st and "center" in st:  # DRAFT / VOID / PROPOSED banner
            self.banner(_inline(node).strip(), RED if "B42318" in st else INK)
        else:
            top = _px(st, "margin-top")
            if top:
                self.pdf.ln(top * 0.26)
            indent = _px(st, "margin-left") * 0.26
            if indent:
                self.para(_inline(node), style="B" if "b" in cls else "", indent=indent, align="L", after=1.2)
            else:
                self.container(node, align="C" if "c" in cls else "R" if "r" in cls else "J", bold="b" in cls)

    def banner(self, text, rgb):
        p = self.pdf
        p.set_draw_color(*rgb)
        p.set_text_color(*rgb)
        p.set_line_width(0.5)
        p.set_font("sans", "B", 10)
        y = p.get_y()
        h = p.multi_cell(self.width - 8, 5, text, align="C", dry_run=True, output="HEIGHT") + 4
        p.rect(p.l_margin, y, self.width, h)
        p.set_xy(p.l_margin + 4, y + 2)
        p.multi_cell(self.width - 8, 5, text, align="C", new_x="LMARGIN", new_y="NEXT")
        p.set_y(y + h + 3)
        p.set_text_color(*INK)
        p.set_draw_color(*INK)
        p.set_line_width(0.2)

    def ordered_list(self, node, bullets=False):
        p = self.pdf
        items = [c for c in node.kids() if c.tag == "li"]
        for i, li in enumerate(items, 1):
            p.set_font("serif", "", BODY_PT)
            y = p.get_y()
            p.set_xy(p.l_margin + 4, y)
            p.cell(7, LINE, "•" if bullets else f"{i}.", align="C" if bullets else "L")
            p.set_xy(p.l_margin + 11, y)
            p.multi_cell(self.width - 11, LINE, _inline(li).strip(), markdown=True, align="J", new_x="LMARGIN", new_y="NEXT")
            p.ln(0.8)
        p.ln(1)

    def callout(self, node):
        self.keep(node)
        p = self.pdf
        y0 = p.get_y()
        l, r = p.l_margin, p.r_margin
        p.set_left_margin(l + 4)
        p.set_right_margin(r + 4)
        p.set_y(y0 + 2.5)
        self.container(node)
        p.set_left_margin(l)
        p.set_right_margin(r)
        y1 = p.get_y() + 0.5
        p.set_draw_color(*INK)
        p.set_line_width(0.35)
        p.rect(l, y0, self.width, y1 - y0)
        p.set_line_width(0.2)
        p.set_y(y1 + 3)

    def option(self, node):
        p = self.pdf
        box = node.find("box")
        checked = bool(box and box.text().strip())
        text = "".join(_inline(c) for c in node.children if not (isinstance(c, _N) and "box" in c.cls)).strip()
        p.set_font("serif", "", BODY_PT)
        need = p.multi_cell(self.width - 7.5, LINE, text, markdown=True, dry_run=True, output="HEIGHT")
        if p.get_y() + need > p.h - p.b_margin:
            p.add_page()
        x, y = p.l_margin + 1, p.get_y()
        p.set_draw_color(*INK)
        p.set_line_width(0.35)
        p.rect(x, y + 0.9, 3.6, 3.6)
        if checked:
            p.set_line_width(0.6)
            p.line(x + 0.7, y + 2.8, x + 1.6, y + 3.9)
            p.line(x + 1.6, y + 3.9, x + 3.1, y + 1.5)
        p.set_line_width(0.2)
        p.set_xy(p.l_margin + 7.5, y)
        p.multi_cell(self.width - 7.5, LINE, text, markdown=True, align="L" if "____" in text else "J", new_x="LMARGIN", new_y="NEXT")
        p.ln(1)

    def value_or_rule(self, x, w, value, *, size=BODY_PT, center=True):
        """A filled blank (bold underlined text) or an empty rule across the given width."""
        p = self.pdf
        if value:
            p.set_font("serif", "BU", size)
            p.set_xy(x, p.get_y())
            p.cell(w, LINE, value, align="C" if center else "L", new_x="LMARGIN", new_y="NEXT")
        else:
            y = p.get_y() + LINE - 0.8
            p.set_draw_color(*INK)
            p.line(x, y, x + w, y)
            p.set_y(p.get_y() + LINE)

    def caption(self, node):
        p = self.pdf
        cols = node.kids()
        col_w = (self.width - 12) / 2
        y0 = p.get_y()
        p.set_text_color(*INK)
        # left column
        left, right = cols[0], cols[2] if len(cols) > 2 else None
        xl, xr = p.l_margin, p.l_margin + col_w + 12
        ys = []
        for col, x in ((left, xl), (right, xr)):
            if col is None:
                continue
            p.set_y(y0)
            for child in col.kids():
                blank = child.find("blank") if "blank" not in child.cls else child
                if blank is not None and child.tag == "div" and not [c for c in child.children if isinstance(c, str) and c.strip()]:
                    self.value_or_rule(x, col_w, _inline(blank).replace("**", "").replace("--", "").strip("_ "))
                    continue
                p.set_font("serif", "B", BODY_PT)
                p.set_xy(x, p.get_y())
                p.multi_cell(col_w, LINE, _inline(child).strip(), markdown=True, align="R" if "r" in child.cls else "L", new_x="LMARGIN", new_y="NEXT")
                p.ln(1.2)
            ys.append(p.get_y())
        # section marks
        p.set_font("serif", "B", BODY_PT)
        for i in range(5):
            p.set_xy(p.l_margin + col_w, y0 + i * 3.6)
            p.cell(12, 3.6, "§", align="C")
        p.set_y(max(ys + [y0 + 20]) + 1)

    def signature(self, node):
        p = self.pdf
        box = node.find("sigbox") or node
        w = 95
        x = p.w - p.r_margin - w
        need = 30
        if p.get_y() + need > p.h - p.b_margin:
            p.add_page()
        p.ln(6)
        for child in box.kids():
            text = _inline(child).strip()
            if "esig" in child.cls:
                p.set_font("serif", "I", BODY_PT)
                p.set_xy(x, p.get_y())
                p.cell(w, 6, text.replace("**", "").replace("--", ""), align="C", new_x="LMARGIN", new_y="NEXT")
                p.set_draw_color(*INK)
                p.line(x, p.get_y(), x + w, p.get_y())
                p.ln(0.8)
                continue
            size = _pt(child.style) or BODY_PT
            p.set_font("serif", "B" if "b" in child.cls else "", size)
            p.set_xy(x, p.get_y())
            p.multi_cell(w, LINE * size / BODY_PT, text.replace("**", "").replace("--", ""), align="C", new_x="LMARGIN", new_y="NEXT")
        p.ln(2)

    def approved_block(self, node):
        p = self.pdf
        self.keep(node)
        p.ln(4)
        for child in node.kids():
            if "grid2" in child.cls:
                break
            self.para(f"**{_inline(child)}**", align="L", after=5)
        grid = node.find("grid2")
        col_w = (self.width - 10) / 2
        y0 = p.get_y()
        ys = []
        for i, col in enumerate(grid.kids()):
            x = p.l_margin + i * (col_w + 10)
            p.set_y(y0)
            for c in col.children:
                if isinstance(c, str) and not c.strip():
                    continue
                if isinstance(c, _N) and "blank" in c.cls:
                    self.value_or_rule(x, col_w, _inline(c).replace("**", "").replace("--", "").strip("_ "), center=False)
                    continue
                p.set_font("serif", "", 10)
                p.set_xy(x, p.get_y())
                p.multi_cell(col_w, 4.6, _inline(c).strip(), markdown=True, align="L", new_x="LMARGIN", new_y="NEXT")
            ys.append(p.get_y())
        p.set_y(max(ys))


def build_order_pdf(html_doc: str, *, footer_lines: list[str], watermark: str | None = None, watermark_rgb=(235, 235, 235)) -> bytes:
    """Render the template HTML to a letter-size PDF with the given footer (fingerprint etc.) and optional watermark."""
    tree = _Tree()
    tree.feed(html_doc)
    pdf = _new_pdf()
    pdf.footer_lines = footer_lines
    pdf.watermark = watermark
    pdf.watermark_rgb = watermark_rgb
    pdf.add_page()
    main = tree.root.find("paper") or tree.root
    _Renderer(pdf).block(main)
    return bytes(pdf.output())
