"""Legal Lens Report — Report Builder (format "lens_v3"): the professional's released court document.

The released PDF = Legal Lens Report (4 pages) + Exhibit A (2 pages), one version, one date, one signature. Parts 1 and 2 of the
in-app detailed record come from the parents' own assessment answers; everything released is confirmed or written by the professional.
Safety check-in answers never appear anywhere; the Safety First paragraph never names which party alleged anything."""
import hashlib
import re
import uuid
from datetime import datetime

from bson import Binary
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from lens_v2 import BANNED_OUTCOME_RE, LABEL, _answers, _clip, _date, _now, _redacted, _resp, _short, auto_part2, part1, topics
from lens_v3_html import M, REPORT_CSS, VIEWS, build_report, page_metas, proposed_line, resolution_steps, set_menus, words
from lens_v3_pdf import render_pdf
from report_menus import load_menus

FORMAT = "lens_v3"
REPORT_NAME = "Legal Lens Report"
SOURCE_DEFS = {"coparenting": {"name": "Co-Parenting Assessment", "group": "CO-PARENTING ASSESSMENT (needs, concerns and communication)"},
               "medical": {"name": "Medical Needs Perspective", "group": "MEDICAL NEEDS (parents' perspectives, not medical evidence)", "health": True},
               "mental": {"name": "Mental Health Perspective", "group": "MENTAL HEALTH (parents' perspectives, not a clinical finding)", "health": True},
               "educational": {"name": "Educational Perspective", "group": "EDUCATIONAL"},
               "foundation": {"name": "Foundation Statement"}, "agreement": {"name": "Co-Parenting Agreement"}}
SOURCE_ORDER = ["coparenting", "medical", "mental", "educational", "foundation", "agreement"]
ASSESSMENT_SOURCES = ("coparenting", "medical", "mental", "educational")
SUBJECT_SOURCE = {"medical": "medical", "psychological": "mental", "education": "educational"}
AGREEMENT_PROVISIONS = ["Routine communication channel", "Transitions and exchanges", "Education and school information", "Medical appointments and health information",
                        "Child well-being and technology", "Review and update of the agreement", "Resolving future disagreements"]
CATEGORIES = {"aligned": "Aligned", "partly_aligned": "Partly aligned", "different": "Different", "one_parent": "One parent answered", "neither": "Neither answered"}
CAT_CODE = {"aligned": "al", "partly_aligned": "pa", "different": "df", "one_parent": "one", "neither": "nn"}
SECTIONS = [["sources", "Sources"], ["safety", "Safety First"], ["info", "Case and professional"], ["comparison", "Comparison (confirm every category)"], ["summary", "Agreements and conflicts"],
            ["findings", "Professional findings"], ["options", "Options and communication methods"], ["resources", "Professionals and resources"], ["child", "The child and the briefs"], ["issues", "Open issues, interviews and records"]]
LIMITS = {"findings": 250, "child": 60, "brief": 70, "note": 25, "agree": 6, "conflicts": 5, "issues": 6, "box": 170}
SELECT_SCALARS = ("nature", "safetyStatement", "methodsNote", "child")
PAGE_NAMES = ["Report page 1", "Report page 2", "Report page 3", "Report page 4", "Exhibit A page 1", "Exhibit A page 2"]


def _long(iso) -> str:
    try:
        d = datetime.strptime((iso or "")[:10], "%Y-%m-%d")
    except ValueError:
        return ""
    return f"{d:%B} {d.day}, {d.year}"


def _today() -> str:
    return _now()[:10]


def _initials(name: str) -> str:
    parts = [p for p in re.split(r"[\s,]+", (name or "").strip()) if p]
    if not parts:
        return ""
    if len(parts) == 1 and len(parts[0]) <= 4 and "." in parts[0]:
        return parts[0]
    return "".join(p[0].upper() + "." for p in parts[:2])


def _first(name: str) -> str:
    return (name or "").strip().split(" ")[0] if name else ""


def _subjects(doc: dict) -> list:
    return [s for s in (doc.get("subjects") or [doc.get("subject")]) if s]


def _src_of(subject: str) -> str:
    return SUBJECT_SOURCE.get(subject, "coparenting")


def _completion(doc: dict, role: str, ref: dict | None) -> tuple[str, bool]:
    done = _date(_resp(doc, role).get("completed_at"))
    if done:
        return _long(done), True
    deadline = (ref or {}).get("completion_deadline") or doc.get("completion_deadline")
    if deadline and _today() > str(deadline)[:10]:
        return "Not completed by the deadline", False
    return ("In progress" if ((doc.get("participants") or {}).get(role) or {}).get("accepted") else "Not started"), False


def sources_rows(doc: dict, ctx: dict, rep: dict) -> list:
    ref, reviewed = ctx.get("ref"), rep.get("reviewed") or {}
    requested = set(ref.get("requested_reports") or []) if ref else None
    present = list(dict.fromkeys(_src_of(s) for s in _subjects(doc)))
    rows = []
    for key in SOURCE_ORDER:
        d = SOURCE_DEFS[key]
        row = {"key": key, "name": d["name"], "group": d.get("group"), "health": d.get("health", False), "joint": None, "reviewed": _long(reviewed.get(key)) or "Not yet reviewed"}
        if key in ASSESSMENT_SOURCES:
            if key not in present:
                continue
            court_ok = requested is None or bool(requested & {"co_parenting", "general", "communication", "coparenting", "education", "educational", "medical", "psychological", "mental_health", "high_conflict"})
            row["a"], row["b"] = _completion(doc, "a", ref)[0], _completion(doc, "b", ref)[0]
        elif key == "foundation":
            court_ok = requested is None or "foundation" in requested
            shared = {r: (_resp(doc, r).get("foundation") or []) for r in ("a", "b")}
            if not court_ok and not (shared["a"] or shared["b"]):
                continue
            for r in ("a", "b"):
                row[r] = f"Approved {_long(shared[r][0].get('shared_at'))}".strip() if shared[r] else "Not shared"
        else:
            court_ok = requested is None or "agreement" in requested
            ag = ctx.get("agreement")
            if not ag and not (requested and "agreement" in requested):
                continue
            if ag:
                st = {r: _date((ag.get("responses") or {}).get(r, {}).get("completed_at")) for r in ("a", "b")}
                row["joint"] = f"Proposed {_long(_date(ag.get('created_at')))} · A {'approved ' + _long(st['a']) if st['a'] else 'reviewing'} · B {'approved ' + _long(st['b']) if st['b'] else 'reviewing'}"
            else:
                row["joint"] = "Not started"
            row["reviewed"] = f"Status as of {_long(_today())}"
        if not court_ok:
            row.update({"a": "Not selected by the Court", "b": "Not selected by the Court", "joint": "Not selected by the Court" if key == "agreement" else None})
        row["selectable"] = court_ok
        rows.append(row)
    return rows


def agreement_rows(ctx: dict) -> list:
    ag = ctx.get("agreement")
    if not ag:
        return []
    st = {r: bool(_date((ag.get("responses") or {}).get(r, {}).get("completed_at"))) for r in ("a", "b")}
    return [[p, "Approved" if st["a"] else "Reviewing", "Approved" if st["b"] else "Reviewing", "Both approved" if st["a"] and st["b"] else "Open"] for p in AGREEMENT_PROVISIONS]


def _ans_text(doc: dict, role: str, key: str, withheld: bool) -> tuple[str, str]:
    """(text, state) where state is answered / withheld / not_completed / no_answer."""
    if withheld or key in _redacted(doc, role):
        return "Not included", "withheld"
    if not _date(_resp(doc, role).get("completed_at")):
        return "not completed", "not_completed"
    a = str(_answers(doc, role).get(key) or "").strip()
    return (_short(a, 160), "answered") if a else ("no answer given", "no_answer")


