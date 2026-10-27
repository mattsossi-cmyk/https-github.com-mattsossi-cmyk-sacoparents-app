"""Public Foundation Statement examples (one child, "A."; no real names or case details).

Writes to /app/frontend/public/downloads/:
    sacoparents[align]-foundation-statement-example-father.pdf / .docx   father's version, supplement left to type in
    sacoparents[align]-foundation-statement-example-mother.pdf / .docx   mother's version: mostly agrees; differs on
                                                                        overnight pace, call frequency and school location
    sacoparents[align]-foundation-statement-father|mother-blank.pdf / .docx  a father's or mother's wording, all blank
Run:  python3 /app/scripts/build_foundation_examples.py
"""
from __future__ import annotations

import asyncio
import html

import docx

from build_foundation_merge_custom import (DocxWriter, Who, _bottom_border, brand_docx, build_docx, build_pdf, id_box,
                                           new_letter_doc, original_html, supplement_docx)
from build_foundation_statement_v2 import DOWNLOADS, lines

FATHER_SRC = "/app/scripts/assets/foundation_examples/father_original.docx"
KICKERS = {"sacoparents": "CHILD-FOCUSED FOUNDATION STATEMENT &middot; EXAMPLE",
           "align": "COMPARE &bull; UNDERSTAND &bull; ALIGN &middot; FOUNDATION STATEMENT &middot; EXAMPLE"}
PREFIX = {"sacoparents": "sacoparents-foundation-statement", "align": "sacoparentsalign-foundation-statement"}

# Mother's version: same layout as the father's, paragraph by paragraph (index -> new text).
MOTHER = {
    1: "Example · Mother's version · Prepared for Attorney or Mediator Review",
    3: "A mother's commitment to her son's well-being",
    6: ("Whatever brought our family to this point, my son deserves parents who put his needs ahead of their "
        "disagreements. This Foundation Statement reflects the goals, values, and priorities I believe will best support "
        "A.'s healthy development and long-term well-being, and the commitments I am making to give him a calm, steady "
        "start in life with both of his parents."),
    8: ("I want A. to grow up feeling safe, loved, and secure in both of his homes. I want him to know his father well "
        "and to love both of us freely, without ever feeling that he has to choose between us."),
    9: ("I want him to be surrounded by family on both sides, and to grow into a confident, kind, and resilient young "
        "man who knows that the adults in his life worked together for him, even when it was hard."),
    11: "Keep A.'s days steady and predictable, especially his feeding, nap, and bedtime routines, as his time with his father grows.",
    12: "Support a close bond between A. and his father, with time that increases step by step at a pace A. can handle.",
    13: "Choose a good school for him together when the time comes, ideally close to the home where he spends most school nights.",
    14: "Connect him with both of his extended families, who love him and want to know him.",
    15: "Stay closely involved with his doctors and caregivers, and share every health update with his father the same day.",
    16: "Help build savings for his future alongside his father.",
    17: "Give him the chance to try music, swimming, sports, and other activities as he grows, and follow what he enjoys.",
    18: ("Raise him with faith, kindness, and respect for others, and show him what a respectful partnership between "
         "parents looks like."),
    19: "Make every decision based on A.'s best interests rather than on past conflict with his father.",
    21: ("As a baby, A.'s greatest needs are stability, consistent care, and a secure attachment to both parents. From "
         "caring for him every day, I see that A. currently benefits from:"),
    22: "Regular, unhurried time with each parent so he can build trust.",
    23: "The same feeding, nap, and bedtime routine in both homes.",
    24: "Changes to his schedule made gradually, so he can adjust without losing sleep.",
    25: "Open, prompt communication between his parents about his health, development, and care.",
    26: "Calm, brief exchanges with no adult arguments in front of him.",
    29: "Long gaps between visits early on, which make each change between homes harder for a baby.",
    30: "Keeping his feeding and sleep routine the same across two homes as his time with his father increases.",
    31: ("A past injury that needed a doctor's care, which showed how important it is for both parents to share medical "
         "information right away."),
    32: ("These concerns should be addressed with a parenting plan that steps up A.'s time with his father gradually, "
         "including overnights when he is ready, with both homes following the same routine."),
    35: "Supporting A.'s time with his father and having him ready and calm for every exchange.",
    36: "Completing a co-parenting class and continuing to build my parenting skills.",
    37: "Sharing his feeding, sleep, and care schedule with his father every week, and updating it when it changes.",
    38: "Telling his father the same day about any illness, injury, or doctor's visit.",
    39: "Encouraging his relationship with his father's family and friends.",
    40: "Raising him with faith, kindness, and respect for others.",
    41: "Communicating respectfully with his father through a co-parenting app, and keeping A. out of adult conflict.",
    44: "Agree on a step-up schedule that adds time with his father, including overnights, at a pace that fits A.'s age.",
    45: "Keep the same feeding, nap, and bedtime routine in both homes.",
    46: "Set up scheduled video calls with his father twice a week, at times that fit his naps.",
    47: "Begin saving together for his future.",
    48: "Improve communication between his parents regarding his health, care, and development.",
    50: ("When A. looks back on this time, I want him to know that his mother and father both loved him and worked to give "
         "him a calm, secure start, even when we did not agree."),
    51: ("I want him to grow up with faith, kindness, and respect for others, and to carry what he saw in his parents, "
         "patience, commitment, and putting a child first, into his own family one day."),
}

