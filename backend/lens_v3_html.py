"""Legal Lens Report generator — Python port of the owner's legalLensReport.js (the package's "use as is" generator).

build_report(C, S) -> {"report": [4 page HTML strings], "exhibit": [2 page HTML strings]}
The same HTML drives the live preview (browser) and the filed PDF (PyMuPDF Story), so they match page for page.
Only selected sources appear; options are grouped; BIFF prints its trademark line; the SAFETY FIRST paragraph never names which party alleged."""
import re
from contextvars import ContextVar
from html import escape as _escape

_MENUS: ContextVar = ContextVar("lens_menus", default=None)


def set_menus(m: dict | None) -> None:
    _MENUS.set(m)


def M(key: str) -> list:
    """Current menu (admin-edited or frozen in a snapshot), else the package seed."""
    m = _MENUS.get()
    if m and key in m and m[key] is not None:
        return m[key]
    return {"options": OPTIONS, "resources": RESOURCES, "platform": PLATFORM}[key]


OPTIONS = [
    {"key": "pf", "name": "Parenting facilitator designation", "short": "extend the parenting facilitator designation", "what": "A court-appointed facilitator helps the parents carry out the plan and work through day-to-day disagreements."},
    {"key": "isc", "name": "Informal settlement conference", "short": "an informal settlement conference", "what": "The parties and their attorneys meet, without a mediator, to try to settle open issues."},
    {"key": "med", "name": "Child-focused mediation", "short": "child-focused mediation", "what": "A neutral mediator helps the parents reach agreements built around the child's needs.",
     "fvLine": "Family violence alleged or protective order in effect: mediation only if safety screening finds it appropriate, and only in a format the order allows."},
    {"key": "ct", "name": "Child therapist", "short": "a child therapist", "what": "Individual counseling for the child; the therapist supports the child and does not evaluate the case."},
    {"key": "ft", "name": "Family therapy", "short": "family therapy", "what": "Counseling with the child and one or both parents.", "fvLine": "Family violence alleged or protective order in effect: no joint sessions with both parents."},
    {"key": "cls", "name": "Co-parenting classes", "short": "co-parenting classes for both parents", "what": "Classes on communicating and deciding across two homes; each parent attends alone."},
    {"key": "proto", "name": "Written communication protocol", "short": "a written communication protocol", "what": "One app for routine messages, set reply windows, an urgent-matters path, and a weekly summary.", "comm": True},
]
VIEWS = [["proposed", "Proposed"], ["if_needed", "Proposed if needed"], ["not_proposed", "Not proposed"], ["omit", "Leave out of report"]]
# Resource Directory seed (admin-managed in Phase 2). Brad Craig / Kelly Bernstein stay hidden until an admin verifies role and credentials.
RESOURCES = [
    {"key": "hcc", "name": "Helping Children Cope with Divorce", "forText": "Four-hour co-parenting class, $35", "contact": "family-service.org", "verified": True},
    {"key": "brad", "name": "Brad Craig · [ROLE]", "forText": "[Option]", "contact": "[Contact] · Relationship: [disclosure]", "verified": False},
    {"key": "kelly", "name": "Kelly Bernstein · [ROLE]", "forText": "[Option]", "contact": "[Contact] · Relationship: [disclosure]", "verified": False},
]
PLATFORM = [{"key": "cert", "name": "SA CoParenting Certification"}, {"key": "app", "name": "SA CoParents App"}]
CLEAR = [["C", "oncise", "keep your messages short and to the point."], ["L", "istener-adapted", "adapt your communication to fit the situation and the recipient's emotional state."],
         ["E", "ssential", "focus on what truly matters, eliminating unnecessary details."], ["A", "ppropriate", "ensure your tone and content are suitable for the context."],
         ["R", "elevant", "stay focused on the present issue, avoiding past conflicts."]]