def auto_rows(doc: dict, rep: dict) -> list:
    """Comparison rows: category from the alignment engine, a plain A/B summary (no keyword matching), overrides and confirmation from the professional."""
    tops, p2, over = topics(doc), auto_part2(doc), rep.get("rows") or {}
    primary = doc.get("subject") or (_subjects(doc) or [""])[0]
    multi = {}
    for t in tops:
        multi.setdefault(_src_of(t["key"].rpartition(":")[0] or primary), set()).add(t["key"].rpartition(":")[0] or primary)
    out = []
    for t in tops:
        subj = t["key"].rpartition(":")[0] or primary
        src, o = _src_of(subj), over.get(t["key"]) or {}
        wh = o.get("withheld") or {}
        a, sa = _ans_text(doc, "a", t["key"], wh.get("a", False))
        b, sb = _ans_text(doc, "b", t["key"], wh.get("b", False))
        cat_auto = (p2.get(t["key"]) or {}).get("category_auto") or "neither"
        if sa != "answered" and sb != "answered":
            cat_auto = "neither"
        elif sa != "answered" or sb != "answered":
            cat_auto = "one_parent"
        summary_auto = f"A: {a.rstrip('.')}. B: {b.rstrip('.')}."
        label = t["label"] if len(multi.get(src, ())) > 1 else t["label"].split(" · ")[-1]
        out.append({"key": t["key"], "src": src, "topic": label, "question": t["question"], "category_auto": cat_auto, "category": o.get("category") or cat_auto,
                    "summary_auto": summary_auto, "summary": o["summary"] if o.get("summary") is not None else summary_auto, "confirmed": bool(o.get("confirmed")), "withheld": {"a": bool(wh.get("a")), "b": bool(wh.get("b"))}})
    return out


def draft_lists(rows: list) -> dict:
    """First drafts for Exhibit A and page 4, kept short so the 170-word box limit holds; the professional rewrites them in their own words."""
    agree = [{"text": f"{r['topic']}: {_short(r['summary'], 80)}", "src": r["src"], "on": i < 4} for i, r in enumerate(r for r in rows if r["category"] == "aligned")]
    diff = [r for r in rows if r["category"] == "different"]
    conflicts = [{"issue": f"{r['topic']}.", "text": _short(r["summary"], 100), "status": "Open", "src": r["src"], "on": i < 3} for i, r in enumerate(diff)]
    issues = [{"issue": r["topic"], "step": "1 · Written proposal", "next": "", "on": i < LIMITS["issues"]} for i, r in enumerate(diff)]
    return {"agree": agree, "conflicts": conflicts, "issues": issues}


def safety_effective(doc: dict, ctx: dict, stored: dict) -> tuple[dict, dict]:
    f, ref = ctx.get("order") or {}, ctx.get("ref") or {}
    has_order = bool(f or ref)
    po_order = bool(f.get("protective_order") or ref.get("protective_order") or doc.get("protective_order"))
    # Safety screening content is never read into the report (fixed sentence only); completion is tracked separately for the finalize gate.
    s = {"alleged": bool(f.get("fv_alleged") or ref.get("family_violence_alleged") or doc.get("family_violence_alleged")) if has_order else bool(stored.get("alleged")),
         "noEvidence": bool(f.get("fv_no_evidence")) if has_order else bool(stored.get("noEvidence")),
         "notDetermined": bool(f.get("fv_not_determined")) if has_order else bool(stored.get("notDetermined")),
         "po": "in_effect" if po_order else (stored.get("po") if stored.get("po") in ("none", "pending", "expired", "in_effect") else "none"),
         "poCause": f.get("po_cause_number") or stored.get("poCause") or "", "poCourt": stored.get("poCourt") or "", "poExpires": _long(f.get("po_expires")) or stored.get("poExpires") or "",
         "stip": bool(stored.get("stip")), "stipSource": stored.get("stipSource") or "",
         "screening": "separate",  # identical for every case; never varies with any parent's disclosure or completion
         "screenDates": ""}
    return s, {"order": has_order, "po": po_order, "screening_done": all(((doc.get("safety_screenings") or {}).get(r) or {}).get("completed_at") for r in ("a", "b"))}


def default_selections(sources: list) -> dict:
    return {"sources": {s["key"]: bool(s["selectable"]) for s in sources}, "safety": {"po": "none", "poCause": "", "poCourt": "", "poExpires": "", "stip": False, "stipSource": ""},
            "nature": "", "safetyStatement": "", "options": {o["key"]: {"view": "not_proposed", "note": ""} for o in M("options")}, "biff": False, "clear": False, "builder": False, "methodsNote": "",
            "resources": {r["key"]: False for r in M("resources")}, "platform": {p["key"]: False for p in M("platform")}, "findings": {"obs": "", "con": "", "safety": "", "limits": ""}, "child": "", "briefs": {"A": "", "B": "", "child": ""}}


def info_prefill(doc: dict, ctx: dict) -> dict:
    pro, court, ref = ctx.get("pro") or {}, doc.get("court") or {}, ctx.get("ref") or {}
    prof = pro.get("profile") or {}
    cred = prof.get("credentials") or prof.get("pro_role") or ""
    lic = prof.get("license_number") or prof.get("bar_number") or ""
    appointed = _long((ctx.get("order") or {}).get("referral_date") or _date(ref.get("created_at")))
    line = ", ".join(x for x in (pro.get("name") or "", cred) if x) + (f" · License {lic}" if lic else "")
    dates = sorted(d for d in (_date(_resp(doc, r).get("completed_at")) for r in ("a", "b")) if d)
    return {"professional": line + (f" · appointed {appointed}" if appointed else ""), "signerLine": line, "scope": "",
            "court": " · ".join(x for x in (court.get("court_name") or "", court.get("cause_number") or "") if x), "childLine": _initials(doc.get("child_name") or ""), "childStage": "",
            "period": (f"{_long(dates[0])} – {_long(dates[-1])}" if len(dates) > 1 else _long(dates[0])) if dates else ""}


def new_report(doc: dict, ctx: dict, base: dict | None = None) -> dict:
    set_menus(ctx.get("menus"))
    now = _now()
    rep = {**(base or {}), "id": (base or {}).get("id") or str(uuid.uuid4()), "case_id": doc["id"], "professional_id": doc["professional_id"], "professional_name": (ctx.get("pro") or {}).get("name", ""),
           "format": FORMAT, "status": "draft", "version": (base or {}).get("version") or 1, "created_at": (base or {}).get("created_at") or now, "updated_at": now, "finalized_at": None, "attestation": None,
           "snapshot": None, "versions": (base or {}).get("versions") or [], "rows": {}, "reviewed": {}, "opened": [], "records": [], "not_available_extra": "", "screening_override": None, "pdf_sha256": None}
    rep["info"] = info_prefill(doc, ctx)
    rep["selections"] = default_selections(sources_rows(doc, ctx, rep))
    rep["lists"] = draft_lists(auto_rows(doc, rep))
    for k in ("part1_summary", "part2", "part3", "safety_notes", "fields", "research_base", "ai_drafts"):
        rep.pop(k, None)
    return rep


