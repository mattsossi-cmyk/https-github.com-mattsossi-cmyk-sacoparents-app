"""Support export of one verified parent's safety answers as a PDF (never part of "Download my data").

Includes what the parent gave: branching safety-check answers, their "anything else" note and safe-contact details,
and answers to any earlier saved safety assessment. Reviewer notes, tiers and flags are internal and left out.
"""
from io import BytesIO
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from safety_assessment_routes import SECTION_1_QUESTIONS, SECTION_2_QUESTIONS
from safety_branching import display

LEGACY_LABELS = {q["id"]: q["text"] for q in SECTION_1_QUESTIONS + SECTION_2_QUESTIONS}


def _p(text: str, style) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def build_safety_export_pdf(user: Dict[str, Any], reviews: List[Dict[str, Any]], assessments: List[Dict[str, Any]],
                            generated_at: str) -> bytes:
    ss = getSampleStyleSheet()
    body, h1, h2 = ss["BodyText"], ss["Title"], ss["Heading2"]
    out = [_p("Your SA CoParents safety answers", h1),
           _p(f"For {user.get('name') or 'Parent'} ({user.get('email')}). Prepared by SA CoParents support on {generated_at[:10]}.", body),
           _p("This copy holds the safety answers saved on your account. Answers from checks that didn't need a follow-up "
              "were never saved, so they can't appear here. Keep this somewhere only you can see.", body), Spacer(1, 10)]
    if not reviews and not assessments:
        out.append(_p("No safety answers are saved on this account.", body))
    for r in reviews:
        out += [_p(f"Safety check, {str(r.get('created_at'))[:10]}", h2)]
        out += [_p(f"{it['question']} — {it['answer']}", body) for it in display(r.get("answers") or {})]
        if r.get("note"):
            out.append(_p(f"Anything else you wanted the professional to know: {r['note']}", body))
        c = r.get("contact") or {}
        bits = [c.get("channel"), c.get("best_times") and f"best times: {c['best_times']}",
                {True: "voicemail is OK", False: "no voicemail"}.get(c.get("voicemail"))]
        if any(bits):
            out.append(_p("How to contact you safely: " + ", ".join(b for b in bits if b), body))
        out.append(Spacer(1, 8))
    for a in assessments:
        out.append(_p(f"Earlier safety assessment, {str(a.get('created_at'))[:10]}", h2))
        for sec in ("section_1", "section_2"):
            for qid, v in (a.get(sec) or {}).items():
                out.append(_p(f"{LEGACY_LABELS.get(qid, qid)} — {v}", body))
        out.append(Spacer(1, 8))
    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=letter, title="Your SA CoParents safety answers").build(out)
    return buf.getvalue()
