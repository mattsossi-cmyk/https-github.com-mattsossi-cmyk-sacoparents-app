"""PDFs for the Foundation Statement (the parent's own "Download") and the final, locked Co-Parenting Agreement.
Built with reportlab on US Letter; long answers wrap, so nothing is cut off. Nothing is stored.
"""
from __future__ import annotations

import io
import json
import os
import re
from datetime import datetime
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import agreement_logic as logic
from pdf_base import stamp_copyright_on_pdf

NAVY = colors.HexColor("#0f2d4a")
GOLD = colors.HexColor("#c59b27")
MUTED = colors.HexColor("#64748b")
LAYOUT_PATH = os.path.join(os.path.dirname(__file__), "foundation_statement_layout.json")
with open(LAYOUT_PATH, encoding="utf-8") as fh:
    LAYOUT: Dict[str, List[Dict[str, Any]]] = json.load(fh)

S = {
    "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=NAVY, spaceAfter=4),
    "meta": ParagraphStyle("meta", fontName="Helvetica", fontSize=9, leading=12, textColor=MUTED),
    "note": ParagraphStyle("note", fontName="Helvetica", fontSize=9, leading=12, textColor=NAVY, backColor=colors.HexColor("#eff6ff"),
                           borderPadding=6, spaceBefore=6, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=12, spaceAfter=4),
    "sub": ParagraphStyle("sub", fontName="Helvetica-Bold", fontSize=9.5, leading=12, textColor=GOLD, spaceBefore=6, spaceAfter=2),
    "label": ParagraphStyle("label", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=NAVY, spaceBefore=4),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=13.5, alignment=TA_LEFT),
    "muted": ParagraphStyle("muted", fontName="Helvetica-Oblique", fontSize=9, leading=12, textColor=MUTED),
    "notice": ParagraphStyle("notice", fontName="Helvetica", fontSize=9, leading=12, textColor=NAVY, leftIndent=8),
    "safety": ParagraphStyle("safety", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=colors.HexColor("#991b1b"),
                             backColor=colors.HexColor("#fef2f2"), borderPadding=5, spaceBefore=6, spaceAfter=10),
}

# Shown under the legal notice on every Co-Parenting Agreement (and on the agreement page).
AGREEMENT_NOTICES = [
    "Both parents review and approve any proposed agreement. Differences are not treated as agreements.",
    "Only the proposals for both homes are compared. The rest of each Foundation Statement stays private.",
    "SA CoParents gives general information, not legal advice.",
]
SAFETY_LINE = ("If you or your children are in danger, call 911. National Domestic Violence Hotline: 1-800-799-7233, "
               "or text START to 88788. If you are struggling, call or text 988.")


def _p(text: Any, style: str) -> Paragraph:
    return Paragraph(escape(str(text)).replace("\n", "<br/>"), S[style])


def _when(iso: str) -> str:
    try:
        d = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return str(iso)
    return d.strftime("%B %d, %Y at %H:%M UTC").replace(" 0", " ")


def _build(story: List[Any], footer: str) -> bytes:
    buf = io.BytesIO()

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.6 * inch, 0.45 * inch, footer)
        canvas.drawRightString(letter[0] - 0.6 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.6 * inch, bottomMargin=0.75 * inch, title=footer, author="SA CoParents")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return stamp_copyright_on_pdf(buf.getvalue())


# ---------------------------------------------------------------- Foundation Statement ("Download")

def _child_names(data: Dict[str, Any]) -> Dict[str, str]:
    out = {}
    for i in range(1, logic.MAX_CHILDREN + 1):
        init = str(data.get(f"child{i}_init") or "").strip()
        if init:
            age = str(data.get(f"child{i}_age") or "").strip()
            out[str(i)] = f"{init} ({age})" if age else init
    return out


