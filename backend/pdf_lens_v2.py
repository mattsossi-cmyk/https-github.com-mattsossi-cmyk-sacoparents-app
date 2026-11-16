"""Legal Lens Report PDF — navy/gold court layout (Parts 1 / 2 / 3). The safety section is screen-only and never rendered here."""
from datetime import datetime, timezone

from fpdf import FPDF

from pdf_common import FONT, _FONT_DIR, _new_pdf, _s

NAVY, BLUE, GOLD = (15, 45, 74), (30, 75, 117), (197, 155, 39)
TEXT, MUTED, BORDER, FILL, LINE = (30, 41, 59), (100, 116, 139), (203, 213, 225), (241, 245, 249), (226, 232, 240)
SERIF = "liberationserif"
LH = 4.4


def _pdf(view: dict) -> FPDF:
    pdf = _new_pdf()
    for style, f in (("", "Regular"), ("B", "Bold"), ("I", "Italic"), ("BI", "BoldItalic")):
        pdf.add_font(SERIF, style, str(_FONT_DIR / f"LiberationSerif-{f}.ttf"))
    r, final = view["report"], view["status"] in ("final", "submitted_to_court")
    case = (r.get("info") or {}).get("case_name") or ""
    when = f"Final, {(r.get('finalized_at') or '')[:10]}" if final else f"Draft, printed {datetime.now(timezone.utc).date().isoformat()}"
    pdf.footer_meta = f"Legal Lens Report{' · ' + case if case else ''} · Version {view['version']} · {when}"
    pdf.watermark_text = None if final else "DRAFT"
    return pdf


def _h1(pdf, text):
    pdf.set_font(SERIF, "B", 18)
    pdf.set_text_color(*NAVY)
    pdf.multi_cell(0, 8, _s(text))


def _h2(pdf, text):
    if pdf.get_y() > pdf.h - 45:
        pdf.add_page()
    pdf.ln(3)
    pdf.set_font(SERIF, "B", 13)
    pdf.set_text_color(*NAVY)
    pdf.multi_cell(0, 6.5, _s(text))
    pdf.set_draw_color(*LINE)
    pdf.line(pdf.l_margin, pdf.get_y() + 0.5, pdf.w - pdf.r_margin, pdf.get_y() + 0.5)
    pdf.ln(2.5)


def _h3(pdf, text):
    if pdf.get_y() > pdf.h - 35:
        pdf.add_page()
    pdf.ln(1)
    pdf.set_font(FONT, "B", 10)
    pdf.set_text_color(*NAVY)
    pdf.multi_cell(0, 5.5, _s(text))


def _p(pdf, text, muted=False, bold_lead: str | None = None, size=9):
    pdf.set_text_color(*(MUTED if muted else TEXT))
    if bold_lead:
        pdf.set_font(FONT, "B", size)
        pdf.write(LH, _s(bold_lead + " "))
    pdf.set_font(FONT, "", size)
    pdf.write(LH, _s(text))
    pdf.ln(LH + 1.2)


def _bullets(pdf, items, size=9):
    pdf.set_font(FONT, "", size)
    pdf.set_text_color(*TEXT)
    for it in items:
        pdf.set_x(pdf.l_margin + 3)
        pdf.cell(4, LH, _s("•"))
        pdf.multi_cell(pdf.epw - 7, LH, _s(it))
        pdf.ln(0.6)
    pdf.ln(1)