def case_data(doc: dict, ctx: dict, rep: dict, rows: list, sources: list) -> dict:
    info, parts = rep.get("info") or {}, doc.get("participants") or {}
    final = rep.get("status") in ("final", "submitted_to_court")
    date_iso = _date(rep.get("finalized_at")) if final and rep.get("finalized_at") else _today()
    comparison = {}
    for r in rows:
        comparison.setdefault(r["src"], []).append([r["topic"], CAT_CODE.get(r["category"], "nn"), r["summary"]])
    missing = [f"{s['name']} ({LABEL[r]})" for s in sources if s["key"] in ASSESSMENT_SOURCES for r in ("a", "b") if s.get(r) and not re.match(r"^[A-Z][a-z]+ \d", s[r]) and s[r] != "Not selected by the Court"]
    not_available = "; ".join(x for x in missing + [rep.get("not_available_extra") or ""] if x)
    att = rep.get("attestation") or {}
    names = {r: (parts.get(r) or {}).get("name") or LABEL[r] for r in ("a", "b")}
    lists = rep.get("lists") or {}
    return {"sample": False, "name": f"In the interest of {info.get('childLine') or _initials(doc.get('child_name') or '')}, a child".replace("  ", " "),
            "court": info.get("court") or "", "parents": {"A": {"name": names["a"], "first": _first(names["a"])}, "B": {"name": names["b"], "first": _first(names["b"])}},
            "childLine": info.get("childLine") or "", "childStage": info.get("childStage") or "", "professional": info.get("professional") or "", "scope": info.get("scope") or "", "period": info.get("period") or "",
            "version": f"{'Final' if final else 'Draft'}, version {rep.get('version', 1)}", "date": _long(date_iso), "dateIso": date_iso,
            "signer": att.get("name") or "", "signerLine": info.get("signerLine") or "",
            "sources": [{k: s.get(k) for k in ("key", "name", "a", "b", "joint", "reviewed", "group", "health")} for s in sources],
            "records": [{"item": r.get("item", ""), "detail": r.get("detail", ""), "reviewed": r.get("reviewed", "")} for r in rep.get("records") or []],
            "notAvailable": not_available or "None", "comparison": comparison, "agreementRows": agreement_rows(ctx),
            "agree": [{"text": a.get("text", ""), "src": a.get("src", "")} for a in lists.get("agree") or []],
            "conflicts": [{"issue": c.get("issue", ""), "text": c.get("text", ""), "status": c.get("status", "Open"), "src": c.get("src", "")} for c in lists.get("conflicts") or []],
            "openIssues": [{"issue": i.get("issue", ""), "step": i.get("step", ""), "next": i.get("next", "")} for i in lists.get("issues") or []]}


def effective_selections(doc: dict, ctx: dict, rep: dict, sources: list) -> tuple[dict, dict]:
    st = rep.get("selections") or {}
    safety, locks = safety_effective(doc, ctx, st.get("safety") or {})
    lists = rep.get("lists") or {}
    S = {**default_selections(sources), **st, "safety": safety, "agree": [bool(a.get("on")) for a in lists.get("agree") or []],
         "conflicts": [bool(c.get("on")) for c in lists.get("conflicts") or []], "issues": [bool(i.get("on")) for i in lists.get("issues") or []]}
    S["sources"] = {s["key"]: bool((st.get("sources") or {}).get(s["key"], s["selectable"])) and s["selectable"] for s in sources}
    return S, locks


def counts(S: dict, C: dict) -> dict:
    f, b = S.get("findings") or {}, S.get("briefs") or {}
    on_agree = [a for a, on in zip(C["agree"], S["agree"]) if on]
    on_conf = [c for c, on in zip(C["conflicts"], S["conflicts"]) if on]
    box = words(S.get("nature")) + words(S.get("safetyStatement")) + words(S.get("methodsNote")) + sum(words(a["text"]) for a in on_agree) + sum(words(c["issue"]) + words(c["text"]) for c in on_conf)
    return {"findings": sum(words(f.get(k)) for k in ("obs", "con", "safety", "limits")), "child": words(S.get("child")), "briefA": words(b.get("A")), "briefB": words(b.get("B")), "briefChild": words(b.get("child")),
            "notes": {o["key"]: words((S["options"].get(o["key"]) or {}).get("note")) for o in M("options")}, "box": box, "agree": len(on_agree), "conflicts": len(on_conf), "issues": sum(1 for x in S["issues"] if x)}


def problems(rep: dict, C: dict, S: dict, fits: list, rows: list, cnt: dict, locks: dict | None = None) -> list:
    out = [f"{PAGE_NAMES[i]} is over the page limit ({f}%). Shorten the text; type is never reduced below 8.5 pt." for i, f in enumerate(fits) if f > 100]
    if cnt["findings"] > LIMITS["findings"]:
        out.append(f"Professional findings: {cnt['findings']} words (maximum {LIMITS['findings']}).")
    if cnt["child"] > LIMITS["child"]:
        out.append(f"The child paragraph: {cnt['child']} words (maximum {LIMITS['child']}).")
    for k, lbl in (("briefA", "Parent A's brief"), ("briefB", "Parent B's brief"), ("briefChild", "The child's brief")):
        if cnt[k] > LIMITS["brief"]:
            out.append(f"{lbl}: {cnt[k]} words (maximum {LIMITS['brief']}).")
    over = [o["name"] for o in M("options") if cnt["notes"][o["key"]] > LIMITS["note"]]
    if over:
        out.append(f"Option \"Why\" over {LIMITS['note']} words: {', '.join(over)}.")
    for k, lbl in (("agree", "agree bullets"), ("conflicts", "conflict bullets"), ("issues", "open issues")):
        if cnt[k] > LIMITS[k]:
            out.append(f"Exhibit A / page 4: {cnt[k]} {lbl} selected (maximum {LIMITS[k]}).")
    if cnt["box"] > LIMITS["box"]:
        out.append(f"Exhibit A summary box: {cnt['box']} words (maximum {LIMITS['box']}).")
    if not (S.get("safetyStatement") or "").strip():
        out.append("Exhibit A: the safety statement is required.")
    f = S.get("findings") or {}
    for k, lbl in (("obs", "Observations"), ("con", "Conclusions")):
        if not (f.get(k) or "").strip():
            out.append(f"Professional findings: {lbl} is required.")
    if not (C.get("scope") or "").strip():
        out.append("Case and professional: the scope of the appointment is required.")
    if not (C.get("professional") or "").strip():
        out.append("Case and professional: the appointed professional line is required.")
    unopened = [lbl for k, lbl in SECTIONS if k not in (rep.get("opened") or [])]
    if unopened:
        out.append("Open every builder section before finalizing: " + ", ".join(unopened) + ".")
    pending = sum(1 for r in rows if S["sources"].get(r["src"]) and not r["confirmed"])
    if pending:
        out.append(f"Comparison: confirm every category ({pending} remaining).")
    if not (locks or {}).get("screening_done", True) and not (rep.get("screening_override") or {}).get("reason"):
        out.append("Safety screening is not completed for both parents. Finalize is blocked unless you record an override reason.")
    body = " ".join(str(f.get(k) or "") for k in ("obs", "con", "safety", "limits")) + " " + str(S.get("child") or "") + " " + " ".join(str(v or "") for v in (S.get("briefs") or {}).values())
    if BANNED_OUTCOME_RE.search(body):
        out.append("Wording: the report must not recommend custody or conservatorship outcomes. Rephrase as observations and options.")
    open_fixes = [c for c in rep.get("corrections") or [] if c.get("status") == "open"]
    if open_fixes:
        out.append(f"Parent correction requests: {len(open_fixes)} open. Mark each one applied or declined (with a note) before signing.")
    return out


def corrections_view(rep: dict, doc: dict, role: str | None = None) -> list:
    """Correction requests parents made about their own Part 1 statement; a parent only ever sees their own."""
    tops = {t["key"]: (t.get("label") or t.get("topic") or t.get("question") or t["key"]) for t in topics(doc)}
    out = []
    for c in rep.get("corrections") or []:
        if role and c.get("role") != role:
            continue
        out.append({**c, "parent": LABEL.get(c.get("role"), ""), "topic": tops.get(c.get("key"), c.get("key"))})
    return out


def _strip_tags(h: str) -> str:
    return re.sub(r"<[^>]+>", "", h or "")


