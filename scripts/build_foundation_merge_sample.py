"""Sample: two parents' Edition 2 Foundation Statements merged (made-up family, initials only).

Run:     python3 /app/scripts/build_foundation_merge_sample.py
Output:  /app/frontend/public/downloads/sacoparents-foundation-statement-v2-merged-sample.pdf

Parent columns come straight from foundation_v2_sample.py (the same answers as the two sample PDFs). The merged
column follows the agreement's rule: only what both parents said becomes shared; anything different is marked
"Discuss" and stays "To be decided".
"""
from __future__ import annotations

import asyncio
import os
from html import escape

from playwright.async_api import async_playwright

from build_foundation_statement_v2 import BRANDS, CSS, DOWNLOADS, footer, header
from foundation_v2_sample import PARENT2_VALUES as P2
from foundation_v2_sample import SAMPLE_VALUES as P1

OUT = f"{DOWNLOADS}/sacoparents-foundation-statement-v2-merged-sample.pdf"
BRAND = BRANDS["sacoparents"]

EXTRA_CSS = """
.how { background: #F5F1FB; border: 1px solid #E2DDEE; border-radius: 2mm; padding: 3mm 4mm; margin: 0 0 4mm; font-size: 8.8pt; }
.how p { margin: 0 0 1.5mm; }
.chip { display: inline-block; border-radius: 10mm; padding: .3mm 2.2mm; font-size: 7.2pt; font-weight: bold; letter-spacing: .03em;
        white-space: nowrap; margin-right: 1mm; }
.shared { background: #E3F4E8; color: #1E6B35; border: 1px solid #9FD3AE; }
.discuss { background: #FFF1D6; color: #8A5300; border: 1px solid #EBC27A; }
.noticed { background: #E6EEFB; color: #24457E; border: 1px solid #A9C0EA; }
table.m { width: 100%; border-collapse: collapse; margin: 1.5mm 0 3.5mm; font-size: 8.2pt; table-layout: fixed; }
table.m thead { display: table-header-group; }
table.m th { background: #3D1A78; color: #fff; text-align: left; padding: 1.4mm 2mm; vertical-align: top; }
table.m td { border: 1px solid #D6CFE8; padding: 1.4mm 2mm; vertical-align: top; }
table.m td.topic { background: #F5F1FB; font-weight: bold; }
table.m td.res { background: #FCFBF7; }
table.m tr { break-inside: avoid; }
.both { columns: 2; column-gap: 8mm; font-size: 8.6pt; margin: 1mm 0 3mm; }
.both li { break-inside: avoid; margin: 0 0 1mm; }
ul.plain { list-style: none; padding: 0; margin: 0; }
ol.todo { margin: 1mm 0 3mm; padding-left: 6mm; }
ol.todo li { margin: 0 0 1.6mm; break-inside: avoid; }
.who { font-weight: bold; color: #3D1A78; }
"""

SHARED = '<span class="chip shared">&#10003; Shared</span>'
DISCUSS = '<span class="chip discuss">? Discuss</span>'
NOTICED = '<span class="chip noticed">Noticed</span>'


def e(s: str) -> str:
    return escape(s or "-")