def _table(pdf, headers, rows, fracs, size=8.3, label_first=True):
    widths = [pdf.epw * f for f in fracs]

    def lines(txt, w, bold):
        pdf.set_font(FONT, "B" if bold else "", size)
        return len(pdf.multi_cell(w - 3, LH - 0.3, _s(txt or ""), dry_run=True, output="LINES"))

    def row(cells, header=False):
        h = max(lines(c, w, header or (label_first and i == 0)) for i, (c, w) in enumerate(zip(cells, widths))) * (LH - 0.3) + 3
        if pdf.get_y() + h > pdf.h - pdf.b_margin:
            pdf.add_page()
            if not header and headers:
                row(headers, header=True)
        x0, y0 = pdf.l_margin, pdf.get_y()
        x = x0
        for i, (c, w) in enumerate(zip(cells, widths)):
            bold = header or (label_first and i == 0)
            pdf.set_draw_color(*BORDER)
            if header:
                pdf.set_fill_color(*FILL)
            pdf.rect(x, y0, w, h, style="DF" if header else "D")
            pdf.set_xy(x + 1.5, y0 + 1.5)
            pdf.set_font(FONT, "B" if bold else "", size)
            pdf.set_text_color(*(NAVY if bold else TEXT))
            pdf.multi_cell(w - 3, LH - 0.3, _s(c or ""), align="L")
            x += w
        pdf.set_xy(x0, y0 + h)

    if headers:
        row(headers, header=True)
    for cells in rows:
        row(cells)
    pdf.ln(2.5)


def _head(pdf, badge: str):
    y = pdf.get_y()
    pdf.set_fill_color(*NAVY)
    pdf.rect(pdf.l_margin, y, 11, 11, style="F", round_corners=True, corner_radius=2)
    pdf.set_fill_color(*GOLD)
    pdf.ellipse(pdf.l_margin + 2.4, y + 2.6, 2.4, 2.4, style="F")
    pdf.ellipse(pdf.l_margin + 6.2, y + 2.6, 2.4, 2.4, style="F")
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(pdf.l_margin + 2.4, y + 6.4, 6.2, 2.6, style="F", round_corners=True, corner_radius=1.2)
    pdf.set_xy(pdf.l_margin + 14, y)
    pdf.set_font(SERIF, "B", 14)
    pdf.set_text_color(*NAVY)
    pdf.cell(90, 6.5, _s("SA CoParents Align"), new_x="LEFT", new_y="NEXT")
    pdf.set_font(FONT, "B", 6.5)
    pdf.set_text_color(*GOLD)
    pdf.set_char_spacing(0.9)
    pdf.cell(90, 4, _s("LEGAL LENS REPORT"))
    pdf.set_char_spacing(0)
    bw = 42
    bx = pdf.w - pdf.r_margin - bw
    pdf.set_fill_color(*NAVY)
    pdf.rect(bx, y + 0.5, bw, 6, style="F", round_corners=True, corner_radius=1)
    pdf.set_xy(bx, y + 0.5)
    pdf.set_font(FONT, "B", 6.8)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(bw, 6, _s("LEGAL LENS REPORT"), align="C")
    pdf.set_xy(bx - 40, y + 7)
    pdf.set_font(FONT, "", 7.5)
    pdf.set_text_color(*MUTED)
    pdf.cell(bw + 40, 4, _s(badge), align="R")
    pdf.set_draw_color(*NAVY)
    pdf.set_line_width(0.6)
    pdf.line(pdf.l_margin, y + 14, pdf.w - pdf.r_margin, y + 14)
    pdf.set_line_width(0.2)
    pdf.set_y(y + 18)


def _fmt(iso) -> str:
    if not iso:
        return ""
    try:
        return datetime.fromisoformat(str(iso)[:10]).strftime("%b %-d, %Y")
    except ValueError:
        return str(iso)[:10]


def _or(v, ph="Not filled in"):
    return v if v else f"[{ph}]"