def court_summary_v3(rep: dict, C: dict, S: dict, rows: list) -> dict:
    set_menus((rep.get("snapshot") or {}).get("menus"))
    f = S.get("findings") or {}
    cats = [r["category"] for r in rows if S["sources"].get(r["src"])]
    return {"format": FORMAT, "version": rep.get("version"), "finalized_at": rep.get("finalized_at"), "sha256": rep.get("pdf_sha256"), "parent_names": {"a": C["parents"]["A"]["name"], "b": C["parents"]["B"]["name"]},
            "counts": {k: cats.count(k) for k in CATEGORIES}, "topics": [{"label": r["topic"], "cat": r["category"], "category": CATEGORIES.get(r["category"], "")} for r in rows if S["sources"].get(r["src"])],
            "conclusions": f.get("con", ""), "court_summary": f.get("con", ""), "observations": f.get("obs", ""), "safety": f.get("safety", ""), "limits": f.get("limits", ""),
            "proposed": _strip_tags(proposed_line(C, S)), "open_issues": [i["issue"] for i, on in zip(C["openIssues"], S["issues"]) if on][:6], "scope": C.get("scope", ""), "period": C.get("period", ""),
            "role": C.get("professional", ""), "attestation": rep.get("attestation"), "pages": 6}


def statement_bridge_v3(rep: dict, C: dict, S: dict, sources: list, prev: dict | None) -> dict:
    f = S.get("findings") or {}
    return {"role": C.get("professional", ""), "role_basis": C.get("scope", ""), "process_summary": "Sources reviewed: " + "; ".join(s["name"] for s in sources if S["sources"].get(s["key"])),
            "observations": f.get("obs", ""), "alignment_summary": f.get("con", ""), "further_attention": "; ".join(i["issue"] for i, on in zip(C["openIssues"], S["issues"]) if on),
            "next_steps": _strip_tags(proposed_line(C, S)), "safety_considerations": f.get("safety", ""), "alignment_areas": "", "partial_alignment": "", "resources_considered": "", "current_status": "",
            "materials_reviewed": [s["name"] for s in sources if S["sources"].get(s["key"])], "level_change_note": "", "level_changed_from": None, "status": "ready", "updated_at": _now(),
            "version": ((prev or {}).get("version") or 0) + 1, "source": FORMAT}


class ActionIn(BaseModel):
    action: str
    selections: dict | None = None
    info: dict | None = None
    key: str | None = None
    category: str | None = None
    summary: str | None = None
    confirmed: bool | None = None
    parent: str | None = None
    on: bool | None = None
    lists: dict | None = None
    records: list | None = None
    not_available_extra: str | None = None
    correction_id: str | None = None
    resolution: str | None = None
    note: str | None = None
    section: str | None = None
    reason: str | None = None
    confirm: bool = False
    name: str | None = None


def _deep_text(d: dict, keys: tuple, n: int) -> dict:
    return {k: _clip(d.get(k), n) for k in keys if k in d}


def part1_withheld(doc: dict, rep: dict) -> dict:
    """Part 1 of the detailed record: the parent's own redactions plus the professional's per-row withholdings (both print 'Not included')."""
    out = {}
    for role in ("a", "b"):
        p = part1(doc, role)
        for key, row in p.items():
            if ((rep.get("rows") or {}).get(key) or {}).get("withheld", {}).get(role):
                p[key] = [{**row[0], "answer": None, "missing": "not_included"}]
        out[role] = p
    return out