SAFETY_RESOURCES = "National Domestic Violence Hotline 1-800-799-7233 · Bexar County Family Justice Center 210-631-0100 · Emergency: 911."
BIFF_TM = "BIFF Response® is a registered trademark of High Conflict Institute. SA CoParents is not affiliated with or endorsed by High Conflict Institute."
PILL = {"al": "Aligned", "pa": "Partly aligned", "df": "Different", "one": "One parent answered", "nn": "Neither answered"}
SAMPLE_BANNER = '<div class="sample">SAMPLE — FICTIONAL CASE AND PEOPLE</div>'


def esc(t) -> str:
    return _escape("" if t is None else str(t), quote=True)


def words(t) -> int:
    return len(re.findall(r"\S+", str(t or "")))


def _lc(s: str) -> str:
    return s[:1].lower() + s[1:] if s else s


def grp_row(t: str, cols: int) -> str:
    return f'<tr class="grp"><td colspan="{cols}">{esc(t)}</td></tr>'


def _opt(S: dict, key: str) -> dict:
    return (S.get("options") or {}).get(key) or {"view": "omit", "note": ""}


def selected_sources(C: dict, S: dict) -> list:
    return [s for s in C.get("sources") or [] if (S.get("sources") or {}).get(s["key"])]


def opts_by_view(S: dict, view: str) -> list:
    return [o for o in M("options") if _opt(S, o["key"]).get("view") == view]


def flagged(S: dict) -> bool:
    f = S.get("safety") or {}
    return bool(f.get("alleged") or f.get("po") in ("in_effect", "pending") or f.get("screening") == "factors")


def safety_conflicts(S: dict) -> list:
    f, out = S.get("safety") or {}, []
    if f.get("stip") and f.get("alleged"):
        out.append("A stipulation of no family violence factors was recorded, but the Order of Referral notes an allegation.")
    if f.get("stip") and f.get("po") in ("in_effect", "pending"):
        out.append("A stipulation of no family violence factors was recorded, but a protective order is in effect or pending.")
    if f.get("stip") and f.get("screening") == "factors":
        out.append("A stipulation of no family violence factors was recorded, but the professional's screening identified safety factors.")
    if f.get("noEvidence") and not f.get("alleged") and not f.get("notDetermined") and f.get("screening") == "factors":
        out.append("The professional's screening identified safety factors not reflected in the Order of Referral.")
    return out


def safety_first(S: dict) -> str:
    f = S.get("safety") or {}
    order = [t for t in (
        "One or both parties have alleged that family violence or intimate partner violence (IPV) has occurred." if f.get("alleged") else None,
        "No evidence of family violence or IPV had been presented to the Court at the time of referral." if f.get("noEvidence") else None,
        "The Court has not determined whether family violence or IPV has occurred." if f.get("notDetermined") else None) if t]
    det = ", ".join(x for x in (f"Cause No. {esc(f['poCause'])}" if f.get("poCause") else "", esc(f["poCourt"]) if f.get("poCourt") else "", f"expires {esc(f['poExpires'])}" if f.get("poExpires") else "") if x)
    po = {"none": "No protective order has been reported.",
          "in_effect": f"A protective order is in effect between the parties{' (' + det + ')' if det else ''}.",
          "pending": f"An application for a protective order is pending{' (Cause No. ' + esc(f['poCause']) + ')' if f.get('poCause') else ''}.",
          "expired": f"A prior protective order has expired{' (' + esc(f['poExpires']) + ')' if f.get('poExpires') else ''}."}.get(f.get("po") or "none", "No protective order has been reported.")
    conflicts = safety_conflicts(S)
    if order:
        order_sent = "According to the Order of Referral, " + _lc(order[0])
        if len(order) > 1:
            order_sent += " The Order also notes: " + "; and ".join(_lc(t).rstrip(".") for t in order[1:]) + "."
    else:
        order_sent = "The Order of Referral records no selection regarding family violence or IPV."
    stip_sent = (f"The parties have stipulated that there are no family violence or IPV factors in this case ({esc(f.get('stipSource'))}); a stipulation does not replace the professional's separate safety screening."
                 if f.get("stip") else "The parties have not entered a stipulation regarding family violence or IPV factors.")
    dates = esc(f.get("screenDates") or "dates not recorded")
    scr_sent = {"no_factors": f"The appointed professional screened each parent separately ({dates}) and identified no family violence or IPV factors.",
                "factors": f"The appointed professional screened each parent separately ({dates}) and identified safety factors. Safeguards apply throughout: separate sessions only, no joint activities, and no exchange of contact details or schedules beyond what current orders allow.",
                "incomplete": f"Safety screening was not completed ({dates}); until it is, this case is treated as a safety case and sessions are held separately."}.get(f.get("screening") or "incomplete")
    warn = f'<div class="warn" style="margin:4px 0 0"><b>For the Court\'s attention:</b> {" ".join(esc(c) for c in conflicts)}</div>' if conflicts else ""
    return (f'<div class="safetybox"><h2 style="margin:0 0 3px;border:0;padding:0">Safety First</h2><p style="margin:0">{esc(order_sent)} {po} {stip_sent} {scr_sent}</p>{warn}'
            '<p class="small" style="margin:3px 0 0">This paragraph is not a finding that family violence has or has not occurred. Screening answers are never included, and the report never identifies which party made an allegation.</p></div>')


