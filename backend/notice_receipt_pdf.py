"""Signed 'Parent Acknowledgment of Important Notices' PDF (owner's design): branded header, purple title bar, info callout, details
table with the River Walk artwork, one card per notice (checkbox + icon + statement), note box, then the full text of each notice."""
import os

from pdf_common import BODY, DARK, FONT, GRAY, PURPLE, TEAL, _new_pdf, _s

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIVERWALK = os.path.join(ROOT, "frontend", "public", "align-hero-riverwalk.jpg")
LILAC, MINT, WHITE = (243, 238, 250), (228, 245, 243), (255, 255, 255)
LINE = (215, 205, 230)


def _mc(pdf, h: float, text: str, w: float = 0) -> None:
    pdf.multi_cell(w, h, text, new_x="LMARGIN", new_y="NEXT")


def _waves(pdf) -> None:
    """Teal/purple sweeps in the page corners (clipped by the page edge)."""
    pdf.set_fill_color(*PURPLE)
    pdf.ellipse(-60, -28, 150, 36, style="F")
    pdf.set_fill_color(*TEAL)
    pdf.ellipse(pdf.w - 110, -30, 170, 36, style="F")
    pdf.set_fill_color(*WHITE)
    pdf.ellipse(-40, -40, pdf.w + 80, 48, style="F")
    pdf.set_fill_color(*TEAL)
    pdf.ellipse(-60, pdf.h - 8, 150, 36, style="F")
    pdf.set_fill_color(*PURPLE)
    pdf.ellipse(pdf.w - 110, pdf.h - 6, 170, 36, style="F")
    pdf.set_fill_color(*WHITE)
    pdf.ellipse(-40, pdf.h - 8, pdf.w + 80, 48, style="F")


def _skyline(pdf, x: float, y: float, w: float) -> None:
    """San Antonio skyline silhouette with the Tower of the Americas, in purple."""
    pdf.set_fill_color(*PURPLE)
    heights = [3, 5, 4, 7, 5, 9, 6, 4, 8, 5, 3, 6, 4]
    bw = w / (len(heights) + 4)
    cx = x
    for i, h in enumerate(heights):
        if i == 6:  # tower
            pdf.rect(cx + bw * 0.4, y - 16, bw * 0.25, 16, style="F")
            pdf.ellipse(cx - bw * 0.1, y - 13, bw * 1.3, 2.6, style="F")
            cx += bw * 1.1
        pdf.rect(cx, y - h, bw * 0.85, h, style="F")
        cx += bw
    pdf.rect(x, y - 0.6, cx - x, 0.6, style="F")


def receipt_header(pdf) -> None:
    _waves(pdf)
    y = 16
    _skyline(pdf, pdf.l_margin + 24, y + 2, 70)
    pdf.set_xy(pdf.l_margin, y + 3)
    pdf.set_font(FONT, "B", 22)
    pdf.set_text_color(*PURPLE)
    pdf.cell(pdf.get_string_width("SA CoParents ") + 1, 10, "SA CoParents ")
    pdf.set_text_color(*TEAL)
    pdf.set_font(FONT, "BI", 22)
    pdf.cell(40, 10, "ALIGN®")
    pdf.set_xy(pdf.l_margin + 4, y + 13)
    pdf.set_font(FONT, "", 9.5)
    pdf.set_text_color(*DARK)
    pdf.cell(100, 5, "Agreement Starts with Alignment®")
    pdf.set_draw_color(*PURPLE)
    pdf.set_line_width(0.5)
    pdf.line(pdf.w - pdf.r_margin - 46, y + 2, pdf.w - pdf.r_margin - 46, y + 17)
    pdf.set_xy(pdf.w - pdf.r_margin - 42, y + 1)
    pdf.set_font(FONT, "B", 9)
    pdf.set_text_color(*PURPLE)
    pdf.multi_cell(42, 4.3, "CHILD-FOCUSED\nSOLUTIONS\nSTRONGER\nTOMORROWS™", align="R")
    pdf.set_xy(pdf.l_margin, y + 22)