def _info_rows(view) -> list:
    r, i = view["report"], view["report"].get("info") or {}
    court = ", ".join(x for x in (i.get("court"), f"{i['county']} County" if i.get("county") else "", "Texas") if x) + (f", Cause No. {i['cause_number']}" if i.get("cause_number") else "")
    pro = ", ".join(x for x in (i.get("professional_name"), i.get("credentials"), f"License {i['license_number']}" if i.get("license_number") else "") if x)
    period = f"{_fmt(i.get('period_from'))} to {_fmt(i.get('period_to'))}" if (i.get("period_from") or i.get("period_to")) else ""
    release = "Court and attorneys of record, as the appointment allows" + ("; both parents (the safety section is never released to parents)" if i.get("release_to_parents") else "")
    return [["Case name", _or(i.get("case_name"))], ["Court and cause number", _or(court if (i.get("court") or i.get("cause_number")) else "")], ["Parents", f"Parent A: {_or(i.get('parent_a_name'))} · Parent B: {_or(i.get('parent_b_name'))}"],
            ["Children", _or(i.get("children"), "Initials and ages only")], ["Appointed professional", _or(pro)], ["Role", _or(view["roleNames"].get(i.get("role"), i.get("role")))], ["Appointment", _or(i.get("appointment"))],
            ["Scope of appointment", _or(i.get("scope"))], ["Period covered", _or(period)], ["Report version", view["versionText"]], ["Release to", release]]


def _part1_cell(entries, summary) -> str:
    out = [summary] if summary else []
    for e in entries or []:
        a = e.get("answer") if e.get("answer") is not None else ("Not included" if e.get("missing") == "not_included" else "No answer given")
        out.append(f"{e.get('question', '')} — {a}")
    return "\n".join(out) or "No questions on this topic."


def _src_cell(entries) -> str:
    seen = []
    for e in entries or []:
        s = e.get("source")
        if s:
            t = s["label"] + (f", {_fmt(s['date'])}" if s.get("date") else "")
            if t not in seen:
                seen.append(t)
    return "\n".join(seen) or "—"


def _part1(pdf, view):
    r = view["report"]
    _h2(pdf, "Part 1: Parental Statements — What Each Parent Says")
    _p(pdf, view["text"]["part1_a"])
    _p(pdf, view["text"]["part1_b"])
    for role in ("a", "b"):
        _h3(pdf, f"{(r.get('info') or {}).get(f'parent_{role}_name') or 'Parent ' + role.upper()} ({'Parent ' + role.upper()}) — statements")
        p1, summ = (r.get("part1") or {}).get(role, {}), (r.get("part1_summary") or {}).get(role, {})
        _table(pdf, ["Topic", f"What Parent {role.upper()} reports", "Source"], [[t["label"], _part1_cell(p1.get(t["key"]), summ.get(t["key"])), _src_cell(p1.get(t["key"]))] for t in view["topics"]], [0.24, 0.54, 0.22])
    _p(pdf, view["text"]["part1_note"], muted=True, size=8.3)


def _part2(pdf, view):
    r, cat = view["report"], view["categoryLabels"]
    _h2(pdf, "Part 2: Assessment Comparison — Where Parents Align and Differ")
    _p(pdf, view["text"]["part2_a"])
    _p(pdf, view["text"]["part2_b"])
    _h3(pdf, "Categories")
    _table(pdf, ["Category", "Use it when", "Example"], [[cat.get(c[0], c[0]), c[1], c[2]] for c in view["categoryHelp"]], [0.22, 0.38, 0.40])
    _h3(pdf, "Comparison by topic")
    rows = []
    for t in view["topics"]:
        row = (r.get("part2") or {}).get(t["key"]) or {}
        c = cat.get(row.get("category"), "")
        if row.get("override_reason"):
            c += f"\nChanged from \"{cat.get(row.get('category_auto'), '')}\": {row['override_reason']}"
        differ = row.get("differ") or ""
        if row.get("one_parent"):
            differ += ("\n" if differ else "") + "Not a disagreement — " + row["one_parent"]
        rows.append([t["label"], c, row.get("align") or "—", differ or "None reported.", row.get("sources") or "—"])
    _table(pdf, ["Topic", "Category", "Where they align", "Where they differ", "Sources"], rows, [0.17, 0.15, 0.24, 0.28, 0.16])