def join_list(a: list) -> str:
    return "".join(a) if len(a) < 2 else ", ".join(a[:-1]) + " and " + a[-1]


def _on(items: list, flags) -> list:
    """Items whose selection flag is on (flags is a list of booleans or a dict keyed by index)."""
    out = []
    for i, it in enumerate(items or []):
        on = flags[i] if isinstance(flags, list) and i < len(flags) else (flags or {}).get(str(i), True) if isinstance(flags, dict) else True
        if on:
            out.append(it)
    return out


def proposed_line(C: dict, S: dict) -> str:
    p = [o["short"] for o in opts_by_view(S, "proposed")]
    methods = [m for m in ("BIFF" if S.get("biff") else None, "CLEAR" if S.get("clear") else None) if m]
    if methods:
        p.append(" and ".join(methods) + " message methods")
    reserve = [o["short"] for o in opts_by_view(S, "if_needed")]
    out = ""
    if p:
        out += "<b>Proposed:</b> " + esc(join_list(p)) + ". "
    if reserve:
        out += "Held in reserve: " + esc(join_list(reserve)) + ". "
    if _on(C.get("openIssues"), S.get("issues")):
        out += "Next steps for each open conflict are on page 4 of the report."
    return out or "<b>Proposed:</b> no options proposed."


def page1(C: dict, S: dict) -> str:
    src = selected_sources(C, S)
    any_health = any(s.get("health") for s in src)
    rows = "".join(
        f'<tr><td>{esc(s["name"])}</td><td colspan="2">{esc(s["joint"])}</td><td>{esc(s.get("reviewed"))}</td></tr>' if s.get("joint") else
        f'<tr><td>{esc(s["name"])}</td><td>{esc(s.get("a") or "Not completed by the deadline")}</td><td>{esc(s.get("b") or "Not completed by the deadline")}</td><td>{esc(s.get("reviewed"))}</td></tr>'
        for s in src)
    recs = "".join(f'<tr><td>{esc(r.get("item"))}</td><td>{esc(r.get("detail"))}</td><td>{esc(r.get("reviewed"))}</td></tr>' for r in C.get("records") or [])
    P = C.get("parents") or {}
    return f"""
  {SAMPLE_BANNER if C.get("sample") else ""}
  <h1>Legal Lens Report</h1>
  <p class="small">{esc(C.get("name"))} · {esc(C.get("version"))} · {esc(C.get("date"))} · <b>Exhibit A attached</b>: Summary of the Parents' Situation</p>
  <table class="kv">
    <tr><td width="24%">Court · Cause No.</td><td>{esc(C.get("court"))}</td></tr>
    <tr><td width="24%">Parents · Child</td><td>Parent A: {esc((P.get("A") or {}).get("name"))} · Parent B: {esc((P.get("B") or {}).get("name"))} · {esc(C.get("childLine"))}</td></tr>
    <tr><td width="24%">Appointed professional</td><td>{esc(C.get("professional"))}</td></tr>
    <tr><td width="24%">Scope</td><td>{esc(C.get("scope"))}</td></tr>
    <tr><td width="24%">Period · Released to</td><td>{esc(C.get("period"))} · The Court and both parties, or their attorneys, at the same time</td></tr>
  </table>
  <p class="small">This report states what was reviewed and when, the professional's findings, and the options and resources available. <b>Exhibit A</b> summarizes the parents' own situation.</p>
  {safety_first(S)}
  <h2>What was reviewed, and when</h2>
  <table>
    <tr><th width="30%">Material (court-selected)</th><th width="19%">Parent A completed</th><th width="19%">Parent B completed</th><th>Reviewed by the professional</th></tr>
    {rows or '<tr><td colspan="4">No sources selected.</td></tr>'}
  </table>
  <table>
    <tr><th width="30%">Interviews and records</th><th width="38%">Detail</th><th>Reviewed by the professional</th></tr>
    {recs}
    <tr><td>Not available</td><td colspan="2">{esc(C.get("notAvailable") or "None")}</td></tr>
  </table>
  <p class="small">A source not completed is never counted against a parent.{" Medical and mental health materials are parents' perspectives, not medical or clinical records." if any_health else ""} Safety-screening answers are never included.</p>"""


