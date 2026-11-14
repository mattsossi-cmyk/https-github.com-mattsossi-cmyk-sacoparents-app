"""Legal-review copy of the three court-referred Important Notices: full text, one document, labelled with the notice version,
with a sign-off block for the reviewing family-law attorney. Served at GET /api/court-notices/review.pdf."""
from datetime import datetime, timezone

from notice_receipt_pdf import _mc, _notice_text, _title_bar, receipt_header
from pdf_common import BODY, DARK, FONT, GRAY, PURPLE, _new_pdf, _s


def build_review_pdf(notices: list[dict], version: str, ack_version_note: str = "") -> bytes:
    pdf = _new_pdf()
    pdf.set_auto_page_break(auto=True, margin=22)
    pdf.footer_meta = f"Important Notices — text for legal review · version {version} · generated {datetime.now(timezone.utc).strftime('%Y-%m-%d')}"
    receipt_header(pdf)
    pdf.brand_header_fn = receipt_header
    _title_bar(pdf, f"Important Notices — Text for Legal Review · v{version}")
    pdf.set_font(FONT, "", 10.5)
    pdf.set_text_color(*BODY)
    _mc(pdf, 5.6, _s("This document contains the complete, current wording of the three notices every court-referred parent must read and acknowledge in SA CoParents Align "
                     "(one checkbox under each notice, one typed signature). It is provided for review by a Texas family-law attorney for consistency with Texas law, the applicable "
                     "court order, and the platform's actual information-sharing controls before publication. Any approved change is published as a new version, and parents are asked to sign the new version."))
    pdf.ln(2)
    pdf.set_font(FONT, "B", 10.5)
    pdf.set_text_color(*DARK)
    _mc(pdf, 6, _s(f"Notice version: {version}"))
    pdf.set_font(FONT, "", 10.5)
    pdf.set_text_color(*BODY)
    for i, n in enumerate(notices, 1):
        _mc(pdf, 5.6, _s(f"{i}. {n['title']}"))
    pdf.ln(2)
    pdf.set_font(FONT, "B", 10.5)
    pdf.set_text_color(*DARK)
    _mc(pdf, 6, _s("How each notice is acknowledged (shown under the notice, verbatim):"))
    pdf.set_font(FONT, "I", 9.5)
    pdf.set_text_color(*BODY)
    for n in notices:
        pdf.set_x(pdf.l_margin + 4)
        _mc(pdf, 5, _s(f"☐  {n['ack_statement']}"))
        pdf.ln(1)
    if ack_version_note:
        pdf.ln(1)
        pdf.set_font(FONT, "", 9.5)
        pdf.set_text_color(*GRAY)
        _mc(pdf, 5, _s(ack_version_note))
    for n in notices:
        pdf.add_page()
        _notice_text(pdf, n)
    pdf.add_page()
    _title_bar(pdf, "Reviewer sign-off")
    pdf.set_font(FONT, "", 10.5)
    pdf.set_text_color(*BODY)
    _mc(pdf, 5.6, _s(f"I have reviewed the three Important Notices above (version {version}) for consistency with Texas law, the applicable court order(s), and the platform's "
                     "information-sharing controls as described to me."))
    pdf.ln(6)
    for label in ("Reviewing attorney (print name)", "Texas Bar No.", "Firm", "Signature", "Date", "Approved as written  ☐      Approved with the attached changes  ☐      Not approved  ☐"):
        pdf.set_font(FONT, "B", 10)
        pdf.set_text_color(*PURPLE)
        pdf.cell(70, 9, _s(label))
        pdf.set_draw_color(*GRAY)
        pdf.set_line_width(0.3)
        if not label.startswith("Approved"):
            pdf.line(pdf.l_margin + 72, pdf.get_y() + 7, pdf.w - pdf.r_margin, pdf.get_y() + 7)
        pdf.ln(11)
    pdf.ln(4)
    pdf.set_font(FONT, "", 9.5)
    pdf.set_text_color(*GRAY)
    _mc(pdf, 5, _s("Comments or requested changes (attach additional pages as needed):"))
    for _ in range(6):
        pdf.ln(8)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
    return bytes(pdf.output())