def _title_bar(pdf, text: str) -> None:
    y = pdf.get_y()
    pdf.set_fill_color(*PURPLE)
    pdf.rect(pdf.l_margin, y, pdf.w - pdf.l_margin - pdf.r_margin, 11, style="F", round_corners=True, corner_radius=3)
    pdf.set_xy(pdf.l_margin, y)
    pdf.set_font(FONT, "B", 15)
    pdf.set_text_color(*WHITE)
    pdf.cell(pdf.w - pdf.l_margin - pdf.r_margin, 11, _s(text), align="C")
    pdf.set_xy(pdf.l_margin, y + 15)


def _info_icon(pdf, cx: float, cy: float, r: float = 3.6) -> None:
    pdf.set_fill_color(*TEAL)
    pdf.ellipse(cx - r, cy - r, 2 * r, 2 * r, style="F")
    pdf.set_fill_color(*WHITE)
    pdf.ellipse(cx - 0.55, cy - 2.3, 1.1, 1.1, style="F")
    pdf.rect(cx - 0.5, cy - 0.8, 1.0, 3.0, style="F")


def _callout(pdf, text: str, italic: bool = False, icon=None) -> None:
    w = pdf.w - pdf.l_margin - pdf.r_margin
    pdf.set_font(FONT, "I" if italic else "", 10)
    lines = pdf.multi_cell(w - 22, 5.0, _s(text), dry_run=True, output="LINES")
    h = max(14, len(lines) * 5.0 + 6)
    if pdf.get_y() + h > pdf.h - 24:
        pdf.add_page()
    y = pdf.get_y()
    pdf.set_fill_color(*MINT)
    pdf.rect(pdf.l_margin, y, w, h, style="F", round_corners=True, corner_radius=3)
    (icon or _info_icon)(pdf, pdf.l_margin + 9, y + h / 2)
    pdf.set_xy(pdf.l_margin + 18, y + 3)
    pdf.set_text_color(*DARK)
    pdf.multi_cell(w - 22, 5.0, _s(text))
    pdf.set_xy(pdf.l_margin, y + h + 4)


def _riverwalk_crop():
    """Middle band of the hero artwork (bridge, tower, no caption text), cached once."""
    global _CROP
    if _CROP is None and os.path.exists(RIVERWALK):
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.open(RIVERWALK).crop((640, 200, 1348, 651)).save(buf, format="JPEG", quality=85)
        _CROP = buf.getvalue()
    return _CROP


_CROP = None


def _details(pdf, rows: list[tuple[str, str]]) -> None:
    w = pdf.w - pdf.l_margin - pdf.r_margin
    img_w = 66
    tbl_w = w - img_w - 4
    rh = 5.8
    y0 = pdf.get_y()
    h = rh * len(rows) + 4
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.4)
    pdf.rect(pdf.l_margin, y0, w, h, style="D", round_corners=True, corner_radius=3)
    for i, (label, value) in enumerate(rows):
        y = y0 + 2 + i * rh
        if i % 2 == 0:
            pdf.set_fill_color(*LILAC)
            pdf.rect(pdf.l_margin + 1.5, y, tbl_w - 1.5, rh, style="F", round_corners=True, corner_radius=1)
        pdf.set_xy(pdf.l_margin + 4, y)
        pdf.set_font(FONT, "B", 10)
        pdf.set_text_color(*PURPLE)
        pdf.cell(46, rh, _s(label + ":"))
        pdf.set_font(FONT, "", 10)
        pdf.set_text_color(*DARK)
        pdf.cell(tbl_w - 50, rh, _s(str(value)))
    crop = _riverwalk_crop()
    if crop:
        from io import BytesIO
        ix, iy, iw, ih = pdf.l_margin + tbl_w + 2, y0 + 1.5, img_w - 1.5, h - 3
        with pdf.rect_clip(ix, iy, iw, ih):
            pdf.image(BytesIO(crop), ix, iy, h=ih)
    pdf.set_xy(pdf.l_margin, y0 + h + 5)


def _checkbox(pdf, x: float, y: float, size: float = 5.2) -> None:
    pdf.set_draw_color(*DARK)
    pdf.set_line_width(0.6)
    pdf.rect(x, y, size, size, style="D", round_corners=True, corner_radius=1)
    pdf.set_draw_color(*PURPLE)
    pdf.set_line_width(0.9)
    pdf.line(x + 1.1, y + size * 0.55, x + size * 0.42, y + size - 1.1)
    pdf.line(x + size * 0.42, y + size - 1.1, x + size - 0.9, y + 1.0)