def options_table(S: dict) -> str:
    rows, fl = "", flagged(S)
    prop = [o for o in opts_by_view(S, "proposed") if not o.get("comm")]
    if prop:
        rows += grp_row("PROPOSED SUPPORT", 3)
        for o in prop:
            rows += f'<tr><td><b>{esc(o["name"])}</b></td><td><b>Proposed</b></td><td>{esc(_opt(S, o["key"]).get("note"))}{"<br><i>" + esc(o["fvLine"]) + "</i>" if fl and o.get("fvLine") else ""}</td></tr>'
    if S.get("biff") or S.get("clear"):
        rows += grp_row("COMMUNICATION METHODS", 3)
        why = esc(S.get("methodsNote"))
        if S.get("biff"):
            why += "<br><b>BIFF when relaying information</b> (schedules, updates, logistics): Brief, Informative, Friendly, Firm."
        if S.get("clear"):
            why += "<br><b>CLEAR when back-and-forth is needed</b> (decisions, disagreements): " + " · ".join(f"<b>{a}</b>{b}" for a, b, _ in CLEAR) + "."
        name = " and ".join(n for n in ("BIFF Response®" if S.get("biff") else None, "CLEAR" if S.get("clear") else None) if n)
        rows += f'<tr><td><b>Structured message methods: {name}</b></td><td><b>Proposed</b></td><td>{why}</td></tr>'
    if S.get("builder"):
        rows += grp_row("COMMUNICATION TOOL", 3)
        how = [x for x in ("brief and informative when relaying information" if S.get("biff") else None, "CLEAR when back-and-forth is needed" if S.get("clear") else None) if x]
        rows += ('<tr><td><b>SA Communication Builder</b></td><td><b>Optional</b></td><td>Lets each parent draft a message before sending it' + (": " + ", ".join(how) if how else "")
                 + '. Offered free by SA CoParents. What a parent writes in it is never reviewed or included in any report (Order of Referral § 6(C)).</td></tr>')
    proto = next(o for o in M("options") if o["key"] == "proto")
    if _opt(S, "proto").get("view") == "proposed":
        rows += grp_row("COMMUNICATION PROTOCOL", 3)
        rows += f'<tr><td><b>{esc(proto["name"])}</b></td><td><b>Proposed</b></td><td>{esc(_opt(S, "proto").get("note"))}</td></tr>'
    ifn, notp = opts_by_view(S, "if_needed"), opts_by_view(S, "not_proposed")
    if ifn or notp:
        rows += grp_row("OTHER OPTIONS CONSIDERED", 3)
        for o in ifn:
            rows += f'<tr><td>{esc(o["name"])}</td><td>If needed</td><td>{esc(_opt(S, o["key"]).get("note"))}{"<br><i>" + esc(o["fvLine"]) + "</i>" if fl and o.get("fvLine") else ""}</td></tr>'
        if notp:
            rows += f'<tr><td>{esc(" · ".join(o["name"] for o in notp))}</td><td>Not proposed</td><td>{esc(" ".join(_opt(S, o["key"]).get("note") or "" for o in notp).strip())}</td></tr>'
    return f'<table><tr><th width="27%">Option</th><th width="14%">View</th><th>Why</th></tr>{rows}</table>' if rows else "<p>No options selected.</p>"