def _part3(pdf, view):
    p3 = view["report"].get("part3") or {}
    _h2(pdf, "Part 3: Professional Findings — What the Professional Concludes")
    _p(pdf, view["text"]["part3"])
    _h3(pdf, "Methods")
    pdf.set_font(FONT, "", 9)
    for k, lbl in view["part3Methods"]:
        pdf.set_x(pdf.l_margin + 3)
        pdf.cell(4, LH, _s("•"))
        pdf.set_font(FONT, "B", 9)
        pdf.set_text_color(*TEXT)
        pdf.write(LH, _s(lbl + ": "))
        pdf.set_font(FONT, "", 9)
        pdf.write(LH, _s(_or(p3.get(k), "Not completed")))
        pdf.ln(LH + 0.6)
    for k, lbl in view["part3Sections"]:
        _h3(pdf, lbl)
        _p(pdf, _or(p3.get(k), "Not completed"))


def _closing(pdf, view):
    r, i, att = view["report"], view["report"].get("info") or {}, view["report"].get("attestation")
    _h2(pdf, "Limitations and attestation")
    _p(pdf, view["text"]["limitations"], bold_lead="Limitations.")
    _p(pdf, view["text"]["closing"], bold_lead="Closing statement.")
    _p(pdf, view["text"]["attestation"], bold_lead="Professional's attestation.")
    rows = [["Signature", f"Signed electronically by {att['name']}" if att else ""], ["Name and credentials", ", ".join(x for x in ((att or {}).get("name"), i.get("credentials")) if x) if att else ""],
            ["License number", i.get("license_number", "") if att else ""], ["Date", _fmt((att or {}).get("at")) if att else ""]]
    _table(pdf, None, rows, [0.3, 0.7])
    pdf.set_font(FONT, "", 8)
    pdf.set_text_color(*MUTED)
    pdf.cell(pdf.epw / 2, 5, _s("© 2026 SA CoParents Align"))
    pdf.cell(pdf.epw / 2, 5, _s("Legal Lens Report"), align="R")


def build_legal_report_pdf(view: dict) -> bytes:
    pdf = _pdf(view)
    r, i, final = view["report"], view["report"].get("info") or {}, view["status"] in ("final", "submitted_to_court")
    _head(pdf, view["versionText"])
    _h1(pdf, "SA CoParents Align — Legal Lens Report")
    byline = " · ".join(x for x in (_fmt(r.get("finalized_at")) if final else _fmt(datetime.now(timezone.utc).isoformat()), i.get("case_name"), f"Version {view['version']}") if x)
    _p(pdf, byline, muted=True, size=8.5)
    _p(pdf, view["text"]["intro"])
    _h2(pdf, "How to read this report")
    _p(pdf, view["text"]["how_to_read"])
    _table(pdf, ["Part", "What it contains", "Who writes it", "Is it a finding?"], view["text"]["how_rows"], [0.2, 0.32, 0.28, 0.2])
    _p(pdf, view["text"]["notice"], bold_lead="Important notice.")
    _h2(pdf, "Report information")
    _table(pdf, ["Field", "Entry"], _info_rows(view), [0.3, 0.7])
    _h2(pdf, "Sources and completion")
    _p(pdf, view["text"]["sources"])
    src = [[s["label"], f"{s['a']['status']}{', ' + _fmt(s['a']['date']) if s['a'].get('date') else ''}", f"{s['b']['status']}{', ' + _fmt(s['b']['date']) if s['b'].get('date') else ''}", s["note"]] for s in r.get("sources") or []]
    p3 = r.get("part3") or {}
    src += [["Professional interviews", _or(p3.get("interviews"), "See Part 3"), "", "Recorded by the professional in Part 3"], ["Other records reviewed", _or(p3.get("records_reviewed"), "See Part 3"), "", "Listed by the professional in Part 3"]]
    _table(pdf, ["Source", "Parent A", "Parent B", "Notes"], src, [0.27, 0.2, 0.2, 0.33])
    _p(pdf, "", bold_lead="Never included:")
    _bullets(pdf, view["text"]["never_included"])
    _part1(pdf, view)
    _part2(pdf, view)
    _part3(pdf, view)
    _closing(pdf, view)
    return bytes(pdf.output())
