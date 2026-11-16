"""Legal Lens Report (Parts 1 / 2 / 3) — the professional's court report. Stored in professional_reports with format "lens_v2".

Part 1 and Part 2 are built from the parents' own assessment answers (never from safety check-in answers); Part 3 is the
professional's alone. Finalizing freezes a snapshot so the content stays locked even if case data later changes."""
import re
import uuid
from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from joint_data import QUESTIONS, SAFETY_SUBJECT_KEYS, SUBJECTS
from joint_engine import shared_terms

FORMAT = "lens_v2"
REPORT_NAME = "Legal Lens Report"
LABEL = {"a": "Parent A", "b": "Parent B"}
ROLE_NAMES = {"custody_evaluator": "Custody evaluator", "amicus_attorney": "Amicus attorney", "guardian_ad_litem": "Guardian ad litem", "parenting_facilitator": "Parenting facilitator",
              "parenting_coordinator": "Parenting coordinator", "mediator": "Mediator", "therapist": "Therapist", "attorney": "Attorney", "other": "Other"}
CATEGORIES = {"aligned": "Aligned", "partly_aligned": "Partly aligned", "different": "Different", "one_parent": "One parent answered", "neither": "Neither answered"}
CATEGORY_HELP = [["aligned", "Both parents gave the same answer", "Both identify educational stability as important."],
                 ["partly_aligned", "They agree on the goal but differ on how", "Both value educational stability but differ on how school decisions should be made."],
                 ["different", "Their answers point in different directions", "One proposes a first phone at 12, the other at 13."],
                 ["one_parent", "Only one parent answered the question", "Not a disagreement, and not held against either parent."],
                 ["neither", "Neither parent answered", "Listed so the gap is visible."]]
INFO_FIELDS = ["case_name", "court", "county", "cause_number", "parent_a_name", "parent_b_name", "children", "professional_name", "credentials", "license_number", "role", "appointment", "scope", "period_from", "period_to"]
INFO_LABELS = {"case_name": "Case name", "court": "Court", "county": "County", "cause_number": "Cause number", "parent_a_name": "Parent A", "parent_b_name": "Parent B", "children": "Children (initials and ages only)",
               "professional_name": "Appointed professional", "credentials": "Credentials", "license_number": "License number", "role": "Role", "appointment": "Appointment", "scope": "Scope of appointment",
               "period_from": "Period from (first assessment date)", "period_to": "Period to (last interview date)"}
PART3_METHODS = [["assessments_reviewed", "Assessments reviewed"], ["interviews", "Interviews"], ["records_reviewed", "Other records reviewed"], ["not_reviewed", "Not reviewed or not available"]]
PART3_SECTIONS = [["observations", "Observations"], ["conclusions", "Conclusions within the scope of the appointment"], ["unresolved", "Unresolved issues"], ["options", "Options or recommendations"], ["safety", "Safety and protective concerns"]]
PART3_KEYS = [k for k, _ in PART3_METHODS + PART3_SECTIONS]
STATUS_TEXT = {"draft": "Draft for professional review", "final": "Final", "submitted_to_court": "Final"}
BANNED_WORDS = ("claims", "admits", "alleges", "insists", "concedes")
BANNED_OUTCOME_RE = re.compile(r"\b(should (be awarded|have|get) (sole|primary|joint) (custody|conservatorship)|award(ed)? custody|recommend(s|ed)? (sole|primary) (custody|conservatorship))\b", re.I)