def statement_pdf(role: str, data: Dict[str, Any]) -> bytes:
    title = f"{logic.ROLE_LABEL[role]}'s Foundation Statement"
    kids = _child_names(data)
    story: List[Any] = [_p(title, "title"), _p("SA CoParents \u2022 Child-Focused Foundation Statement", "meta"),
                        _p("Private to you: your co-parent can't see this statement. It is not a legal agreement or court order.", "note")]
    for sec in LAYOUT[role]:
        rows: List[Any] = []
        pending_sub = None
        for f in sec["fields"]:
            if "sub" in f:
                pending_sub = f["sub"]
                continue
            v = data.get(f["name"])
            if re.fullmatch(r"child\d_(init|age)", f["name"]):
                continue
            m = re.match(r"(?:needs|ptg|dev)_c(\d)_", f["name"])
            if m and m.group(1) not in kids:
                continue
            if f["type"] == "check":
                if v is not True:
                    continue
                block = [_p("\u2022 " + f["label"], "body")]
            elif f["type"] == "radio":
                if not v:
                    continue
                block = [_p(f["label"], "label"), _p(f["options"].get(str(v), v), "body")]
            else:
                if str(v or "").strip() == "":
                    continue
                label = re.sub(r"^Child (\d)", lambda x: kids.get(x.group(1), x.group(0)), f["label"])
                value = f"{str(v).strip()} {f.get('unit') or ''}".strip() if f.get("unit") else str(v).strip()
                block = [_p(label, "label"), _p(value, "body")]
            if pending_sub:
                block.insert(0, _p(pending_sub, "sub"))
                pending_sub = None
            rows.append(block)
        if kids and sec is LAYOUT[role][0]:
            rows.insert(0, [_p("Children", "label"), _p(", ".join(kids.values()), "body")])
        if rows:
            story.append(KeepTogether([_p(sec["title"], "h2")] + rows[0]))
            story += [KeepTogether(b) for b in rows[1:]]
    story.append(_p("Signature", "h2"))
    if logic.is_signed(data):
        story.append(_p(f"Signed electronically by {data['sig_typed']} on {_when(data['signed_at'])}.", "body"))
    else:
        story.append(_p("Not signed yet.", "muted"))
    return _build(story, title)


# ---------------------------------------------------------------- Co-Parenting Agreement (final, locked)

def agreement_pdf(state: Dict[str, Any]) -> bytes:
    """The signed agreement exactly as signed, then every signed amendment, then today's count of open topics."""
    title = "Co-Parenting Agreement"
    o = state["original"]
    story: List[Any] = [
        _p(title, "title"),
        _p(f"SA CoParents \u2022 Version ID {o['versionId']} \u2022 Signed by both parents on {_when(o['effectiveAt'])}", "meta"),
        _p("This agreement records what both parents have agreed. It is not a court order, and it is not a legally binding "
           "agreement on its own. If it conflicts with your court order, the court order applies. It may need court approval "
           "to be enforceable, so we suggest a review by a family law attorney or mediator before you file it.", "note"),
        *[_p("\u2022 " + n, "notice") for n in AGREEMENT_NOTICES],
        _p(SAFETY_LINE, "safety"),
    ]
    story += _clauses(o["lines"]) + _signatures(o)
    for a in state.get("amendments") or []:
        story += [Spacer(1, 10), _p(f"Amendment {a['number']}", "title"),
                  _p(f"Adds to agreement version ID {a['linkedTo']} \u2022 Amendment version ID {a['versionId']} \u2022 "
                     f"Signed by both parents on {_when(a['signedAt'])}", "meta"),
                  _p("This amendment only adds the clauses below. The original agreement is unchanged.", "muted")]
        story += _clauses(a["lines"]) + _signatures(a)
    # Each signed document already carries its own count note; only close with a line once nothing is left open.
    if state.get("amendments") and not logic.open_topics(state):
        story.append(_p("Every topic is now part of the signed agreement.", "body"))
    story += _history(state)
    last = (state["amendments"][-1] if state.get("amendments") else o)["versionId"]
    return _build(story, f"{title} \u2022 version ID {last}")