def _icon_shield(pdf, cx: float, cy: float) -> None:
    pdf.set_fill_color(*PURPLE)
    pdf.polygon([(cx - 6, cy - 6.5), (cx, cy - 8.5), (cx + 6, cy - 6.5), (cx + 6, cy), (cx, cy + 8), (cx - 6, cy)], style="F")
    pdf.set_fill_color(*WHITE)
    pdf.rect(cx - 2.6, cy - 1.2, 5.2, 4.2, style="F", round_corners=True, corner_radius=0.6)
    pdf.set_draw_color(*WHITE)
    pdf.set_line_width(0.9)
    pdf.ellipse(cx - 1.9, cy - 3.6, 3.8, 3.8, style="D")
    pdf.set_fill_color(*PURPLE)
    pdf.rect(cx - 2.6, cy - 1.2, 5.2, 1.2, style="F")
    pdf.ellipse(cx - 0.6, cy + 0.2, 1.2, 1.2, style="F")


def _icon_scales(pdf, cx: float, cy: float) -> None:
    pdf.set_draw_color(*PURPLE)
    pdf.set_fill_color(*PURPLE)
    pdf.set_line_width(0.9)
    pdf.line(cx, cy - 7.5, cx, cy + 6)
    pdf.line(cx - 7, cy - 4.5, cx + 7, cy - 4.5)
    pdf.rect(cx - 4, cy + 6, 8, 1.4, style="F")
    pdf.ellipse(cx - 1.3, cy - 8.8, 2.6, 2.6, style="F")
    for sx in (-7, 7):
        pdf.line(cx + sx, cy - 4.5, cx + sx - 3, cy + 1.2)
        pdf.line(cx + sx, cy - 4.5, cx + sx + 3, cy + 1.2)
        pdf.ellipse(cx + sx - 3.6, cy + 0.6, 7.2, 2.4, style="F")


def _icon_ai(pdf, cx: float, cy: float) -> None:
    pdf.set_draw_color(*PURPLE)
    pdf.set_fill_color(*PURPLE)
    pdf.set_line_width(0.9)
    pdf.rect(cx - 7, cy - 7, 14, 10, style="D", round_corners=True, corner_radius=1)
    pdf.polygon([(cx - 9, cy + 5.5), (cx + 9, cy + 5.5), (cx + 7.5, cy + 3.3), (cx - 7.5, cy + 3.3)], style="F")
    pdf.set_font(FONT, "B", 7.5)
    pdf.set_text_color(*PURPLE)
    pdf.set_xy(cx - 7, cy - 6)
    pdf.cell(14, 8, "AI", align="C")


def _icon_clipboard(pdf, cx: float, cy: float) -> None:
    pdf.set_draw_color(*PURPLE)
    pdf.set_fill_color(*PURPLE)
    pdf.set_line_width(0.8)
    pdf.rect(cx - 4, cy - 5, 8, 11, style="D", round_corners=True, corner_radius=0.8)
    pdf.rect(cx - 2, cy - 6, 4, 2, style="F", round_corners=True, corner_radius=0.5)
    for i in range(3):
        yy = cy - 2.2 + i * 2.6
        pdf.line(cx - 2.6, yy + 0.4, cx - 1.6, yy + 1.2)
        pdf.line(cx - 1.6, yy + 1.2, cx - 0.4, yy - 0.3)
        pdf.line(cx + 0.6, yy + 0.5, cx + 2.8, yy + 0.5)


ICONS = {"confidentiality": _icon_shield, "professional": _icon_scales, "ai": _icon_ai}