TEXT = {
    "intro": "This report keeps three things apart: what each parent says, how their answers compare, and what the appointed professional concludes.",
    "how_to_read": "Parts 1 and 2 report what the parents said and how their answers compare. Only Part 3 contains the professional's conclusions.",
    "how_rows": [["1. Parental Statements", "What each parent reports, topic by topic", "Built from each parent's own answers", "No: reported perspectives"],
                 ["2. Assessment Comparison", "Where the parents' answers align, partly align or differ", "Built from answers to the same questions; checked by the professional", "No: a comparison of reported perspectives"],
                 ["3. Professional Findings", "Observations, conclusions and options within the scope of the appointment", "The appointed professional only", "Yes, within the scope of the appointment"]],
    "notice": "Statements and comparisons in Parts 1 and 2 are what each parent reported. They are not established facts and must not be read as findings by SA CoParents or the professional. SA CoParents Align provides the assessments and organizes the answers. It makes no findings or recommendations. This report does not replace the court's own decision. If anything in it conflicts with a court order, the court order applies.",
    "sources": "The report uses only sources listed here, each with the date it was completed. A source a parent did not complete is listed as not completed and is never treated as a negative answer.",
    "never_included": ["Safety First check-in answers. They never appear in any report.", "A parent's private Foundation Statement, unless that parent shared it into this case.",
                       "Messages, notes and drafts a parent did not submit.", "Anything from one parent's account that was not part of an assessment or the agreement."],
    "part1_a": "Each parent's perspective is presented in their own words or a close summary, attributed to them. Nothing here is treated as an established fact.",
    "part1_b": "The same topics appear in the same order for both parents. Parent A is listed first throughout by fixed rule, not by importance. Each line cites its source.",
    "part1_note": "A question a parent did not answer reads \"No answer given.\" An answer withheld from the report reads \"Not included.\" Neither is counted against the parent.",
    "part2_a": "This part sorts the parents' answers into alignment, partial alignment and difference. These are comparisons of reported perspectives, not independent factual findings.",
    "part2_b": "Only questions both parents were asked in the same words are compared. Safety concerns are never placed here.",
    "part2_draft": "Lines marked \"Draft — app-generated\" were drafted by the Align app from the answers and have not yet been checked against the sources and approved by the professional.",
    "safety_a": "Any report of family violence, abuse, neglect, threats, stalking or a risk to a child is handled here, outside the comparison. It is never shown as a disagreement in Part 2, because one parent's report and the other's response are not two equal opinions.",
    "safety_bullets": ["Who can see it: the appointed professional only. The Align app never releases this section to the other parent or into the PDF. The professional decides what, if anything, goes to the court in Part 3, following the law and the appointment.",
                       "What is recorded: which parent the item concerns, the topic, and the date. Not the answers.", "Where it is addressed: in Part 3, by the professional, including any referral or protective step taken.", "Never used here: Safety First check-in answers."],
    "safety_911": "If a child or parent is in immediate danger, call 911. The professional follows mandatory reporting duties under Texas law.",
    "part3": "This part is written only by the appointed professional, within the scope of the appointment. The Align app gives the professional blank fields and never suggests conclusions, wording or recommendations.",
    "limitations": "Parts 1 and 2 rely on what each parent chose to report in self-completed assessments. They have not been verified by SA CoParents. Answers reflect each parent's view on the date given and may have changed since. A topic left unanswered says nothing about that parent.",
    "closing": "This report organizes the parents' reported perspectives and presents the appointed professional's independent findings. It is not a court order and does not replace the court's decision. If it conflicts with a court order, the court order applies.",
    "attestation": "I prepared Part 3 independently, within the scope of my appointment. I reviewed the sources listed above and checked Parts 1 and 2 against them.",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resp(doc: dict, role: str) -> dict:
    return (doc.get("responses") or {}).get(role) or {}


def _answers(doc: dict, role: str) -> dict:
    return _resp(doc, role).get("answers") or {}


def _date(iso) -> str:
    return (iso or "")[:10]


def _short(text: str, n: int = 320) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _question_meta(key: str) -> tuple[str, str]:
    subj, _, q = key.rpartition(":")
    area, text = next(((a, t) for k, a, t in QUESTIONS if k == q), (q.replace("_", " ").title(), q))
    label = f"{SUBJECTS.get(subj, {}).get('label', subj)} · {area}" if subj else area
    return label, text


def topics(doc: dict) -> list[dict]:
    keys: list[str] = []
    for role in ("a", "b"):
        keys += [k for k in _answers(doc, role) if k not in keys]
    keys = keys or [k for k, _, _ in QUESTIONS]
    order = {k: i for i, (k, _, _) in enumerate(QUESTIONS)}
    keys.sort(key=lambda k: (k.rpartition(":")[0], order.get(k.rpartition(":")[2], 99)))
    return [{"key": k, "label": lbl, "question": q} for k in keys for lbl, q in [_question_meta(k)]]


def _redacted(doc: dict, role: str) -> set:
    return set((doc.get("redactions") or {}).get(role) or [])


def _source(doc: dict, role: str) -> dict:
    return {"label": f"{doc.get('subject_label') or 'Co-parenting'} assessment", "date": _date(_resp(doc, role).get("completed_at"))}


def part1(doc: dict, role: str) -> dict:
    ans, red, src = _answers(doc, role), _redacted(doc, role), _source(doc, role)
    out = {}
    for t in topics(doc):
        a = str(ans.get(t["key"]) or "").strip()
        if t["key"] in red:
            out[t["key"]] = [{"question": t["question"], "answer": None, "missing": "not_included", "source": src}]
        else:
            out[t["key"]] = [{"question": t["question"], "answer": a or None, "missing": None if a else "no_answer", "source": src if src["date"] else None}]
    return out


EXTRA_STOP = {"between", "around", "through", "without", "within", "because", "something", "things", "always", "sometimes", "during", "before", "after", "while", "about", "concerned", "would", "could", "should", "other", "another", "there", "where", "which", "their", "being", "doing", "having", "makes", "make", "keep", "keeps", "want", "wants", "like", "likes", "both", "each", "every"}


def _terms(a: str, b: str) -> list[str]:
    return [t for t in shared_terms(a, b) if t not in EXTRA_STOP]


def _auto_row(a: str, b: str, sources: str) -> dict:
    a, b = (a or "").strip(), (b or "").strip()
    align = differ = one = ""
    if a and b:
        common = _terms(a, b)
        cat = "aligned" if len(common) >= 2 else "partly_aligned" if len(common) == 1 else "different"
        align = f"Both parents' answers use the same terms: {', '.join(chr(34) + c + chr(34) for c in common[:4])}." if common else ""
        differ = "" if cat == "aligned" else f"Parent A reports: {_short(a)}\nParent B reports: {_short(b)}"
    elif a or b:
        cat, one = "one_parent", f"Only {'Parent A' if a else 'Parent B'} answered this question."
    else:
        cat = "neither"
    return {"category": cat, "category_auto": cat, "override_reason": "", "align": align, "differ": differ, "one_parent": one, "sources": sources, "draft": True}


def auto_part2(doc: dict) -> dict:
    ra, rb, reda, redb = _answers(doc, "a"), _answers(doc, "b"), _redacted(doc, "a"), _redacted(doc, "b")
    sources = "; ".join(f"{LABEL[r]} assessment, {_source(doc, r)['date']}" for r in ("a", "b") if _source(doc, r)["date"])
    return {t["key"]: _auto_row("" if t["key"] in reda else str(ra.get(t["key"]) or ""), "" if t["key"] in redb else str(rb.get(t["key"]) or ""), sources) for t in topics(doc)}


def sources_table(doc: dict) -> list[dict]:
    def st(role):
        d = _date(_resp(doc, role).get("completed_at"))
        return {"status": "Completed" if d else "Not completed", "date": d}
    gen = _date(doc.get("report_generated_at"))
    rows = [{"label": f"{doc.get('subject_label') or 'Co-parenting'} assessment (individual)", "a": st("a"), "b": st("b"), "note": "Answered privately by each parent; the source of Parts 1 and 2."},
            {"label": "Joint Alignment Report", "a": {"status": "Generated" if gen else "Not yet generated", "date": gen}, "b": {"status": "Generated" if gen else "Not yet generated", "date": gen}, "note": "System comparison of the two assessments; no professional conclusions."}]
    fnd = {r: (_resp(doc, r).get("foundation") or []) for r in ("a", "b")}
    if fnd["a"] or fnd["b"]:
        rows.append({"label": "Foundation Statement", **{r: {"status": "Shared by the parent" if fnd[r] else "Not shared", "date": _date((fnd[r][0] if fnd[r] else {}).get("shared_at"))} for r in ("a", "b")}, "note": "Included only where the parent shared it into this case."})
    scr = doc.get("safety_screenings") or {}
    if scr.get("a") or scr.get("b"):
        rows.append({"label": "Safety First screening", **{r: {"status": "Received" if scr.get(r) else "Not received", "date": _date((scr.get(r) or {}).get("completed_at") or (scr.get(r) or {}).get("submitted_at"))} for r in ("a", "b")}, "note": "Receipt only. Answers never appear in any report."})
    return rows


def safety_items(doc: dict, notes: dict) -> list[dict]:
    """Professional-only list: who, topic, date and the professional's note — never the answers. Not rendered into any PDF."""
    items = []
    for role in ("a", "b"):
        scr = (doc.get("safety_screenings") or {}).get(role)
        if scr:
            items.append({"id": f"screen_{role}", "raised_by": role, "topic": "Safety First screening received", "date": _date(scr.get("completed_at") or scr.get("submitted_at"))})
    subjects = doc.get("subjects") or [doc.get("subject")]
    if doc.get("is_safety") or any(s in SAFETY_SUBJECT_KEYS for s in subjects):
        items.append({"id": "subject", "raised_by": None, "topic": f"Case opened under a safety-related subject: {doc.get('subject_label') or ''}", "date": _date(doc.get("created_at"))})
    if (doc.get("court") or {}).get("protective_order") or doc.get("protective_order"):
        items.append({"id": "protective_order", "raised_by": None, "topic": "Protective order noted on the court referral", "date": _date(doc.get("created_at"))})
    return [{**it, "note": (notes or {}).get(it["id"], "")} for it in items]


def _role_key(pro_role: str) -> str:
    low = (pro_role or "").lower()
    return next((k for k, v in ROLE_NAMES.items() if v.lower() in low or low in v.lower()), "") if low else ""


def _info_prefill(doc: dict, pro: dict | None) -> dict:
    court, parts, prof = doc.get("court") or {}, doc.get("participants") or {}, ((pro or {}).get("profile") or {})
    dates = sorted(d for d in (_date(_resp(doc, r).get("completed_at")) for r in ("a", "b")) if d)
    cn = (court.get("court_name") or "")
    return {"case_name": f"In the interest of {doc.get('child_name')}" if doc.get("child_name") else "", "court": cn, "county": "Bexar" if "bexar" in cn.lower() or "district court" in cn.lower() else "",
            "cause_number": court.get("cause_number") or "", "parent_a_name": (parts.get("a") or {}).get("name") or "Parent A", "parent_b_name": (parts.get("b") or {}).get("name") or "Parent B",
            "children": doc.get("child_name") or "", "professional_name": (pro or {}).get("name") or "", "credentials": prof.get("credentials") or prof.get("pro_role") or "",
            "license_number": prof.get("license_number") or prof.get("bar_number") or "", "role": _role_key(prof.get("pro_role") or ""), "appointment": "", "scope": "",
            "period_from": dates[0] if dates else "", "period_to": _date(_now()), "release_to_parents": False}


def new_report(doc: dict, pro: dict | None, base: dict | None = None) -> dict:
    now = _now()
    return {**(base or {}), "id": (base or {}).get("id") or str(uuid.uuid4()), "case_id": doc["id"], "professional_id": doc["professional_id"], "professional_name": (pro or {}).get("name", ""),
            "format": FORMAT, "status": "draft", "version": 1, "created_at": (base or {}).get("created_at") or now, "updated_at": now, "finalized_at": None, "attestation": None, "snapshot": None, "versions": [],
            "info": _info_prefill(doc, pro), "part1_summary": {"a": {}, "b": {}}, "part2": auto_part2(doc), "safety_notes": {}, "part3": {k: "" for k in PART3_KEYS}}


def wording_flags(rep: dict) -> dict:
    flags = {}
    for role in ("a", "b"):
        for k, t in (rep.get("part1_summary") or {}).get(role, {}).items():
            bad = [w for w in BANNED_WORDS if re.search(rf"\b{w}\b", t or "", re.I)]
            if bad:
                flags[f"summary:{role}:{k}"] = bad
    for k, row in (rep.get("part2") or {}).items():
        bad = [w for w in BANNED_WORDS if re.search(rf"\b{w}\b", " ".join(str(row.get(f) or "") for f in ("align", "differ", "one_parent")), re.I)]
        if bad:
            flags[f"part2:{k}"] = bad
    for k in PART3_KEYS:
        text = str((rep.get("part3") or {}).get(k) or "")
        bad = [w for w in BANNED_WORDS + ("mother", "father") if re.search(rf"\b{w}\b", text, re.I)]
        if bad:
            flags[f"part3:{k}"] = bad
    return flags


def finalize_problems(rep: dict) -> list[str]:
    info, p3 = rep.get("info") or {}, rep.get("part3") or {}
    probs = [f"Report information: {INFO_LABELS[k].split(' (')[0]} is missing." for k in ("case_name", "professional_name", "role", "appointment", "scope") if not str(info.get(k) or "").strip()]
    if not (info.get("court") or info.get("cause_number")):
        probs.append("Report information: enter the court or the cause number.")
    drafts = sum(1 for r in (rep.get("part2") or {}).values() if r.get("draft"))
    if drafts:
        probs.append(f"Part 2: {drafts} comparison row{'s are' if drafts != 1 else ' is'} still an app-generated draft. Approve or edit each one.")
    for k, lbl in PART3_SECTIONS[:2]:
        if not str(p3.get(k) or "").strip():
            probs.append(f"Part 3: {lbl} is required.")
    body = " ".join(str(p3.get(k) or "") for k in PART3_KEYS) + " " + " ".join(str(r.get(f) or "") for r in (rep.get("part2") or {}).values() for f in ("align", "differ", "one_parent")) \
        + " " + " ".join(t for role in ("a", "b") for t in (rep.get("part1_summary") or {}).get(role, {}).values())
    if BANNED_OUTCOME_RE.search(body):
        probs.append("Wording: the report must not recommend custody or conservatorship outcomes. Rephrase as observations and options.")
    return probs


def live_content(doc: dict, rep: dict) -> dict:
    p2 = {**auto_part2(doc), **(rep.get("part2") or {})}
    return {"part1": {"a": part1(doc, "a"), "b": part1(doc, "b")}, "part2": p2, "sources": sources_table(doc), "topics": topics(doc)}


def version_text(rep: dict) -> str:
    st = STATUS_TEXT.get(rep.get("status"), rep.get("status", ""))
    return f"{st}, version {rep.get('version', 1)}" + (f", {_date(rep.get('finalized_at'))}" if rep.get("status") in ("final", "submitted_to_court") and rep.get("finalized_at") else "")


def court_summary_v2(rep: dict, content: dict) -> dict:
    """Court-safe snapshot frozen with a submission (no safety items, no parent answers)."""
    info, p3 = rep.get("info") or {}, rep.get("part3") or {}
    counts = Counter(r.get("category") for r in content["part2"].values())
    return {"format": FORMAT, "version": rep.get("version"), "finalized_at": rep.get("finalized_at"), "parent_names": {"a": info.get("parent_a_name"), "b": info.get("parent_b_name")},
            "counts": {k: counts.get(k, 0) for k in CATEGORIES}, "topics": [{"label": t["label"], "category": CATEGORIES.get(content["part2"].get(t["key"], {}).get("category"), "")} for t in content["topics"]],
            "role": ROLE_NAMES.get(info.get("role"), info.get("role") or ""), "scope": info.get("scope", ""), "period": f"{info.get('period_from', '')} to {info.get('period_to', '')}".strip(" to"),
            "conclusions": p3.get("conclusions", ""), "unresolved": p3.get("unresolved", ""), "options": p3.get("options", ""), "court_summary": p3.get("conclusions", ""), "attestation": rep.get("attestation")}


def statement_bridge(rep: dict, doc: dict, prev: dict | None) -> dict:
    """Mirror Part 3 into the case's professional_statement so the court workflow (stage, packet, judge view) keeps working."""
    info, p3 = rep.get("info") or {}, rep.get("part3") or {}
    methods = "\n".join(f"{lbl}: {p3.get(k)}" for k, lbl in PART3_METHODS if str(p3.get(k) or "").strip())
    materials = ["Parent A Assessment", "Parent B Assessment", "Joint Report"] + (["Safety Assessment"] if (doc.get("safety_screenings") or {}) else [])
    return {"role": ROLE_NAMES.get(info.get("role"), info.get("role") or ""), "role_basis": "; ".join(x for x in (ROLE_NAMES.get(info.get("role"), ""), info.get("appointment", ""), info.get("scope", "")) if x),
            "process_summary": methods or "Assessments and the Joint Alignment Report reviewed.", "observations": p3.get("observations", ""), "alignment_summary": p3.get("conclusions", ""), "further_attention": p3.get("unresolved", ""),
            "next_steps": p3.get("options", ""), "safety_considerations": p3.get("safety", ""), "alignment_areas": "", "partial_alignment": "", "resources_considered": "", "current_status": "",
            "materials_reviewed": materials, "level_change_note": "", "level_changed_from": None, "status": "ready", "updated_at": _now(), "version": ((prev or {}).get("version") or 0) + 1, "source": FORMAT}


class ActionIn(BaseModel):
    action: str
    info: dict | None = None
    parent: str | None = None
    topic: str | None = None
    text: str | None = None
    category: str | None = None
    reason: str | None = None
    align: str | None = None
    differ: str | None = None
    one_parent: str | None = None
    id: str | None = None
    note: str | None = None
    part3: dict | None = None
    confirm: bool = False
    name: str | None = None


def _clip(v, n: int) -> str:
    return str(v or "").strip()[:n]


class LensV2Store:
    def __init__(self, db, log_event):
        self.db, self.log_event = db, log_event

    async def own_case(self, rid: str, user: dict) -> dict:
        from legal_lens import _lens_case_query
        doc = await self.db.joint_reports.find_one(_lens_case_query(rid, user), {"_id": 0})
        if not doc:
            raise HTTPException(status_code=404, detail="Case not found")
        return doc

    async def _pro(self, doc: dict) -> dict | None:
        return await self.db.users.find_one({"_id": doc["professional_id"]}, {"_id": 0, "name": 1, "profile": 1})

    async def get_or_create(self, doc: dict, user: dict) -> dict:
        rep = await self.db.professional_reports.find_one({"case_id": doc["id"]}, {"_id": 0})
        if rep and rep.get("format") == FORMAT:
            return rep
        if rep and rep.get("status") in ("final", "submitted_to_court"):
            return rep  # legacy, locked
        fresh = new_report(doc, await self._pro(doc), rep)
        if rep:
            await self.db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": fresh})
        else:
            await self.db.professional_reports.insert_one({**fresh})
        await self.log_event(doc["id"], "LEGAL_LENS_REPORT_CREATED", user)
        return fresh

    async def view(self, rep: dict, doc: dict) -> dict:
        from legal_lens import readiness
        if rep.get("format") != FORMAT:
            return {"legacy": True, "format": "legacy", "status": rep.get("status"), "version": 1, "finalized_at": rep.get("finalized_at"), "readiness": readiness(doc),
                    "case": {"id": doc["id"], "case_code": doc.get("case_code"), "child_name": doc.get("child_name"), "subject_label": doc.get("subject_label")}}
        content = rep.get("snapshot") if rep.get("status") in ("final", "submitted_to_court") and rep.get("snapshot") else live_content(doc, rep)
        report = {k: v for k, v in rep.items() if k not in ("snapshot",)}
        return {"format": FORMAT, "viewer": "professional", "status": rep["status"], "version": rep["version"], "report": {**report, **content, "safety": safety_items(doc, rep.get("safety_notes") or {})},
                "topics": content["topics"], "categoryLabels": CATEGORIES, "categoryHelp": CATEGORY_HELP, "professionalRoles": list(ROLE_NAMES), "roleNames": ROLE_NAMES, "infoFields": [[k, INFO_LABELS[k]] for k in INFO_FIELDS],
                "part3Methods": PART3_METHODS, "part3Sections": PART3_SECTIONS, "wordingFlags": wording_flags(rep), "finalizeProblems": finalize_problems(rep) if rep["status"] == "draft" else [],
                "versionText": version_text(rep), "versions": [{k: v.get(k) for k in ("version", "finalized_at", "legacy")} for v in rep.get("versions") or []], "text": TEXT, "readiness": readiness(doc),
                "case": {"id": doc["id"], "case_code": doc.get("case_code"), "child_name": doc.get("child_name"), "subject_label": doc.get("subject_label"), "court_referred": bool(doc.get("court_referral_id"))}}

    async def apply(self, rep: dict, doc: dict, body: ActionIn, user: dict) -> dict:
        if rep.get("format") != FORMAT:
            if body.action != "new_version":
                raise HTTPException(status_code=409, detail="This report was finalized in the earlier format and is locked. Start a new version to use the Legal Lens Report format.")
            now = _now()
            await self.db.professional_reports_archive.insert_one({**rep, "archived_at": now, "archive_reason": "superseded by a Legal Lens Report (Parts 1/2/3) version"})
            fresh = new_report(doc, await self._pro(doc), {"id": rep["id"], "created_at": rep.get("created_at")})
            fresh.update({"version": 2, "versions": [{"version": 1, "finalized_at": rep.get("finalized_at"), "legacy": True, "archived_at": now}]})
            await self.db.professional_reports.replace_one({"case_id": doc["id"]}, fresh)
            await self.log_event(doc["id"], "LEGAL_LENS_NEW_VERSION (v2, new format; v1 archived)", user)
            return fresh
        final = rep["status"] in ("final", "submitted_to_court")
        if body.action == "new_version":
            if not final:
                raise HTTPException(status_code=400, detail="The current version is still a draft")
            return await self._save(rep, doc, user, {"status": "draft", "version": rep["version"] + 1, "finalized_at": None, "attestation": None, "snapshot": None,
                                                       "part2": {k: {**r, "draft": True} for k, r in (rep.get("part2") or {}).items()},
                                                       "versions": (rep.get("versions") or []) + [{"version": rep["version"], "finalized_at": rep.get("finalized_at"), "attestation": rep.get("attestation"), "snapshot": rep.get("snapshot"), "part3": rep.get("part3"), "info": rep.get("info")}]},
                                    "LEGAL_LENS_NEW_VERSION", statement_status="draft")
        if final:
            raise HTTPException(status_code=409, detail=f"Version {rep['version']} is final and locked. Start a new version to make changes.")
        handler = {"set_info": self._set_info, "set_summary": self._set_summary, "set_category": self._set_category, "edit_row": self._edit_row, "approve_row": self._approve_row,
                   "add_safety_note": self._safety_note, "set_part3": self._set_part3, "finalize": self._finalize}.get(body.action)
        if not handler:
            raise HTTPException(status_code=400, detail="Unknown action")
        return await handler(rep, doc, body, user)

    async def _save(self, rep: dict, doc: dict, user: dict, upd: dict, event: str, statement_status: str | None = None) -> dict:
        upd["updated_at"] = _now()
        await self.db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": upd})
        if statement_status and doc.get("professional_statement"):
            await self.db.joint_reports.update_one({"id": doc["id"]}, {"$set": {"professional_statement.status": statement_status}})
        await self.log_event(doc["id"], event, user)
        return {**rep, **upd}

    async def _set_info(self, rep, doc, body: ActionIn, user):
        src = body.info or {}
        info = {**(rep.get("info") or {}), **{k: _clip(src.get(k), 3000 if k in ("scope", "appointment") else 300) for k in INFO_FIELDS if k in src}}
        if "role" in src and info["role"] and info["role"] not in ROLE_NAMES:
            raise HTTPException(status_code=400, detail="Choose a role from the list")
        if "release_to_parents" in src:
            info["release_to_parents"] = bool(src["release_to_parents"])
        return await self._save(rep, doc, user, {"info": info}, "LEGAL_LENS_INFO_SAVED")

    def _topic(self, rep, doc, key):
        if key not in {t["key"] for t in topics(doc)}:
            raise HTTPException(status_code=400, detail="Unknown topic")
        return key

    async def _set_summary(self, rep, doc, body: ActionIn, user):
        if body.parent not in LABEL:
            raise HTTPException(status_code=400, detail="parent must be a or b")
        k = self._topic(rep, doc, body.topic)
        summ = {**(rep.get("part1_summary") or {"a": {}, "b": {}})}
        summ[body.parent] = {**summ.get(body.parent, {}), k: _clip(body.text, 600)}
        return await self._save(rep, doc, user, {"part1_summary": summ}, "LEGAL_LENS_SUMMARY_SAVED")

    def _row(self, rep, doc, key) -> dict:
        return {**auto_part2(doc).get(key, {}), **(rep.get("part2") or {}).get(key, {})}

    async def _set_category(self, rep, doc, body: ActionIn, user):
        k = self._topic(rep, doc, body.topic)
        if body.category not in CATEGORIES:
            raise HTTPException(status_code=400, detail="Unknown category")
        row = self._row(rep, doc, k)
        if body.category != row["category_auto"] and not _clip(body.reason, 300):
            raise HTTPException(status_code=400, detail="Please give a reason for changing the category.")
        row.update({"category": body.category, "override_reason": _clip(body.reason, 300) if body.category != row["category_auto"] else ""})
        return await self._save(rep, doc, user, {"part2": {**(rep.get("part2") or {}), k: row}}, "LEGAL_LENS_PART2_CATEGORY")

    async def _edit_row(self, rep, doc, body: ActionIn, user):
        k = self._topic(rep, doc, body.topic)
        row = {**self._row(rep, doc, k), "align": _clip(body.align, 3000), "differ": _clip(body.differ, 3000), "one_parent": _clip(body.one_parent, 1000), "draft": False}
        return await self._save(rep, doc, user, {"part2": {**(rep.get("part2") or {}), k: row}}, "LEGAL_LENS_PART2_ROW_APPROVED")

    async def _approve_row(self, rep, doc, body: ActionIn, user):
        k = self._topic(rep, doc, body.topic)
        return await self._save(rep, doc, user, {"part2": {**(rep.get("part2") or {}), k: {**self._row(rep, doc, k), "draft": False}}}, "LEGAL_LENS_PART2_ROW_APPROVED")

    async def _safety_note(self, rep, doc, body: ActionIn, user):
        if body.id not in {it["id"] for it in safety_items(doc, {})}:
            raise HTTPException(status_code=400, detail="Unknown safety item")
        return await self._save(rep, doc, user, {"safety_notes": {**(rep.get("safety_notes") or {}), body.id: _clip(body.note, 2000)}}, "LEGAL_LENS_SAFETY_NOTE")

    async def _set_part3(self, rep, doc, body: ActionIn, user):
        p3 = {**(rep.get("part3") or {}), **{k: _clip((body.part3 or {}).get(k), 8000) for k in PART3_KEYS if k in (body.part3 or {})}}
        return await self._save(rep, doc, user, {"part3": p3}, "LEGAL_LENS_PART3_SAVED")

    async def _finalize(self, rep, doc, body: ActionIn, user):
        name = _clip(body.name, 120)
        probs = finalize_problems(rep) + ([] if body.confirm else ["Tick the box to confirm the attestation."]) + ([] if name else ["Type your full name to sign."])
        if probs:
            raise HTTPException(status_code=400, detail=" ".join(probs))
        now = _now()
        content = live_content(doc, rep)
        upd = {"status": "final", "finalized_at": now, "attestation": {"name": name, "at": now}, "snapshot": content, "info": {**rep["info"], "professional_name": rep["info"].get("professional_name") or name}}
        saved = await self._save(rep, doc, user, upd, "LEGAL_LENS_REPORT_FINALIZED")
        await self.db.joint_reports.update_one({"id": doc["id"]}, {"$set": {"professional_statement": statement_bridge(saved, doc, doc.get("professional_statement"))}})
        return saved


async def frozen_view(db, rep: dict, doc: dict) -> dict:
    """View used for the PDF: the finalized snapshot (or live content for a draft)."""
    return await LensV2Store(db, _noop).view(rep, doc)


async def _noop(*_a, **_k):
    return None


def build_router(db, get_current_user, log_event) -> APIRouter:
    r, s = APIRouter(), LensV2Store(db, log_event)

    @r.get("/cases/{rid}/legal-report")
    async def get_report(rid: str, user=Depends(get_current_user)):
        doc = await s.own_case(rid, user)
        return await s.view(await s.get_or_create(doc, user), doc)

    @r.post("/cases/{rid}/legal-report/action")
    async def act(rid: str, body: ActionIn, user=Depends(get_current_user)):
        doc = await s.own_case(rid, user)
        rep = await s.get_or_create(doc, user)
        rep = await s.apply(rep, doc, body, user)
        if body.action == "finalize":
            doc = await s.own_case(rid, user)
        return await s.view(rep, doc)

    @r.get("/cases/{rid}/legal-report/pdf")
    async def report_pdf(rid: str, user=Depends(get_current_user)):
        from pdf_lens_v2 import build_legal_report_pdf
        from safety_review import assert_export_clean
        doc = await s.own_case(rid, user)
        rep = await s.get_or_create(doc, user)
        if rep.get("format") != FORMAT:
            raise HTTPException(status_code=409, detail="This report was finalized in the earlier format. Start a new version to open the Legal Lens Report; the earlier version stays downloadable from the versions list.")
        await log_event(rid, "LEGAL_LENS_REPORT_EXPORTED", user)
        return Response(content=assert_export_clean(build_legal_report_pdf(await s.view(rep, doc)), "Legal Lens Report"), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="legal-lens-report-{doc.get("case_code") or rid}.pdf"'})

    @r.get("/cases/{rid}/legal-report/legacy.pdf")
    async def legacy_pdf(rid: str, user=Depends(get_current_user)):
        """Version 1 finalized in the earlier 12-section format, archived when the professional moved to the Legal Lens Report."""
        from legal_lens import _lens_view
        from pdf_lens import build_legal_lens_pdf
        from safety_review import assert_export_clean
        doc = await s.own_case(rid, user)
        old = await db.professional_reports_archive.find_one({"case_id": rid}, {"_id": 0}, sort=[("archived_at", -1)])
        if not old:
            old = await db.professional_reports.find_one({"case_id": rid, "format": {"$ne": FORMAT}}, {"_id": 0})
        if not old:
            raise HTTPException(status_code=404, detail="No earlier-format report is archived for this case")
        await log_event(rid, "LEGAL_LENS_LEGACY_REPORT_EXPORTED", user)
        return Response(content=assert_export_clean(build_legal_lens_pdf(await _lens_view(db, old, doc)), "Legal Lens report"), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="legal-lens-report-v1-{doc.get("case_code") or rid}.pdf"'})

    @r.get("/joint/sample-legal-report")
    async def sample_json():
        from sample_lens_v2 import sample_view
        return sample_view()

    @r.get("/joint/sample-legal-report/pdf")
    async def sample_pdf(inline: int = 0):
        from pdf_lens_v2 import build_legal_report_pdf
        from sample_lens_v2 import sample_view
        return Response(content=build_legal_report_pdf(sample_view()), media_type="application/pdf",
                        headers={"Content-Disposition": f'{"inline" if inline else "attachment"}; filename="sample-legal-lens-report.pdf"'})

    return r