def _clauses(lines: List[List[str]]) -> List[Any]:
    out: List[Any] = []
    for kind, label, text in lines:
        if kind == "section":
            out.append(_p(label, "h2"))
        elif kind == "sub":
            out.append(_p(label, "sub"))
        elif kind == "note":
            out.append(_p(text, "note"))
        elif label:
            out.append(KeepTogether([_p(label, "label"), _p(text, "body")]))
        else:
            out.append(_p("\u2022 " + text, "body"))
    return out


def _note_lines(n: int = 3) -> Table:
    t = Table([[""]] * n, colWidths=[7.3 * inch], rowHeights=[18] * n)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.5, colors.HexColor("#94a3b8"))]))
    return t


def mediator_handout_pdf(state: Dict[str, Any], find_url: str) -> bytes:
    """One page to take to a mediator: the set-aside topics and their open questions. No parent's answers or names."""
    o = state.get("original")
    ref = f"signed agreement version ID {o['versionId']}" if o else f"draft version {state['version']}"
    story: List[Any] = [
        _p("Topics for our mediator", "title"),
        _p(f"SA CoParents Co-Parenting Agreement \u2022 {ref} \u2022 Printed {datetime.now().strftime('%B %d, %Y').replace(' 0', ' ')}", "meta"),
        _p("Both parents set these topics aside to work out with a mediator. This page lists the questions still to decide. "
           "It does not include either parent's answers or Foundation Statement.", "note"),
    ]
    for i, t in enumerate(logic.handout_topics(state), 1):
        block = [_p(f"{i}. {t['title']}", "h2")] + [_p("\u2022 " + q, "body") for q in t["questions"]]
        story.append(KeepTogether(block + [_p("Notes", "label"), _note_lines()]))
    story += [
        _p("Find a mediator", "h2"),
        _p(f"Find a Professional: {find_url}", "body"),
        _p("Support", "h2"),
        _p("In an emergency, call 911. National Domestic Violence Hotline: 1-800-799-7233 (or text START to 88788). "
           "988 Suicide & Crisis Lifeline: call or text 988.", "body"),
    ]
    return _build(story, "Topics for our mediator")


def _history(state: Dict[str, Any]) -> List[Any]:
    rows = [["Date", "What was signed", "Version ID", "Still being worked out"]]
    for e in logic.history(state):
        n = len(e["topics"])
        what = (f"Co-Parenting Agreement, signed by both parents ({n} topic{'s' if n != 1 else ''})" if e["kind"] == "agreement"
                else f"Amendment {e['number']}, signed by both parents: adds {', '.join(e['topics'])}")
        left = e["openAfter"]
        rows.append([_when(e["at"]), _p(what, "body"), e["versionId"], f"{left} topic{'s' if left != 1 else ''}" if left else "None"])
    table = Table(rows, colWidths=[1.3 * inch, 3.0 * inch, 1.3 * inch, 1.2 * inch])
    table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9), ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY), ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY),
        ("GRID", (0, 1), (-1, -1), 0.4, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return [Spacer(1, 10), KeepTogether([_p("Agreement history", "h2"), table])]


def _signatures(rec: Dict[str, Any]) -> List[Any]:
    rows = [["Parent", "Typed name", "Signed", "Version ID"]]
    for r in logic.ROLES:
        sig = rec["signatures"].get(r) or {}
        rows.append([logic.ROLE_LABEL[r], sig.get("name", ""), _when(sig.get("at", "")), rec["versionId"]])
    table = Table(rows, colWidths=[0.9 * inch, 2.2 * inch, 2.3 * inch, 1.4 * inch])
    table.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9), ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY), ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY),
        ("GRID", (0, 1), (-1, -1), 0.4, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return [_p("Signatures", "h2"), table, Spacer(1, 6),
            _p(f"Each parent ticked \"I have read and agree to version ID {rec['versionId']}\" and typed their full name.", "muted"),
            _p("Fingerprint (SHA-256)", "label"), _p(rec["hash"], "body")]