class LensV3Store:
    def __init__(self, db, log_event):
        self.db, self.log_event = db, log_event

    async def own_case(self, rid: str, user: dict) -> dict:
        from legal_lens import _lens_case_query
        doc = await self.db.joint_reports.find_one(_lens_case_query(rid, user), {"_id": 0})
        if not doc:
            raise HTTPException(status_code=404, detail="Case not found")
        return doc

    async def context(self, doc: dict) -> dict:
        pro = await self.db.users.find_one({"_id": doc["professional_id"]}, {"_id": 0, "name": 1, "profile": 1, "email": 1})
        ref = await self.db.court_referrals.find_one({"id": doc["court_referral_id"]}, {"_id": 0}) if doc.get("court_referral_id") else None
        order = await self.db.referral_orders.find_one({"case_id": ref["id"], "status": {"$in": ["signed", "filed"]}}, {"_id": 0, "fields": 1}) if ref else None
        if order is None and ref:
            order = await self.db.referral_orders.find_one({"case_id": ref["id"]}, {"_id": 0, "fields": 1}, sort=[("created_at", -1)])
        emails = {str(((doc.get("participants") or {}).get(r) or {}).get("email") or "").lower() for r in ("a", "b")} - {""}
        agreement = None
        if emails:
            async for ag in self.db.joint_reports.find({"kind": "agreement", "professional_id": doc["professional_id"]}, {"_id": 0, "id": 1, "participants": 1, "responses": 1, "created_at": 1, "status": 1}).sort("created_at", -1):
                if {str(((ag.get("participants") or {}).get(r) or {}).get("email") or "").lower() for r in ("a", "b")} == emails:
                    agreement = ag
                    break
        return {"pro": pro, "ref": ref, "order": (order or {}).get("fields") or {}, "agreement": agreement, "menus": await load_menus(self.db)}

    async def get_or_create(self, doc: dict, user: dict) -> dict:
        rep = await self.db.professional_reports.find_one({"case_id": doc["id"]}, {"_id": 0})
        if rep and rep.get("format") == FORMAT:
            return rep
        if rep and rep.get("status") in ("final", "submitted_to_court"):
            return rep  # earlier format, locked
        fresh = new_report(doc, await self.context(doc), rep)
        if rep:
            await self.db.professional_reports.replace_one({"case_id": doc["id"]}, fresh)
        else:
            await self.db.professional_reports.insert_one({**fresh})
        await self.log_event(doc["id"], "LEGAL_LENS_REPORT_CREATED (Report Builder)", user)
        return fresh

    def assemble(self, doc: dict, ctx: dict, rep: dict) -> dict:
        """Everything derived from the case + the professional's builder state, rendered once (pages + fit)."""
        set_menus(ctx.get("menus"))
        sources = sources_rows(doc, ctx, rep)
        rows = auto_rows(doc, rep)
        S, locks = effective_selections(doc, ctx, rep, sources)
        C = case_data(doc, ctx, rep, rows, sources)
        pages = build_report(C, S)
        metas = page_metas(C)
        pdf, fits = render_pdf(pages["report"] + pages["exhibit"], metas)
        cnt = counts(S, C)
        return {"sources": sources, "rows": rows, "S": S, "locks": locks, "C": C, "pages": pages, "metas": metas, "pdf": pdf, "fits": fits, "counts": cnt, "problems": problems(rep, C, S, fits, rows, cnt, locks)}

    async def view(self, rep: dict, doc: dict, ctx: dict | None = None) -> dict:
        from legal_lens import readiness
        case = {"id": doc["id"], "case_code": doc.get("case_code"), "child_name": doc.get("child_name"), "subject_label": doc.get("subject_label"), "court_referred": bool(doc.get("court_referral_id"))}
        if rep.get("format") != FORMAT:
            return {"legacy": True, "format": rep.get("format") or "legacy", "status": rep.get("status"), "version": rep.get("version", 1), "finalized_at": rep.get("finalized_at"), "readiness": readiness(doc), "case": case}
        ctx = ctx or await self.context(doc)
        final = rep.get("status") in ("final", "submitted_to_court")
        if final and rep.get("snapshot"):
            snap = rep["snapshot"]
            set_menus(snap.get("menus"))
            a = {"sources": snap["sources"], "rows": snap["rows"], "S": snap["S"], "locks": {}, "C": snap["C"], "pages": snap["pages"], "metas": snap["metas"], "fits": snap["fits"], "counts": counts(snap["S"], snap["C"]), "problems": []}
        else:
            a = self.assemble(doc, ctx, rep)
        return {"format": FORMAT, "status": rep["status"], "version": rep["version"], "finalized_at": rep.get("finalized_at"), "attestation": rep.get("attestation"), "pdf_sha256": rep.get("pdf_sha256"),
                "delivery": rep.get("delivery"), "case": case, "readiness": readiness(doc), "caseData": a["C"], "selections": a["S"], "locks": a["locks"], "sources": a["sources"], "rows": a["rows"],
                "lists": rep.get("lists") or {}, "records": rep.get("records") or [], "not_available_extra": rep.get("not_available_extra") or "", "info": rep.get("info") or {},
                "pages": a["pages"], "metas": a["metas"], "fits": a["fits"], "css": REPORT_CSS, "counts": a["counts"], "limits": LIMITS, "problems": a["problems"], "opened": rep.get("opened") or [],
                "sections": SECTIONS, "menus": {"options": M("options"), "views": VIEWS, "resources": [r for r in M("resources") if r.get("verified")], "platform": M("platform"), "categories": CATEGORIES},
                "screening_override": rep.get("screening_override"), "corrections": corrections_view(rep, doc), "versions": [{k: v.get(k) for k in ("version", "finalized_at", "legacy", "format", "sha256")} for v in rep.get("versions") or []]}

    async def apply(self, rep: dict, doc: dict, body: ActionIn, user: dict) -> dict:
        ctx = await self.context(doc)
        set_menus(ctx.get("menus"))
        if rep.get("format") != FORMAT:
            if body.action != "new_version":
                raise HTTPException(status_code=409, detail="This report was finalized in an earlier format and is locked. Start a new version to use the Legal Lens Report builder.")
            now = _now()
            await self.db.professional_reports_archive.insert_one({**rep, "archived_at": now, "archive_reason": "superseded by a Legal Lens Report (Report Builder) version"})
            fresh = new_report(doc, ctx, {"id": rep["id"], "created_at": rep.get("created_at"), "version": (rep.get("version") or 1) + 1,
                                          "versions": (rep.get("versions") or []) + [{"version": rep.get("version") or 1, "finalized_at": rep.get("finalized_at"), "legacy": True, "format": rep.get("format") or "legacy", "archived_at": now}]})
            await self.db.professional_reports.replace_one({"case_id": doc["id"]}, fresh)
            await self.log_event(doc["id"], "LEGAL_LENS_NEW_VERSION (Report Builder; earlier version archived)", user)
            return fresh
        final = rep["status"] in ("final", "submitted_to_court")
        if body.action == "new_version":
            if not final:
                raise HTTPException(status_code=400, detail="The current version is still a draft")
            upd = {"status": "draft", "version": rep["version"] + 1, "finalized_at": None, "attestation": None, "snapshot": None, "pdf_sha256": None, "delivery": None, "opened": [],
                   "rows": {k: {**r, "confirmed": False} for k, r in (rep.get("rows") or {}).items()},
                   "versions": (rep.get("versions") or []) + [{"version": rep["version"], "finalized_at": rep.get("finalized_at"), "attestation": rep.get("attestation"), "sha256": rep.get("pdf_sha256"), "pdf_sha256": rep.get("pdf_sha256"), "format": FORMAT, "snapshot": rep.get("snapshot"), "delivery": rep.get("delivery")}]}
            return await self._save(rep, doc, user, upd, "LEGAL_LENS_NEW_VERSION", statement_status="draft")
        if final:
            raise HTTPException(status_code=409, detail=f"Version {rep['version']} is final and locked. Start a new version to make changes.")
        handler = {"set_selections": self._set_selections, "set_info": self._set_info, "set_row": self._set_row, "withhold": self._withhold, "set_lists": self._set_lists, "set_records": self._set_records,
                   "open_section": self._open_section, "screening_override": self._screening_override, "resolve_correction": self._resolve_correction, "finalize": self._finalize}.get(body.action)
        if not handler:
            raise HTTPException(status_code=400, detail="Unknown action")
        return await handler(rep, doc, ctx, body, user)

    async def _resolve_correction(self, rep, doc, ctx, body: ActionIn, user):
        """The professional answers a parent's correction request: applied (statement/comparison updated) or declined, always with a note."""
        if body.resolution not in ("applied", "declined"):
            raise HTTPException(status_code=400, detail="Resolution must be 'applied' or 'declined'.")
        note = _clip(body.note, 600)
        if len(note.split()) < 3:
            raise HTTPException(status_code=400, detail="Write a short note for the parent (at least three words).")
        items = list(rep.get("corrections") or [])
        idx = next((i for i, c in enumerate(items) if c.get("id") == body.correction_id), None)
        if idx is None or items[idx].get("status") != "open":
            raise HTTPException(status_code=404, detail="Open correction request not found")
        items[idx] = {**items[idx], "status": body.resolution, "resolution_note": note, "resolved_at": _now(), "resolved_by": user.get("name", "")}
        return await self._save(rep, doc, user, {"corrections": items}, f"LEGAL_LENS_CORRECTION_{body.resolution.upper()}")

    async def request_correction(self, rid: str, user: dict, key: str, note: str) -> dict:
        """A parent asks for a correction to their own Part 1 statement (only while the report is a draft)."""
        from joint_helpers import get_joint_report_doc, report_role
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=403, detail="Only a parent on this case can review their statement")
        rep = await self.db.professional_reports.find_one({"case_id": rid}, {"_id": 0})
        if not rep or rep.get("format") != FORMAT:
            raise HTTPException(status_code=404, detail="The professional has not started the Legal Lens Report yet")
        if rep.get("status") != "draft":
            raise HTTPException(status_code=409, detail="The report is already signed. Corrections now need a new version; contact the professional.")
        if key not in part1(doc, role):
            raise HTTPException(status_code=400, detail="That statement item is not part of your Part 1")
        note = _clip(note, 1500)
        if len(note.split()) < 3:
            raise HTTPException(status_code=400, detail="Describe the correction in at least three words.")
        items = list(rep.get("corrections") or [])
        if any(c.get("role") == role and c.get("key") == key and c.get("status") == "open" for c in items):
            raise HTTPException(status_code=409, detail="You already have an open request for this item")
        items.append({"id": uuid.uuid4().hex[:12], "role": role, "key": key, "note": note, "status": "open", "created_at": _now()})
        await self.db.professional_reports.update_one({"case_id": rid}, {"$set": {"corrections": items, "updated_at": _now()}})
        await self.log_event(rid, "LEGAL_LENS_CORRECTION_REQUESTED", user)
        await self._notify_pro(doc, role)
        return corrections_view({**rep, "corrections": items}, doc, role)

    async def _notify_pro(self, doc: dict, role: str) -> None:
        try:
            from email_utils import send_email_detailed
            pro = await self.db.users.find_one({"_id": doc.get("professional_id") or doc.get("created_by")}, {"email": 1})
            if pro and pro.get("email"):
                await send_email_detailed(to=pro["email"], subject=f"Correction requested - Legal Lens Report {doc.get('case_code') or ''}".strip(),
                                          html=f"<p>{LABEL[role]} on case {doc.get('case_code') or doc['id'][:8]} asked for a correction to their Part 1 statement. Open the Report Builder to apply or decline it before signing.</p>",
                                          case_id=doc["id"], kind="legal_report_correction", to_role="Professional")
        except Exception:  # never block the parent's request on email
            pass

    async def _save(self, rep: dict, doc: dict, user: dict, upd: dict, event: str, statement_status: str | None = None) -> dict:
        upd["updated_at"] = _now()
        await self.db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": upd})
        if statement_status and doc.get("professional_statement"):
            await self.db.joint_reports.update_one({"id": doc["id"]}, {"$set": {"professional_statement.status": statement_status}})
        await self.log_event(doc["id"], event, user)
        return {**rep, **upd}

    async def _set_selections(self, rep, doc, ctx, body: ActionIn, user):
        src, cur = body.selections or {}, {**(rep.get("selections") or {})}
        sources = sources_rows(doc, ctx, rep)
        _, locks = safety_effective(doc, ctx, cur.get("safety") or {})
        if "sources" in src:
            ok = {s["key"] for s in sources if s["selectable"]}
            cur["sources"] = {**(cur.get("sources") or {}), **{k: bool(v) for k, v in src["sources"].items() if k in ok}}
        if "safety" in src:
            sf, allowed = src["safety"] or {}, {**(cur.get("safety") or {})}
            if not locks["order"]:
                allowed.update({k: bool(sf[k]) for k in ("alleged", "noEvidence", "notDetermined") if k in sf})
            if not locks["po"] and sf.get("po") in ("none", "in_effect", "pending", "expired"):
                allowed["po"] = sf["po"]
            allowed.update(_deep_text(sf, ("poCause", "poCourt", "poExpires", "stipSource"), 160))
            if "stip" in sf:
                allowed["stip"] = bool(sf["stip"])
            cur["safety"] = allowed
        cur.update(_deep_text(src, SELECT_SCALARS, 2500))
        for k in ("biff", "clear", "builder"):
            if k in src:
                cur[k] = bool(src[k])
        if "options" in src:
            views = {v for v, _ in VIEWS}
            opts = {**(cur.get("options") or {})}
            for o in M("options"):
                if o["key"] in (src["options"] or {}):
                    v = src["options"][o["key"]] or {}
                    opts[o["key"]] = {"view": v.get("view") if v.get("view") in views else (opts.get(o["key"]) or {}).get("view", "not_proposed"), "note": _clip(v.get("note", (opts.get(o["key"]) or {}).get("note")), 400)}
            cur["options"] = opts
        if "resources" in src:
            cur["resources"] = {**(cur.get("resources") or {}), **{r["key"]: bool((src["resources"] or {}).get(r["key"])) for r in M("resources") if r["key"] in (src["resources"] or {}) and r.get("verified")}}
        if "platform" in src:
            cur["platform"] = {**(cur.get("platform") or {}), **{p["key"]: bool((src["platform"] or {}).get(p["key"])) for p in M("platform") if p["key"] in (src["platform"] or {})}}
        if "findings" in src:
            cur["findings"] = {**(cur.get("findings") or {}), **_deep_text(src["findings"] or {}, ("obs", "con", "safety", "limits"), 4000)}
        if "briefs" in src:
            cur["briefs"] = {**(cur.get("briefs") or {}), **_deep_text(src["briefs"] or {}, ("A", "B", "child"), 1200)}
        return await self._save(rep, doc, user, {"selections": cur}, "LEGAL_LENS_BUILDER_SAVED")

    async def _set_info(self, rep, doc, ctx, body: ActionIn, user):
        info = {**(rep.get("info") or {}), **_deep_text(body.info or {}, ("professional", "signerLine", "scope", "court", "childLine", "childStage", "period"), 600)}
        return await self._save(rep, doc, user, {"info": info}, "LEGAL_LENS_INFO_SAVED")

    def _row_key(self, doc, key):
        if key not in {t["key"] for t in topics(doc)}:
            raise HTTPException(status_code=400, detail="Unknown topic")
        return key

    async def _set_row(self, rep, doc, ctx, body: ActionIn, user):
        k = self._row_key(doc, body.key)
        rows, cur = {**(rep.get("rows") or {})}, {**((rep.get("rows") or {}).get(body.key) or {})}
        if body.category is not None:
            if body.category not in CATEGORIES:
                raise HTTPException(status_code=400, detail="Unknown category")
            cur["category"] = body.category
        if body.summary is not None:
            cur["summary"] = _clip(body.summary, 700)
        if body.confirmed is not None:
            cur["confirmed"] = bool(body.confirmed)
        rows[k] = cur
        upd = {"rows": rows}
        if body.confirmed:
            src = _src_of(k.rpartition(":")[0] or doc.get("subject") or "")
            upd["reviewed"] = {**(rep.get("reviewed") or {}), src: (rep.get("reviewed") or {}).get(src) or _today()}
        return await self._save(rep, doc, user, upd, "LEGAL_LENS_CATEGORY_CONFIRMED" if body.confirmed else "LEGAL_LENS_ROW_EDITED")

    async def _withhold(self, rep, doc, ctx, body: ActionIn, user):
        k = self._row_key(doc, body.key)
        if body.parent not in LABEL:
            raise HTTPException(status_code=400, detail="parent must be a or b")
        rows = {**(rep.get("rows") or {})}
        cur = {**(rows.get(k) or {})}
        cur["withheld"] = {**(cur.get("withheld") or {}), body.parent: bool(body.on)}
        cur["summary"] = None  # the summary is re-drafted from the remaining answer
        cur["confirmed"] = False
        rows[k] = cur
        return await self._save(rep, doc, user, {"rows": rows}, f"LEGAL_LENS_ANSWER_{'WITHHELD' if body.on else 'RESTORED'} ({LABEL[body.parent]}, {k})")

    async def _set_lists(self, rep, doc, ctx, body: ActionIn, user):
        src, lists = body.lists or {}, {**(rep.get("lists") or {})}
        if "agree" in src:
            lists["agree"] = [{"text": _clip(a.get("text"), 300), "src": _clip(a.get("src"), 20), "on": bool(a.get("on", True))} for a in (src["agree"] or [])[:20]]
        if "conflicts" in src:
            lists["conflicts"] = [{"issue": _clip(c.get("issue"), 200), "text": _clip(c.get("text"), 400), "status": _clip(c.get("status"), 60) or "Open", "src": _clip(c.get("src"), 20), "on": bool(c.get("on", True))} for c in (src["conflicts"] or [])[:20]]
        if "issues" in src:
            lists["issues"] = [{"issue": _clip(i.get("issue"), 300), "step": _clip(i.get("step"), 60), "next": _clip(i.get("next"), 300), "on": bool(i.get("on", True))} for i in (src["issues"] or [])[:20]]
        return await self._save(rep, doc, user, {"lists": lists}, "LEGAL_LENS_LISTS_SAVED")

    async def _set_records(self, rep, doc, ctx, body: ActionIn, user):
        upd = {}
        if body.records is not None:
            upd["records"] = [{"item": _clip(r.get("item"), 160), "detail": _clip(r.get("detail"), 300), "reviewed": _clip(r.get("reviewed"), 80)} for r in body.records[:12] if isinstance(r, dict)]
        if body.not_available_extra is not None:
            upd["not_available_extra"] = _clip(body.not_available_extra, 400)
        return await self._save(rep, doc, user, upd, "LEGAL_LENS_RECORDS_SAVED")

    async def _open_section(self, rep, doc, ctx, body: ActionIn, user):
        if body.section not in {k for k, _ in SECTIONS} | {"fixes"}:
            raise HTTPException(status_code=400, detail="Unknown section")
        opened = list(dict.fromkeys((rep.get("opened") or []) + [body.section]))
        upd = {"opened": opened}
        if body.section == "sources":
            today = _today()
            upd["reviewed"] = {**{k: today for k in ("foundation", "agreement")}, **(rep.get("reviewed") or {})}
        return await self._save(rep, doc, user, upd, f"LEGAL_LENS_SECTION_OPENED ({body.section})")

    async def _screening_override(self, rep, doc, ctx, body: ActionIn, user):
        reason = _clip(body.reason, 600)
        if not reason:
            raise HTTPException(status_code=400, detail="Enter the reason for finalizing without a completed safety screening.")
        return await self._save(rep, doc, user, {"screening_override": {"reason": reason, "at": _now(), "by": user.get("name", "")}}, "LEGAL_LENS_SCREENING_OVERRIDE (logged)")

    async def _finalize(self, rep, doc, ctx, body: ActionIn, user):
        name = _clip(body.name, 120)
        a = self.assemble(doc, ctx, rep)
        probs = a["problems"] + ([] if body.confirm else ["Tick the box to confirm the professional's verification."]) + ([] if name else ["Type your full name to sign."])
        if probs:
            raise HTTPException(status_code=400, detail=" ".join(probs))
        now = _now()
        signed = {**rep, "status": "final", "finalized_at": now, "attestation": {"name": name, "at": now}}
        a = self.assemble(doc, ctx, signed)  # re-render with the signature and the final date
        sha = hashlib.sha256(a["pdf"]).hexdigest()
        snapshot = {"C": a["C"], "S": a["S"], "rows": a["rows"], "sources": a["sources"], "pages": a["pages"], "metas": a["metas"], "fits": a["fits"], "part1": part1_withheld(doc, rep), "topics": topics(doc), "menus": {k: M(k) for k in ("options", "resources", "platform")}}
        await self.db.legal_report_files.insert_one({"id": str(uuid.uuid4()), "case_id": doc["id"], "report_id": rep["id"], "version": rep["version"], "pdf": Binary(a["pdf"]), "sha256": sha, "created_at": now})
        upd = {"status": "final", "finalized_at": now, "attestation": {"name": name, "at": now}, "snapshot": snapshot, "pdf_sha256": sha}
        saved = await self._save(rep, doc, user, upd, f"LEGAL_LENS_REPORT_FINALIZED (version {rep['version']}, SHA-256 {sha[:12]}…)")
        await self.db.joint_reports.update_one({"id": doc["id"]}, {"$set": {"professional_statement": statement_bridge_v3(saved, a["C"], a["S"], a["sources"], doc.get("professional_statement"))}})
        delivery = await self.deliver(doc, saved, a["C"], a["pdf"], user)
        await self.db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": {"delivery": delivery}})
        return {**saved, "delivery": delivery}

    async def deliver(self, doc: dict, rep: dict, C: dict, pdf: bytes, user: dict) -> dict:
        """Court and both parties at the same time: the PDF attached + in-app download. Failures are recorded, never block the finalize."""
        from email_utils import send_email_detailed
        from html import escape
        court, parts = doc.get("court") or {}, doc.get("participants") or {}
        targets = [("Court", court.get("judge_email"))] + [(LABEL[r].replace("Parent ", "Parent "), (parts.get(r) or {}).get("email")) for r in ("a", "b")]
        fname = f"Legal-Lens-Report-{doc.get('case_code') or doc['id'][:8]}-v{rep['version']}.pdf"
        subject = f"Legal Lens Report - {C['name']} (Final, version {rep['version']})"
        results = []
        for role, to in targets:
            if not to:
                results.append({"to_role": role, "status": "no_address"})
                continue
            html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
                    f"<p>The appointed professional, {escape(user.get('name', ''))}, has finalized the Legal Lens Report for {escape(C['name'])} (version {rep['version']}, {escape(C['date'])}).</p>"
                    "<p>The report (4 pages) with Exhibit A (2 pages) is attached as one PDF. It was released to the Court and both parties at the same time. "
                    f"SHA-256: <code>{rep.get('pdf_sha256', '')[:16]}…</code></p>"
                    "<p>Parts 1 and 2 of the detailed record (what each parent reported and how the answers compare) can be opened in SA CoParents Align.</p></td></tr></table>")
            try:
                _pid, provider = await send_email_detailed(to=to, subject=subject, html=html, case_id=doc["id"], kind="legal_report_release", to_role=role, attachments=[{"filename": fname, "content": pdf}])
                results.append({"to_role": role, "status": "sent" if provider != "skipped" else "skipped", "provider": provider, "at": _now()})
            except Exception as exc:  # delivery problems are shown to the professional, never hidden
                results.append({"to_role": role, "status": "failed", "error": str(exc)[:200], "at": _now()})
        return {"released_at": _now(), "recipients": results}

    async def stored_pdf(self, rid: str, version: int | None = None) -> dict | None:
        q = {"case_id": rid, **({"version": version} if version else {})}
        return await self.db.legal_report_files.find_one(q, {"_id": 0}, sort=[("version", -1)])