def page2(C: dict, S: dict) -> str:
    f = S.get("findings") or {}
    considered = sum(1 for o in M("options") if _opt(S, o["key"]).get("view") != "omit")
    return f"""
  <h2 style="margin-top:0">Professional findings</h2>
  <p class="small">Written only by the appointed professional, within the scope of the appointment.</p>
  <p><b>Observations.</b> {esc(f.get("obs"))}</p>
  <p><b>Conclusions.</b> {esc(f.get("con"))}</p>
  <p><b>Safety and protective concerns.</b> {esc(f.get("safety"))}</p>
  <p><b>Limits.</b> {esc(f.get("limits"))}</p>
  <h2>Options for the parties and the Court</h2>
  <p class="small">Options, not directions. {considered} options were considered.</p>
  {options_table(S)}
  <p class="small">The parents' agreements and conflicts behind these findings are summarized in <b>Exhibit A</b>.{" " + BIFF_TM if S.get("biff") else ""}</p>"""


def page3(C: dict, S: dict) -> str:
    res = [r for r in M("resources") if r.get("verified") and (S.get("resources") or {}).get(r["key"])]
    plat = [p for p in M("platform") if (S.get("platform") or {}).get(p["key"])]
    rows = "".join(f'<tr><td>{esc(r["name"])}</td><td>{esc(r["forText"])}</td><td>{esc(r["contact"])}</td></tr>' for r in res)
    if plat:
        rows += f'<tr><td><b>SA CoParents resources</b></td><td colspan="2">{" · ".join(esc(p["name"]) + " (free)" for p in plat)} <span class="small">· offered free by the company that operates this platform; optional, never required</span></td></tr>'
    table = (f'<table><tr><th width="32%">Name</th><th width="34%">For</th><th>Contact</th></tr>{rows}</table>'
             '<p class="small">The parties may agree on, or the Court may choose, any other qualified professional or resource. Listings are not endorsements.</p>') if rows else '<p class="small">No professionals or resources selected.</p>'
    return f"""
  <h2 style="margin-top:0">The child</h2>
  <h3>{esc(C.get("childLine"))}{" · " + esc(C["childStage"]) if C.get("childStage") else ""}</h3>
  <p>{esc(S.get("child"))}</p>
  <h2>Professionals and resources</h2>
  {table}
  <div class="safe"><b>Safety resources (in every report):</b> {SAFETY_RESOURCES}</div>"""


def resolution_steps(S: dict) -> list:
    pf = _opt(S, "pf").get("view") == "proposed"
    med_off = _opt(S, "med").get("view") in ("not_proposed", "omit")
    fl = flagged(S)
    return [["1 · Written proposal", f"One short proposal{' in BIFF format' if S.get('biff') else ''}; reply within 48 hours"],
            ["2 · One exchange", f"{'Using CLEAR, each' if S.get('clear') else 'Each'} parent states what they can and can't agree to; 5 days"],
            ["3 · Facilitator session" if pf else "3 · Professional session", "Separately only; 14 days" if fl else "Separately or jointly as screening allows; 14 days"],
            ["4 · Mediation", "Only if both parties agree" if med_off else ("Only if safety screening allows" if fl else "Child-focused, if needed")],
            ["5 · The Court", "Either party may ask the Court to decide at any time"]]