def table(headers, widths, rows) -> str:
    cols = "".join(f'<col style="width:{w}%">' for w in widths)
    head = "".join(f"<th>{h}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f'<td class="{c}">{v}</td>' for c, v in row) + "</tr>" for row in rows)
    return f'<table class="m"><colgroup>{cols}</colgroup><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def row(topic, key, result) -> list:
    return [("topic", topic), ("", e(P1.get(key))), ("", e(P2.get(key))), ("res", result)]


EMOTIONAL = {
    "A": [
        ("How they are doing (1-5)", "How they are doing (1–5) - Child A", f"{SHARED} 3: doing okay"),
        ("What we have noticed", "What I have noticed - Child A",
         f"{NOTICED} Both see worry around exchanges and trouble sleeping."),
        ("What helps her feel secure", "What helps them feel secure - Child A",
         f"{SHARED} The same routine in both homes, advance notice of changes, her rabbit travels with her."),
    ],
    "B": [
        ("How they are doing (1-5)", "How they are doing (1–5) - Child B", f"{SHARED} 2: having a hard time"),
        ("What we have noticed", "What I have noticed - Child B",
         f"{NOTICED} Both see him withdrawing and his grades dropping."),
        ("What helps him feel secure", "What helps them feel secure - Child B",
         f"{SHARED} One-on-one time, being outdoors, sports, being trusted with small decisions."),
    ],
}

THERAPY = {
    "A": [
        ("School counselor plan", "School counselor plan - Child A", f"{SHARED} As-needed check-ins."),
        ("Who can ask for a visit", "Who can ask for a counselor visit - Child A", f"{SHARED} E., her teacher or either parent."),
        ("Therapy plan", "Therapy plan - Child A", f"{SHARED} Start now."),
        ("Type and how often", "Type of therapy and how often - Child A",
         f"{SHARED} Individual therapy.<br>{DISCUSS} Weekly, or every other week?"),
        ("Current provider", "Current counselor or therapist - Child A", f"{SHARED} E.'s school counselor."),
    ],
    "B": [
        ("School counselor plan", "School counselor plan - Child B", f"{SHARED} Regular check-ins every two weeks."),
        ("Who can ask for a visit", "Who can ask for a counselor visit - Child B", f"{SHARED} N. or either parent."),
        ("Therapy plan", "Therapy plan - Child B", f"{SHARED} Start if the school counselor recommends it."),
        ("Type and how often", "Type of therapy and how often - Child B",
         f"{SHARED} Individual therapy; how often is decided with the therapist."),
        ("Current provider", "Current counselor or therapist - Child B", f"{SHARED} N.'s school counselor."),
    ],
}

GOALS = {
    "A": [("1 year (Oct 2027), age 10", "Feels settled in both homes, sleeps through the night, reads at grade level",
           "Emotional health, learning at school, close relationships with both parents"),
          ("2 years (Oct 2028), age 11", "Has close friendships and keeps up an activity she loves", "Friendships, talents"),
          ("5 years (Oct 2031), age 14", "Starts high school confident and close to both parents",
           "Independence, close relationships with both parents")],
    "B": [("1 year (Oct 2027), age 14", "Passes algebra and has an adult he trusts to talk to",
           "Learning at school, emotional health"),
          ("2 years (Oct 2028), age 15", "Plays high school baseball and keeps his grades up", "Talents, learning at school"),
          ("5 years (Oct 2031), age 18", "Graduates with a plan for college or a trade he chose",
           "Independence, learning at school")],
}
WHEN_KEYS = ("1 year", "2 years", "5 years")

PHONES = {
    "A": [
        ("Phone now", "Phone now - Child A", f"{SHARED} No phone; uses a parent's phone to call the other parent."),
        ("Own smartphone", "Own smartphone - Child A", f"{SHARED} Not before age 12."),
        ("Social media", "Social media - Child A", f"{DISCUSS} Not before 16, or at 14?"),
        ("School-day screen time", "School-day screen time (not homework) - Child A", f"{SHARED} Under 1 hour."),
        ("Devices put away", "Devices put away - Child A", f"{SHARED} Overnight (charged outside the bedroom), meals, homework."),
        ("Contact with the other parent", "Contact with the other parent - Child A",
         f"{SHARED} A scheduled call every day.<br>{DISCUSS} 7:00 pm video call, or bedtime phone call?"),
    ],
    "B": [
        ("Phone now", "Phone now - Child B", f"{SHARED} Keeps his smartphone.<br>{DISCUSS} Which parental controls?"),
        ("Own smartphone", "Own smartphone - Child B", f"{SHARED} Keeps his phone, under the shared rules."),
        ("Social media", "Social media - Child B", f"{SHARED} At 15. Both parents know every account."),
        ("School-day screen time", "School-day screen time (not homework) - Child B", f"{DISCUSS} 1-2 hours, or 2-3 hours?"),
        ("Devices put away", "Devices put away - Child B", f"{SHARED} Overnight (charged outside the bedroom), homework."),
        ("Contact with the other parent", "Contact with the other parent - Child B", f"{SHARED} Calls and texts whenever he wants."),
    ],
}

TODO = [
    ("E.'s therapy", "weekly (Parent 1) or every other week (Parent 2)."),
    ("N.'s math tutoring", "costs split 60% / 40% (Parent 1) or 50 / 50 (Parent 2)."),
    ("E.'s social media", "not before 16 (Parent 1) or at 14 (Parent 2)."),
    ("N.'s school-day screen time", "1-2 hours (Parent 1) or 2-3 hours (Parent 2)."),
    ("E.'s daily call", "a 7:00 pm video call (Parent 1) or a bedtime phone call (Parent 2)."),
    ("Parental controls", "neither statement says which controls to use on N.'s phone."),
    ("Differences in parenting styles", "raised as a concern by Parent 1 only."),
]


def activities_rows():
    rows = []
    for r in range(1, 6):
        child, act = P1[f"Child row {r}"], P1[f"Activity row {r}"]
        p1 = f"{P1[f'Status row {r}']}; {P1[f'Transportation row {r}']}; costs {P1[f'Costs row {r}']}"
        p2 = f"{P2[f'Status row {r}']}; {P2[f'Transportation row {r}']}; costs {P2[f'Costs row {r}']}"
        if p1 == p2:
            res = f"{SHARED} {e(p1)}."
        else:
            res = f"{SHARED} {e(P1[f'Status row {r}'])}; {e(P1[f'Transportation row {r}'])}.<br>{DISCUSS} Cost split."
        rows.append([("topic", f"{e(child)} {e(act)}"), ("", e(p1)), ("", e(p2)), ("res", res)])
    return rows


def body() -> str:
    parts = [f"""
<h1><span class="accent">Merged</span> Foundation Statements</h1>
<p class="tagline">Two parents&rsquo; statements side by side, and what they share</p>
<p class="ribbon"><span>SAMPLE &middot; a made-up family, shown with initials</span></p>
<div class="idrow">
  <div class="idbox"><div class="k">Parent 1</div><div class="v"><span class="val">Mother (sample)</span></div></div>
  <div class="idbox"><div class="k">Parent 2</div><div class="v"><span class="val">Father, A. (sample)</span></div></div>
  <div class="idbox"><div class="k">Children</div><div class="v"><span class="val">E. (9), N. (13)</span></div></div>
</div>
<div class="how">
  <p><b>How the merge works.</b> Each parent fills in their own Foundation Statement alone. Then the two are read
  side by side, section by section:</p>
  <p>{SHARED} Both parents said the same thing, or close enough to combine. Shared items flow into the Commitment
  Agreement.</p>
  <p>{DISCUSS} The parents said different things. The item stays &ldquo;To be decided&rdquo; and goes on the
  discussion list at the end.</p>
  <p>{NOTICED} What each parent has seen. Shown side by side; it is not agreed or disagreed.</p>
  <p>Each parent keeps their own wording in their own statement. Nothing here replaces a court order.</p>
</div>

<div class="keep"><h2>Priorities, Needs, Concerns and Commitments</h2>
<p>Both parents ticked every item below. {SHARED}</p>
<ul class="plain both">
  <li>&#10003; Protect our children from adult conflict.</li>
  <li>&#10003; Keep routines consistent between both homes.</li>
  <li>&#10003; Support each child&rsquo;s emotional, physical, educational and medical needs.</li>
  <li>&#10003; Communicate respectfully when it is safe and appropriate.</li>
  <li>&#10003; Decide based on the children&rsquo;s best interests, not past disagreements.</li>
  <li>&#10003; Calm transitions and emotional reassurance during change.</li>
  <li>&#10003; Open communication with teachers and healthcare providers.</li>
  <li>&#10003; Concern: ongoing conflict, school and medical decisions, stress at exchanges.</li>
  <li>&#10003; Commit to keeping the children out of adult disagreements and speaking respectfully about each other.</li>
  <li>&#10003; Goals for the next 12 months: less conflict, more consistent routines, better cooperation.</li>
</ul>
<p>{DISCUSS} <b>Differences in parenting styles</b> was ticked as a concern by Parent 1 only.</p></div>
"""]
    parts.append('<div class="lead"><h2>Emotional Wellness</h2>'
                 '<p>What each parent has seen sits side by side; what helps each child is shared.</p><h3>E. (9)</h3></div>')
    for c, name in (("A", "E. (9)"), ("B", "N. (13)")):
        if c == "B":
            parts.append(f"<h3>{name}</h3>")
        parts.append(table(["", "Parent 1 said", "Parent 2 said", "Merged"], [20, 25, 25, 30],
                           [row(t, k, r) for t, k, r in EMOTIONAL[c]]))

    parts.append('<div class="lead"><h2>Therapy and School Counselor</h2>'
                 f'<p>Both parents ticked every item on choosing a provider together, keeping both parents informed and '
                 f'protecting privacy in sessions. Both want a written update within 48 hours of any meeting, and costs '
                 f'not covered by insurance split 50 / 50. {SHARED}</p><h3>E. (9)</h3></div>')
    for c, name in (("A", "E. (9)"), ("B", "N. (13)")):
        if c == "B":
            parts.append(f"<h3>{name}</h3>")
        parts.append(table(["", "Parent 1 said", "Parent 2 said", "Merged"], [20, 25, 25, 30],
                           [row(t, k, r) for t, k, r in THERAPY[c]]))

    parts.append(f"""<div class="lead"><h2>Paths to Growth</h2>
<p>Both parents chose similar strengths and growing areas, so they combine into one shared list for each child. {SHARED}</p>
<ul class="plain" style="font-size:8.8pt;margin:0 0 2mm">
  <li><span class="who">E.</span> strengths: kind, creative and curious. Growing in: confidence and managing big feelings.</li>
  <li><span class="who">N.</span> strengths: athletic, funny and a natural leader. Growing in: focus and organization,
  follow-through, and math.</li>
</ul><h3>E. (9)</h3></div>""")
    for c, name in (("A", "E. (9)"), ("B", "N. (13)")):
        if c == "B":
            parts.append(f"<h3>{name}</h3>")
        rows = []
        for (when, goal, focus), wk in zip(GOALS[c], WHEN_KEYS):
            key = f"Child {c} {wk} - Where I want to see them"
            rows.append([("topic", when), ("", e(P1[key])), ("", e(P2[key])),
                         ("res", f"{SHARED} {escape(goal)}<br><i style='color:#4B4567'>Focus: {escape(focus)}</i>")])
        parts.append(table(["When", "Parent 1 said", "Parent 2 said", "Shared goal"], [18, 26, 26, 30], rows))

    parts.append(f"""<div class="lead"><h2>Activities</h2>
<p>Both parents want no more than <b>three</b> activities at a time. {SHARED} Both also ticked: a new activity during
both parents&rsquo; time needs written agreement first.</p></div>""")
    parts.append(table(["Activity", "Parent 1 said", "Parent 2 said", "Merged"], [20, 25, 25, 30], activities_rows()))

    def classes(values):
        return "<br>".join(e(f"{values[f'Classes: Class or group row {r}']}: {values[f'Classes: Status row {r}']}")
                           for r in (1, 2))
    events = [[("topic", f"{e(P1[f'Events: Child row {r}'])} {e(P1[f'Events: Event row {r}'])}"),
               ("", e(P1[f"Events: Which parent goes row {r}"])), ("", e(P2[f"Events: Which parent goes row {r}"])),
               ("res", f"{SHARED} {e(P1[f'Events: How often row {r}'])}; {e(P1[f'Events: Which parent goes row {r}'])}.")]
              for r in range(1, 5)]
    parts.append(f"""<div class="lead"><h2>Classes, Support Groups and Events for Parents</h2>
<p>Each parent lists their own classes and groups. They are shown side by side, not agreed or disagreed. {NOTICED}</p></div>
{table(["", "Parent 1", "Parent 2"], [20, 40, 40], [[("topic", "Classes and groups"), ("", classes(P1)), ("", classes(P2))]])}
<div class="lead"><h3>Children&rsquo;s extracurricular events</h3>
<p>Both parents ticked: both may attend, sitting apart if needed; event dates are shared as soon as they are known; and
a child can greet the other parent at an event without being made to feel guilty. {SHARED}</p></div>
{table(["Event", "Parent 1 said", "Parent 2 said", "Merged"], [20, 25, 25, 30], events)}""")

    parts.append(f"""<div class="lead"><h2>Smartphones and Social Media</h2>
<p>Both want the same phone and screen rules in both homes. Both ticked the same concerns: late-night use, content
and strangers, passing messages, and location sharing. {SHARED} Parent 1 added: N. is on his phone past 1:00 am on
school nights. {NOTICED}</p><h3>E. (9)</h3></div>""")
    for c, name in (("A", "E. (9)"), ("B", "N. (13)")):
        if c == "B":
            parts.append(f"<h3>{name}</h3>")
        parts.append(table(["", "Parent 1 said", "Parent 2 said", "Merged"], [20, 25, 25, 30],
                           [row(t, k, r) for t, k, r in PHONES[c]]))

    todo = "".join(f"<li><b>{escape(t)}:</b> {escape(d)}</li>" for t, d in TODO)
    parts.append(f"""<div class="keep"><h2>What Still Needs Discussion</h2>
<p>These {len(TODO)} items are not agreed yet. {DISCUSS}</p>
<ol class="todo">{todo}</ol>
<h3>Where this goes next</h3>
<p>Everything marked {SHARED} is written into sections 15 to 21 of the Co-Parenting Commitment Agreement
(Edition 2). Each item above is written there as &ldquo;To be decided&rdquo; and added to section 4, Areas Requiring
Further Discussion, for the parents or their mediator to work through.</p>
<div class="contact">
  <div class="addr">{BRAND['org']}<br>{BRAND['web']}</div>
  <div class="note">A made-up example to show how two Foundation Statements combine. It is not a legal agreement.
  Consult a family-law attorney before signing any custody or parenting-plan document.</div>
</div></div>""")
    return "".join(parts)


async def main() -> None:
    html = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}{EXTRA_CSS}</style></head><body>{body()}</body></html>'
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=os.environ.get("PLAYWRIGHT_CHROME_EXECUTABLE_PATH") or None)
        page = await browser.new_page()
        await page.set_content(html, wait_until="load")
        await page.emulate_media(media="print")
        await page.pdf(path=OUT, format="Letter", print_background=True, display_header_footer=True,
                       header_template=header(BRAND).replace("FOUNDATION STATEMENT &middot; EDITION 2",
                                                             "MERGED FOUNDATION STATEMENTS &middot; SAMPLE"),
                       footer_template=footer(BRAND),
                       margin={"top": "30mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
        await browser.close()
    print("Wrote", OUT)


if __name__ == "__main__":
    asyncio.run(main())