async def _noop(*_a, **_k):
    return None


def _pdf_response(content: bytes, filename: str, inline: bool = False) -> Response:
    return Response(content=content, media_type="application/pdf", headers={"Content-Disposition": f'{"inline" if inline else "attachment"}; filename="{filename}"'})


async def draft_pdf_for_court(db, doc: dict, rep: dict | None) -> tuple[bytes, dict]:
    """Draft Legal Lens PDF + court summary for a packet preview only — never stored, never marks anything submitted."""
    s = LensV3Store(db, None)
    ctx = await s.context(doc)
    rep = rep if rep and rep.get("format") == FORMAT else new_report(doc, ctx, rep)
    a = s.assemble(doc, ctx, rep)
    return a["pdf"], court_summary_v3(rep, a["C"], a["S"], a["rows"])


def build_router(db, get_current_user, log_event) -> APIRouter:
    r, s = APIRouter(), LensV3Store(db, log_event)

    @r.get("/cases/{rid}/legal-report")
    async def get_report(rid: str, user=Depends(get_current_user)):
        doc = await s.own_case(rid, user)
        return await s.view(await s.get_or_create(doc, user), doc)

    @r.post("/cases/{rid}/legal-report/action")
    async def act(rid: str, body: ActionIn, user=Depends(get_current_user)):
        doc = await s.own_case(rid, user)
        rep = await s.apply(await s.get_or_create(doc, user), doc, body, user)
        if body.action == "finalize":
            doc = await s.own_case(rid, user)
        return await s.view(rep, doc)

    @r.get("/cases/{rid}/legal-report/pdf")
    async def report_pdf(rid: str, version: int | None = None, inline: int = 0, user=Depends(get_current_user)):
        from safety_review import assert_export_clean
        doc = await s.own_case(rid, user)
        rep = await s.get_or_create(doc, user)
        code = doc.get("case_code") or rid[:8]
        if version and version != rep.get("version"):
            f = await s.stored_pdf(rid, version)
            if not f:
                raise HTTPException(status_code=404, detail="That version has no stored PDF")
            return _pdf_response(bytes(f["pdf"]), f"legal-lens-report-{code}-v{version}.pdf", bool(inline))
        if rep.get("format") != FORMAT:
            raise HTTPException(status_code=409, detail="This report was finalized in an earlier format. Start a new version to open the Legal Lens Report builder; the earlier version stays downloadable from the versions list.")
        if rep.get("status") in ("final", "submitted_to_court"):
            f = await s.stored_pdf(rid, rep["version"])
            if f:
                await log_event(rid, "LEGAL_LENS_REPORT_EXPORTED", user)
                return _pdf_response(bytes(f["pdf"]), f"legal-lens-report-{code}-v{rep['version']}.pdf", bool(inline))
        a = s.assemble(doc, await s.context(doc), rep)
        await log_event(rid, "LEGAL_LENS_DRAFT_PDF_PREVIEWED", user)
        return _pdf_response(assert_export_clean(a["pdf"], REPORT_NAME), f"legal-lens-report-{code}-DRAFT.pdf", bool(inline))

    @r.get("/cases/{rid}/legal-report/legacy.pdf")
    async def legacy_pdf(rid: str, user=Depends(get_current_user)):
        """A version finalized in an earlier format (12-section report or Parts 1/2/3), archived when the professional moved on."""
        from safety_review import assert_export_clean
        doc = await s.own_case(rid, user)
        old = await db.professional_reports_archive.find_one({"case_id": rid}, {"_id": 0}, sort=[("archived_at", -1)])
        if not old:
            old = await db.professional_reports.find_one({"case_id": rid, "format": {"$ne": FORMAT}}, {"_id": 0})
        if not old:
            raise HTTPException(status_code=404, detail="No earlier-format report is archived for this case")
        if old.get("format") == "lens_v2":
            from lens_v2 import LensV2Store
            from pdf_lens_v2 import build_legal_report_pdf
            pdf = build_legal_report_pdf(await LensV2Store(db, _noop).view(old, doc))
        else:
            from legal_lens import _lens_view
            from pdf_lens import build_legal_lens_pdf
            pdf = build_legal_lens_pdf(await _lens_view(db, old, doc))
        await log_event(rid, "LEGAL_LENS_LEGACY_REPORT_EXPORTED", user)
        return _pdf_response(assert_export_clean(pdf, "Legal Lens report"), f"legal-lens-report-v{old.get('version', 1)}-{doc.get('case_code') or rid[:8]}.pdf")

    async def _party_case(rid: str, user: dict) -> tuple[dict, dict | None, bool]:
        """Parties see the latest RELEASED version (kept available while the professional drafts the next one)."""
        from joint_helpers import get_joint_report_doc
        doc = await get_joint_report_doc(rid, user)
        rep = await db.professional_reports.find_one({"case_id": rid}, {"_id": 0})
        is_pro = user["_id"] in (doc.get("professional_id"), doc.get("created_by")) or user.get("role") == "admin"
        if rep and rep.get("format") == FORMAT and rep.get("status") == "draft" and not is_pro:
            last = next((v for v in reversed(rep.get("versions") or []) if v.get("format") == FORMAT and v.get("snapshot")), None)
            rep = {**rep, **last, "status": "final"} if last else rep
        released = bool(rep and rep.get("format") == FORMAT and rep.get("status") in ("final", "submitted_to_court"))
        return doc, rep, (released or is_pro)

    class CorrectionIn(BaseModel):
        key: str
        note: str

    @r.get("/joint/reports/{rid}/my-statement")
    async def my_statement(rid: str, user=Depends(get_current_user)):
        """A parent reads their own Part 1 statement as it will appear and sees their correction requests. Never the other parent's."""
        from joint_helpers import get_joint_report_doc, report_role
        doc = await get_joint_report_doc(rid, user)
        role = report_role(doc, user["_id"])
        if not role:
            raise HTTPException(status_code=403, detail="Only a parent on this case can review their statement")
        rep = await db.professional_reports.find_one({"case_id": rid}, {"_id": 0})
        if not rep or rep.get("format") != FORMAT:
            return {"available": False, "role": role, "label": LABEL[role]}
        p1 = part1_withheld(doc, rep)[role]
        items = [{"key": k, "question": v[0]["question"], "answer": v[0]["answer"], "missing": v[0]["missing"]} for k, v in p1.items()]
        return {"available": True, "role": role, "label": LABEL[role], "status": rep.get("status"), "version": rep.get("version"), "can_request": rep.get("status") == "draft",
                "items": items, "corrections": corrections_view(rep, doc, role)}

    @r.post("/joint/reports/{rid}/my-statement/correction")
    async def my_statement_correction(rid: str, body: CorrectionIn, user=Depends(get_current_user)):
        return {"corrections": await s.request_correction(rid, user, body.key, body.note)}

    @r.get("/joint/reports/{rid}/legal-report/released")
    async def released(rid: str, user=Depends(get_current_user)):
        """Both parties and the professional: is the released Legal Lens Report available, and which version."""
        doc, rep, _ok = await _party_case(rid, user)
        if not (rep and rep.get("format") == FORMAT and rep.get("status") in ("final", "submitted_to_court")):
            return {"available": False}
        return {"available": True, "version": rep["version"], "finalized_at": rep.get("finalized_at"), "sha256": rep.get("pdf_sha256"), "released_at": (rep.get("delivery") or {}).get("released_at"),
                "name": ((rep.get("snapshot") or {}).get("C") or {}).get("name"), "case_code": doc.get("case_code")}

    @r.get("/joint/reports/{rid}/legal-report/released.pdf")
    async def released_pdf(rid: str, inline: int = 0, user=Depends(get_current_user)):
        doc, rep, _ok = await _party_case(rid, user)
        if not (rep and rep.get("format") == FORMAT and rep.get("status") in ("final", "submitted_to_court")):
            raise HTTPException(status_code=404, detail="The Legal Lens Report has not been released yet")
        f = await s.stored_pdf(rid, rep["version"])
        if not f:
            raise HTTPException(status_code=404, detail="Stored PDF not found")
        await log_event(rid, "LEGAL_LENS_RELEASED_PDF_DOWNLOADED", user)
        return _pdf_response(bytes(f["pdf"]), f"Legal-Lens-Report-{doc.get('case_code') or rid[:8]}-v{rep['version']}.pdf", bool(inline))

    @r.get("/joint/reports/{rid}/legal-record")
    async def legal_record(rid: str, user=Depends(get_current_user)):
        """Detailed record, Parts 1–5: statements, comparison, findings, options and resources, open issues. Parties see it once released."""
        doc, rep, ok = await _party_case(rid, user)
        if not rep or rep.get("format") != FORMAT or not ok:
            return {"available": False}
        final = rep.get("status") in ("final", "submitted_to_court")
        if final and rep.get("snapshot"):
            snap = rep["snapshot"]
            set_menus(snap.get("menus"))
            C, S, rows, p1, tops = snap["C"], snap["S"], snap["rows"], snap["part1"], snap["topics"]
        else:
            a = s.assemble(doc, await s.context(doc), rep)
            C, S, rows, p1, tops = a["C"], a["S"], a["rows"], part1_withheld(doc, rep), topics(doc)
        opts = [{"name": o["name"], "view": dict(VIEWS).get((S["options"].get(o["key"]) or {}).get("view"), ""), "note": (S["options"].get(o["key"]) or {}).get("note", ""), "what": o["what"]}
                for o in M("options") if (S["options"].get(o["key"]) or {}).get("view") != "omit"]
        return {"available": True, "status": rep["status"], "version": rep["version"], "finalized_at": rep.get("finalized_at"), "name": C["name"], "parents": C["parents"], "childLine": C["childLine"],
                "part1": {"topics": tops, "a": p1["a"], "b": p1["b"]}, "part2": [{**{k: r[k] for k in ("key", "src", "topic", "summary", "confirmed")}, "cat": r["category"], "category": CATEGORIES.get(r["category"], "")} for r in rows if S["sources"].get(r["src"])],
                "part3": {**(S.get("findings") or {}), "child": S.get("child", ""), "briefs": S.get("briefs") or {}},
                "part4": {"options": opts, "methods": {"biff": S.get("biff"), "clear": S.get("clear"), "builder": S.get("builder"), "note": S.get("methodsNote", "")},
                          "resources": [x["name"] for x in M("resources") if x.get("verified") and (S.get("resources") or {}).get(x["key"])], "platform": [p["name"] for p in M("platform") if (S.get("platform") or {}).get(p["key"])]},
                "part5": {"issues": [i for i, on in zip(C["openIssues"], S["issues"]) if on], "steps": resolution_steps(S), "agree": [a for a, on in zip(C["agree"], S["agree"]) if on], "conflicts": [c for c, on in zip(C["conflicts"], S["conflicts"]) if on]}}

    @r.get("/joint/sample-exhibit-a/pdf")
    async def sample_exhibit_a(inline: int = 0):
        """Owner-supplied sample Exhibit A (fictional E.T., M.T. and L.T.) shown on the dashboard as the model for the prepared report's Exhibit A."""
        import os
        with open(os.path.join(os.path.dirname(__file__), "static", "sample_exhibit_a.pdf"), "rb") as f:
            return _pdf_response(f.read(), "sample-exhibit-a.pdf", bool(inline))

    @r.get("/joint/sample-legal-report")
    async def sample_json():
        from sample_lens_v3 import sample_payload
        return sample_payload()

    @r.get("/joint/sample-legal-report/pdf")
    async def sample_pdf_route(inline: int = 0):
        from sample_lens_v3 import sample_pdf
        return _pdf_response(sample_pdf(), "sample-legal-lens-report.pdf", bool(inline))

    return r