def page4(C: dict, S: dict) -> str:
    issues = _on(C.get("openIssues"), S.get("issues"))[:6]
    steps = resolution_steps(S)
    fl = flagged(S)
    table = ('<table><tr><th width="42%">Open issue</th><th width="20%">Current step</th><th>Next action and date</th></tr>'
             + "".join(f'<tr><td>{esc(o.get("issue"))}</td><td>{esc(o.get("step"))}</td><td>{esc(o.get("next"))}</td></tr>' for o in issues) + "</table>") if issues else "<p>No open issues.</p>"
    cells = "".join(f'<td class="st" width="20%"><b>{esc(s[0])}</b>{esc(s[1])}</td>' for s in steps)
    exc = (" <b>Because family violence is alleged or a protective order is in effect, there are no joint sessions.</b>" if fl
           else " If family violence is alleged or a protective order is in effect, there are no joint sessions.")
    return f"""
  <h2 style="margin-top:0">Conflict resolution: open issues and next steps</h2>
  <p class="small">Proposed by the professional. Takes effect only if the parties agree or the Court orders it.</p>
  {table}
  <h3>Resolution path for future disagreements</h3>
  <table class="steps"><tr>{cells}</tr></table>
  <p class="small"><b>Exceptions:</b> In an emergency, act to keep the child safe, then notify the other parent. Court deadlines control.{exc}</p>
  <h2>Limitations</h2>
  <p>This report reflects what each parent chose to report in self-completed assessments, which SA CoParents has not verified, together with the appointed professional's independent findings and proposals. A topic left unanswered, or a source not completed, says nothing about that parent. This report is not a court order and does not replace the Court's decision. Exhibit A is part of this report. The full detailed record is available to the Court and both parties in SA CoParents Align.</p>
  <h2>Professional's verification</h2>
  <p>I verify that I personally reviewed the materials this report is based on; that AI-assisted tools, if used, only organized information, summarized responses or produced draft text, which I checked against the sources and corrected; that every finding, option and proposal reflects my own independent professional judgment; and that I confirmed every category in this report and in Exhibit A. I remain responsible for its entire content.</p>
  <table class="kv"><tr><td width="24%">Signature</td><td>{"Signed electronically by " + esc(C["signer"]) if C.get("signer") else "Not yet signed"}</td></tr><tr><td width="24%">Name and credentials</td><td>{esc(C.get("signerLine"))}</td></tr><tr><td width="24%">Date</td><td>{esc(C.get("date"))}</td></tr></table>
  <div class="exh"><b>Attached:</b> Exhibit A — Summary of the Parents' Situation</div>"""