# Blank versions in a father's or a mother's words: (heading, sentence starter, hint, writing lines).
ROLES = {
    "father": {"noun": "father", "other": "mother", "Title": "Father", "his": "his",
               "program": "a parenting program for fathers"},
    "mother": {"noun": "mother", "other": "father", "Title": "Mother", "his": "her",
               "program": "a co-parenting class"},
}


def blank_sections(r):
    return [
        ("Our Shared Purpose",
         f"My child deserves a {r['noun']} who is present, engaged, and guided by my child's best interests rather "
         "than by conflict.",
         f"In your own words: what this statement is for, and the kind of {r['noun']} you want to be.", 3),
        ("My Vision for My Child",
         f"I want my child to grow up knowing that I am their {r['noun']}, present for the everyday moments as well as "
         "the important ones.",
         "What you want your child to feel, know and become.", 4),
        ("My Parenting Priorities", "The following priorities will guide my parenting decisions:",
         "For example: consistent time together, being part of daily routines, school, family connections, health "
         "care, saving for the future, activities, faith and values.", 5),
        ("My Child's Current Needs", "Based on my observations, my child currently benefits from:",
         "For example: unhurried time with each parent, predictable routines, calm exchanges, open communication about "
         "health and care.", 4),
        ("Areas of Concern", "The greatest challenges currently affecting my child include:",
         "Write what you have seen, and how a parenting plan could help.", 4),
        ("Commitments I Am Making", "I commit to:",
         f"For example: showing up consistently, finishing {r['program']}, communicating respectfully with my child's "
         f"{r['other']}.", 5),
        ("Goals for the Next 12 Months", "Over the next year, I hope we can:",
         "For example: a consistent parenting schedule, a growing bond, time with extended family, better "
         "communication about health and care.", 4),
        ("My Child's Future",
         f"When my child looks back on this time, I want them to know that their {r['noun']} showed up and put them "
         "first.",
         "What you hope your child will carry with them.", 3),
    ]


def tagline(r):
    return f"A {r['noun']}'s commitment to {r['his']} child's well-being"


BLANK_NOTE = ("This Foundation Statement reflects the personal goals, values, and commitments of the parent named above. "
              "It is not itself a legal agreement or court order.")
BLANK_PRIVACY = ("Use your child's initials, not their full name. The sentence starters are there to help; change them "
                 "however you like, and leave anything blank you are not ready to answer.")
BLANK_KICKERS = {"sacoparents": "CHILD-FOCUSED FOUNDATION STATEMENT &middot; {ROLE}&rsquo;S VERSION",
                 "align": "COMPARE &bull; UNDERSTAND &bull; ALIGN &middot; FOUNDATION STATEMENT &middot; {ROLE}&rsquo;S VERSION"}