def _notice_card(pdf, n: dict) -> None:
    w = pdf.w - pdf.l_margin - pdf.r_margin
    text_x = pdf.l_margin + 40
    text_w = w - 44
    pdf.set_font(FONT, "", 9.5)
    lines = pdf.multi_cell(text_w, 4.4, _s(n["ack_statement"]), dry_run=True, output="LINES")
    h = max(25, 4 + 7 + len(lines) * 4.4 + 3)
    if pdf.get_y() + h > pdf.h - 24:
        pdf.add_page()
    y = pdf.get_y()
    pdf.set_draw_color(*(PURPLE if n["id"] != "professional" else TEAL))
    pdf.set_line_width(0.5)
    pdf.set_fill_color(*WHITE)
    pdf.rect(pdf.l_margin, y, w, h, style="DF", round_corners=True, corner_radius=3)
    _checkbox(pdf, pdf.l_margin + 5, y + h / 2 - 2.6)
    pdf.set_fill_color(*(LILAC if n["id"] != "professional" else MINT))
    pdf.rect(pdf.l_margin + 14, y + h / 2 - 11, 22, 22, style="F", round_corners=True, corner_radius=2)
    ICONS[n["id"]](pdf, pdf.l_margin + 25, y + h / 2)
    pdf.set_xy(text_x, y + 4)
    pdf.set_font(FONT, "B", 12)
    pdf.set_text_color(*PURPLE)
    pdf.cell(text_w, 7, _s(n["title"]))
    pdf.set_xy(text_x, y + 11)
    pdf.set_font(FONT, "", 9.5)
    pdf.set_text_color(*DARK)
    pdf.multi_cell(text_w, 4.4, _s(n["ack_statement"]))
    pdf.set_xy(pdf.l_margin, y + h + 3.5)


def _notice_text(pdf, n: dict) -> None:
    pdf.set_font(FONT, "B", 8.5)
    pdf.set_text_color(*TEAL)
    pdf.cell(0, 5, _s(f"{n['brand']} · {n['kicker']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(FONT, "B", 13)
    pdf.set_text_color(*DARK)
    _mc(pdf, 7, _s(n["title"]))
    pdf.set_font(FONT, "I", 10)
    pdf.set_text_color(*BODY)
    _mc(pdf, 5.6, _s(n["tagline"]))
    pdf.set_font(FONT, "", 10)
    _mc(pdf, 5.6, _s(n["intro"]))
    for s in n["sections"]:
        pdf.ln(2.5)
        pdf.set_font(FONT, "B", 10.5)
        pdf.set_text_color(*DARK)
        _mc(pdf, 6, _s(s["heading"]))
        pdf.set_font(FONT, "", 10)
        pdf.set_text_color(*BODY)
        for line in s["lines"]:
            _mc(pdf, 5.6, _s(line))
            pdf.ln(0.8)
        for b in s.get("bullets", []):
            pdf.set_x(pdf.l_margin + 5)
            _mc(pdf, 5.6, _s(f"• {b}"))
    pdf.ln(4)
    pdf.set_font(FONT, "B", 10.5)
    pdf.set_text_color(*PURPLE)
    for c in n["closing"]:
        pdf.cell(0, 6, _s(c), new_x="LMARGIN", new_y="NEXT")


def build_receipt_pdf(doc: dict, role: str, ack: dict, notices: list[dict]) -> bytes:
    pdf = _new_pdf()
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.footer_meta = f"Parent Acknowledgment of Important Notices · Case {doc.get('case_code') or ''} · Parent {role.upper()}{(' – ' + ack['name']) if ack.get('name') else ''} · Notice version {ack.get('version', '')}"
    receipt_header(pdf)
    pdf.brand_header_fn = receipt_header
    _title_bar(pdf, "Parent Acknowledgment of Important Notices")
    _callout(pdf, "The parent named below read the following important notices, checked each box, and acknowledged their understanding before continuing with SA CoParents Align.")
    signed = ack.get("at", "")[:16].replace("T", " ") + " UTC"
    _details(pdf, [("Case ID", doc.get("case_code") or "—"), ("Child", doc.get("child_name") or "—"), ("Parent", f"Parent {role.upper()} · {ack.get('name') or ''}".rstrip(" ·")),
                   ("Signed (typed name)", ack.get("signature_name") or ack.get("name") or "—"), ("Date and Time", signed), ("Notice Version", ack.get("version", "")),
                   ("Signed via", (ack.get("via") or "case page").title())])
    for n in notices:
        _notice_card(pdf, n)
    _callout(pdf, "This document records that the parent named above ticked all three acknowledgment boxes and typed their name in SA CoParents Align. "
                  "It contains no assessment answers or messages. Keep it for your attorney. The full text of the three notices follows.", italic=True, icon=_icon_clipboard)
    for n in notices:
        pdf.add_page()
        _notice_text(pdf, n)
    pdf.set_font(FONT, "", 9)
    pdf.set_text_color(*GRAY)
    return bytes(pdf.output())