def exhibit1(C: dict, S: dict) -> str:
    srcs = S.get("sources") or {}
    agree = [a for a in _on(C.get("agree"), S.get("agree")) if srcs.get(a.get("src"), True)]
    conf = [c for c in _on(C.get("conflicts"), S.get("conflicts")) if srcs.get(c.get("src"), True)]
    comm = ""
    if S.get("biff") or S.get("clear") or S.get("builder"):
        parts = [p for p in ("<b>BIFF when relaying information</b> (schedules, updates, logistics)" if S.get("biff") else None,
                             "<b>CLEAR when they need back-and-forth</b> (decisions and disagreements)" if S.get("clear") else None) if p]
        comm = (f'<p style="margin:0 0 3px"><b>Communication focus:</b> {esc(S.get("methodsNote"))}' + (" The parents need to focus on " + " and ".join(parts) + "." if parts else "")
                + (" Each parent may draft messages privately in the free <b>SA Communication Builder</b>; its contents are never reported." if S.get("builder") else "") + "</p>")
    P, B = C.get("parents") or {}, S.get("briefs") or {}
    stmt = S.get("safetyStatement") or ""
    safety_line = "Safety safeguards apply; see Safety First on report page 1." if flagged(S) and re.search(r"no safety concern", stmt, re.I) else stmt
    agree_li = "".join(f"<li>{esc(a.get('text'))}</li>" for a in agree) or "<li>None selected</li>"
    conf_li = "".join(f"<li><b>{esc(c.get('issue'))}</b> {esc(c.get('text'))} <i>{esc(c.get('status'))}</i></li>" for c in conf) or "<li>None selected</li>"
    return f"""
  {SAMPLE_BANNER if C.get("sample") else ""}
  <h1>Exhibit A — Summary of the Parents' Situation</h1>
  <p class="small">To the Legal Lens Report · {esc(C.get("name"))} · {esc(C.get("version"))} · {esc(C.get("date"))}. What each parent <b>reported</b>, organized by the appointed professional. These are not established facts.</p>
  <div class="box">
    <h3 style="margin-top:0">Where {esc((P.get("A") or {}).get("first"))} and {esc((P.get("B") or {}).get("first"))} stand <span class="small" style="font-weight:normal">(written by the appointed professional)</span></h3>
    <table class="colsT"><tr><td width="50%"><b>Where the parties agree</b><ul>{agree_li}</ul></td><td><b>Where they ultimately conflict</b><ul>{conf_li}</ul></td></tr></table>
    <p style="margin:4px 0 3px">{esc(S.get("nature"))} <b>{esc(safety_line)}</b></p>
    {comm}
    <p style="margin:0">{proposed_line(C, S)}</p>
  </div>
  <h2>Each parent, in brief</h2>
  <table class="brief">
    <tr><td width="18%">{esc((P.get("A") or {}).get("name"))} (Parent A)</td><td>{esc(B.get("A"))}</td></tr>
    <tr><td width="18%">{esc((P.get("B") or {}).get("name"))} (Parent B)</td><td>{esc(B.get("B"))}</td></tr>
    <tr><td width="18%">{esc(C.get("childLine"))}</td><td>{esc(B.get("child"))}</td></tr>
  </table>
  <p class="small">Parent A is listed first by fixed rule, not by importance.{" Quotes are from each parent's approved <b>Foundation Statement</b>." if srcs.get("foundation") else ""}</p>"""


def exhibit2(C: dict, S: dict) -> str:
    srcs, comp = S.get("sources") or {}, C.get("comparison") or {}
    rows = ""
    for g in C.get("sources") or []:
        if g.get("group") and srcs.get(g["key"]) and comp.get(g["key"]):
            rows += grp_row(g["group"], 3)
            for r in comp[g["key"]]:
                rows += f'<tr><td>{esc(r[0])}</td><td><span class="pill {esc(r[1])}">{PILL.get(r[1], r[1])}</span></td><td>{esc(r[2])}</td></tr>'
    table = f'<table><tr><th width="22%">Topic</th><th width="15%">Category</th><th>Summary</th></tr>{rows}</table>' if rows else "<p>No comparison sources selected.</p>"
    ag = ""
    if srcs.get("agreement"):
        ag = ('<h3>Co-Parenting Agreement: status by provision</h3><p class="small">Wording is shown only after both parents approve the whole agreement.</p>'
              '<table><tr><th width="46%">Provision</th><th>Parent A</th><th>Parent B</th><th>Status</th></tr>'
              + "".join(f'<tr><td>{esc(r[0])}</td><td>{esc(r[1])}</td><td>{esc(r[2])}</td><td>{"<b>Both approved</b>" if r[3] == "Both approved" else esc(r[3])}</td></tr>' for r in C.get("agreementRows") or []) + "</table>")
    return f"""
  <h2 style="margin-top:0">Where the parents align and differ</h2>
  <p class="small">What each parent <b>reported</b>, not established facts. Each category was confirmed by the professional.</p>
  {table}
  {ag}"""


def build_report(C: dict, S: dict) -> dict:
    return {"report": [page1(C, S), page2(C, S), page3(C, S), page4(C, S)], "exhibit": [exhibit1(C, S), exhibit2(C, S)]}


