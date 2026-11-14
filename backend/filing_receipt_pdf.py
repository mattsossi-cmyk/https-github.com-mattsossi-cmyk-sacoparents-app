"""Stamped "Filed with the Court" receipt the professional gets the moment a report is filed (one page, branded like the notice receipts)."""
from datetime import datetime, timezone

from notice_receipt_pdf import LILAC, _callout, _title_bar, receipt_header
from pdf_common import DARK, FONT, GRAY, PURPLE, TEAL, _new_pdf, _s

RED = (178, 34, 52)


def _stamp(pdf, filed_at: str) -> None:
    """Rotated red 'FILED' stamp, top-right of the body."""
    x, y = pdf.w - pdf.r_margin - 58, pdf.get_y() + 2
    with pdf.rotation(-8, x + 27, y + 14):
        pdf.set_draw_color(*RED)
        pdf.set_line_width(1.1)
        pdf.rect(x, y, 54, 28, style="D", round_corners=True, corner_radius=2)
        pdf.set_text_color(*RED)
        pdf.set_font(FONT, "B", 17)
        pdf.set_xy(x, y + 3)
        pdf.cell(54, 9, "FILED", align="C")
        pdf.set_font(FONT, "B", 7.5)
        pdf.set_xy(x, y + 12.5)
        pdf.cell(54, 4, _s("with the court via SA CoParents Align"), align="C")
        pdf.set_font(FONT, "", 8)
        pdf.set_xy(x, y + 18)
        pdf.cell(54, 4, _s(filed_at[:16].replace("T", " ") + " UTC"), align="C")


def _rows(pdf, rows: list[tuple[str, str]]) -> None:
    """Full-width label/value table (long values wrap; no side image)."""
    w = pdf.w - pdf.l_margin - pdf.r_margin
    lw = 46
    for i, (label, value) in enumerate(rows):
        pdf.set_font(FONT, "", 10)
        lines = pdf.multi_cell(w - lw - 6, 5.4, _s(str(value)), dry_run=True, output="LINES")
        rh = max(6.2, len(lines) * 5.4 + 1)
        y = pdf.get_y()
        if i % 2 == 0:
            pdf.set_fill_color(*LILAC)
            pdf.rect(pdf.l_margin, y, w, rh, style="F", round_corners=True, corner_radius=1)
        pdf.set_xy(pdf.l_margin + 3, y + 0.5)
        pdf.set_font(FONT, "B", 10)
        pdf.set_text_color(*PURPLE)
        pdf.cell(lw, 5.4, _s(label + ":"))
        pdf.set_xy(pdf.l_margin + lw + 3, y + 0.5)
        pdf.set_font(FONT, "", 10)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(w - lw - 6, 5.4, _s(str(value)))
        pdf.set_xy(pdf.l_margin, y + rh)
    pdf.ln(4)


def build_filing_receipt_pdf(ref: dict, filed: dict, case: dict | None, pro_name: str) -> bytes:
    pdf = _new_pdf()
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.footer_meta = f"Filing receipt · Cause No. {ref.get('cause_number') or ''} · Case {ref.get('case_code') or ''} · generated {datetime.now(timezone.utc).isoformat()[:16].replace('T', ' ')} UTC"
    receipt_header(pdf)
    _title_bar(pdf, "Filed with the Court - Filing Receipt")
    top = pdf.get_y()
    _stamp(pdf, filed.get("filed_at", ""))
    pdf.set_xy(pdf.l_margin, top + 2)
    pdf.set_font(FONT, "", 10.5)
    pdf.set_text_color(*DARK)
    pdf.multi_cell(pdf.w - pdf.l_margin - pdf.r_margin - 66, 5.2, _s(f"{pro_name or 'The assigned professional'} filed the final report for this court-ordered matter. "
                   "It was delivered to the referring judge's Judicial Portal, the judge was notified there, and the order moved to Orders Processed."))
    pdf.set_xy(pdf.l_margin, max(pdf.get_y(), top + 36) + 4)
    acks = ((case or {}).get("court_notice_ack") or {})
    ack_line = " · ".join(f"Parent {r.upper()} {('signed ' + acks[r].get('at', '')[:10]) if acks.get(r) else 'not signed'}" for r in ("a", "b"))
    size_kb = f"{max(1, round(filed.get('size', 0) / 1024))} KB" if filed.get("size") else "—"
    _rows(pdf, [("Cause No.", ref.get("cause_number") or "—"), ("Court", ref.get("court_name") or "—"), ("Referring Judge", ref.get("judge_name") or "—"),
                ("Case ID", ref.get("case_code") or "—"), ("Child", ref.get("child_initials") or (case or {}).get("child_name") or "—"),
                ("Filed by", pro_name or "—"), ("Filed at", filed.get("filed_at", "")[:16].replace("T", " ") + " UTC"),
                ("Document", f"{filed.get('filename', '')} · {size_kb}"), ("Important Notices", ack_line)])
    pdf.set_font(FONT, "B", 9)
    pdf.set_text_color(*PURPLE)
    pdf.cell(0, 5, "Document fingerprint (SHA-256)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(FONT, "", 8.5)
    pdf.set_text_color(*GRAY)
    pdf.multi_cell(0, 4.5, _s(filed.get("sha256") or "—"))
    pdf.ln(3)
    if filed.get("note"):
        pdf.set_font(FONT, "B", 9)
        pdf.set_text_color(*PURPLE)
        pdf.cell(0, 5, "Note to the court", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font(FONT, "", 10)
        pdf.set_text_color(*DARK)
        pdf.multi_cell(0, 5, _s(filed["note"]))
        pdf.ln(3)
    _callout(pdf, "Keep this receipt for your records. It confirms delivery of the named document to the referring judge inside SA CoParents Align; "
                  "it is not a clerk's file stamp and does not replace any filing the court requires through its own clerk. The fingerprint above lets anyone verify the exact PDF that was delivered.", italic=True)
    pdf.set_font(FONT, "I", 8.5)
    pdf.set_text_color(*TEAL)
    pdf.cell(0, 5, _s("Child-Focused Solutions. Stronger Tomorrows.™"), align="C")
    return bytes(pdf.output())