def mother_doc():
    d = docx.Document(FATHER_SRC)
    for i, text in MOTHER.items():
        p = d.paragraphs[i]
        p.runs[0].text = text
        for r in p.runs[1:]:
            r.text = ""
    return d


def blank_html(r) -> str:
    e = html.escape
    parts = [f"""<p class="kick">CHILD-FOCUSED FOUNDATION STATEMENT</p>
<p class="sub">{r['Title']}&rsquo;s version &middot; write in your own words</p>
<h1>Child-Focused Foundation Statement</h1>
<p class="tagline">{e(tagline(r))}</p>
<div class="idrow">{id_box("Parent name", "")}{id_box("Child (initials & age)", "")}{id_box("Date", "")}</div>
<p class="note">{e(BLANK_PRIVACY)}</p>"""]
    for title, starter, hint, n in blank_sections(r):
        parts.append(f'<div class="keep"><h2>{e(title)}</h2><p>{e(starter)}</p><p class="hint">{e(hint)}</p>'
                     f"{lines(n, title)}</div>")
    parts.append(f"""<div class="keep"><div class="sig"><div class="col"><div class="sigfill fx" data-k="t" data-tip="Statement signature"></div><div class="siglab">PARENT SIGNATURE</div></div>
<div class="col"><div class="sigfill fx" data-k="t" data-tip="Statement date"></div><div class="siglab">DATE</div></div></div>
<p class="note">{e(BLANK_NOTE)}</p></div>""")
    return "".join(parts)


def blank_doc(r):
    d = new_letter_doc()
    x = DocxWriter(d)
    x.para("CHILD-FOCUSED FOUNDATION STATEMENT", size=9, color="2E8C82", bold=True, after=40)
    p = x.para(f"{r['Title']}'s version · write in your own words", size=9, color="666666", after=300)
    _bottom_border(p, "3D2B6B", "6")
    x.para("Child-Focused Foundation Statement", font="Georgia", size=20, color="3D2B6B", bold=True, after=60)
    x.para(tagline(r), font="Georgia", size=11, color="2E8C82", italic=True, after=200)
    x.table(["PARENT NAME", "CHILD (INITIALS & AGE)", "DATE"], [["", "", ""]], label_first=False)
    x.hint(BLANK_PRIVACY)
    for title, starter, hint, n in blank_sections(r):
        x.heading(title)
        x.para(starter, after=80)
        x.hint(hint)
        x.write_lines(n)
    x.para("", after=300)
    x.table(["PARENT SIGNATURE", "DATE"], [["", ""]], label_first=False)
    x.para(BLANK_NOTE, size=8, italic=True, color="666666", before=200)
    return d


async def main():
    he = dict(child="A.", label="A.", parent="", grid="A.", young=True)
    for who_key, make, other in (("father", lambda: docx.Document(FATHER_SRC), "his mother"),
                                 ("mother", mother_doc, "his father")):
        w = Who(other=other, **he)
        for brand in ("sacoparents", "align"):
            out = f"{DOWNLOADS}/{PREFIX[brand]}-example-{who_key}"
            title = f"Child-Focused Foundation Statement - Example ({who_key.title()}'s version)"
            build_docx(make(), w, f"{out}.docx", brand, title)
            pages, fields = await build_pdf(original_html(make()), w, f"{out}.pdf", brand, KICKERS[brand], title)
            print(f"{out}: {pages} pages, {fields} typing boxes")

    for role, r in ROLES.items():
        w = Who(child="my child", label="", parent="", other=f"their {r['other']}", grid="My child", he="they",
                his="their", him="them")
        for brand in ("sacoparents", "align"):
            out = f"{DOWNLOADS}/{PREFIX[brand]}-{role}-blank"
            title = f"Child-Focused Foundation Statement - {r['Title']}'s version (blank)"
            d = blank_doc(r)
            supplement_docx(d, w)
            brand_docx(d, brand, title)
            d.save(f"{out}.docx")
            pages, fields = await build_pdf(blank_html(r), w, f"{out}.pdf", brand,
                                            BLANK_KICKERS[brand].format(ROLE=r["Title"].upper()), title)
            print(f"{out}: {pages} pages, {fields} typing boxes")


if __name__ == "__main__":
    asyncio.run(main())