def page_metas(C: dict) -> list:
    """Running header / footer for the six pages (drawn by the preview and the PDF, outside the page HTML)."""
    right = f"{C.get('version') or ''} · {C.get('dateIso') or ''}".strip(" ·")
    tag = f"{C.get('name') or ''}{' · SAMPLE (fictional)' if C.get('sample') else ''}"
    return ([{"left": "SA CoParents Align", "title": "LEGAL LENS REPORT", "right": right, "foot": f"{tag} · Report page {i} of 4"} for i in range(1, 5)]
            + [{"left": "SA CoParents Align", "title": "EXHIBIT A — SUMMARY OF THE PARENTS' SITUATION", "right": right, "foot": f"{tag} · Exhibit A, page {i} of 2"} for i in range(1, 3)])


# Paper styles (prototype's ".r" rules). The browser scopes them under .r; the PDF renderer uses the unscoped copy.
REPORT_CSS = """
.r { font-size: 9.4pt; line-height: 1.35; color: #1f2430; }
.r h1 { font-size: 15pt; margin: 0; }
.r h2 { font-size: 11pt; margin: 10px 0 4px; padding-bottom: 2px; border-bottom: 1.5px solid #1f2430; }
.r h3 { font-size: 9.8pt; margin: 7px 0 3px; }
.r p { margin: 0 0 5px; }
.r table { width: 100%; border-collapse: collapse; margin: 3px 0 6px; font-size: 8.7pt; }
.r th { text-align: left; background: #eef0f5; border-bottom: 1.5px solid #9aa0b0; padding: 3px 5px; vertical-align: bottom; }
.r td { border-bottom: 1px solid #dde0e8; padding: 3px 5px; vertical-align: top; }
.r .grp td { background: #f7f8fb; font-weight: bold; font-size: 7.9pt; letter-spacing: .03em; }
.r .kv td:first-child { font-weight: bold; }
.r .small { font-size: 8pt; color: #4a5060; }
.r .sample { text-align: center; font-weight: bold; font-size: 8pt; color: #8a2b2b; border: 1px dashed #8a2b2b; padding: 3px; margin-bottom: 6px; }
.r .box { border: 2px solid #1f2430; padding: 7px 10px; margin: 6px 0; }
.r .colsT { margin: 0; }
.r .colsT td { border: 0; padding: 0 8px 0 0; }
.r ul { margin: 2px 0 4px 16px; padding: 0; }
.r li { margin-bottom: 2px; }
.r .pill { display: inline-block; font-size: 7.6pt; font-weight: bold; padding: 1px 6px; border-radius: 8px; border: 1px solid #9aa0b0; white-space: nowrap; }
.r .al { background: #e3f1e8; border-color: #8cc0a0; }
.r .pa { background: #fff3dc; border-color: #e6c27a; }
.r .df { background: #fde8e6; border-color: #e3a39b; }
.r .one, .r .nn { background: #eef0f5; }
.r .safe { border: 1px solid #c9ccd6; background: #f7f8fb; padding: 5px 8px; font-size: 8.2pt; margin: 5px 0; }
.r .safetybox { border: 2px solid #8a1c12; border-radius: 4px; padding: 6px 9px; margin: 6px 0 8px; background: #fffafa; }
.r .warn { border: 1px solid #e3a39b; background: #fdf1ef; padding: 4px 8px; font-size: 8.2pt; margin: 3px 0 5px; }
.r table.steps { border-collapse: separate; border-spacing: 5px 0; margin: 4px -5px 6px; width: auto; }
.r td.st { border: 1px solid #9aa0b0; border-radius: 5px; padding: 5px 6px; font-size: 8pt; }
.r td.st b { display: block; margin-bottom: 2px; }
.r .brief td:first-child { font-weight: bold; }
.r .exh { font-size: 8.3pt; border: 1px solid #1f2430; padding: 5px 8px; margin-top: 6px; }
"""


def story_css() -> str:
    css = REPORT_CSS.replace(".r {", "body {")
    css = re.sub(r"\.r\s+", "", css)
    return "body { font-family: sans-serif; }\n" + css
