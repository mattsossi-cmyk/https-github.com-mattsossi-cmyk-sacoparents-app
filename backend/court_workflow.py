"""Court workflow: judge refers case -> pro accepts -> parents -> Joint Report -> Professional Statement -> submit to court (frozen versions)."""
import hashlib
import re
import secrets
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from html import escape

from bson import Binary
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import AliasChoices, BaseModel, Field

from joint_data import new_case_code
from core import invite_link
from joint_ai import effective_joint_report as generate_joint_report
from geo import zip_distance_miles
from coparenting_tiers import TIERS, clean_library, framework_block, joint_findings, level_history, suggested_score, tier_for
from pdf_report import build_joint_pdf, build_professional_statement_pdf, merge_pdfs

STAGES = ["Court Referral", "Accepted", "Parents Invited", "Assessments Complete", "Joint Report Ready", "Professional Statement Ready", "Submitted to Court"]
STATEMENT_FIELDS = ("role_basis", "process_summary", "observations", "safety_considerations", "next_steps", "alignment_areas", "further_attention", "partial_alignment", "alignment_summary", "resources_considered", "current_status")
STATEMENT_ROLES = ("Mediator", "Therapist", "Parenting Facilitator", "Parenting Coordinator", "Amicus Attorney", "Attorney", "Other")
STATEMENT_MATERIALS = ("Parent A Assessment", "Parent B Assessment", "Joint Report", "Educational Assessment", "Medical Assessment", "Psychological Assessment", "Co-Parenting Agreement", "Safety Assessment", "Other")
STATEMENT_ATTESTATION = ("I attest that this Professional Assessment Statement reflects my professional observations of the facilitation process, "
                         "that it contains no recommendation regarding conservatorship or possession, and that I have authority to submit it to the court.")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def court_stage(doc: dict) -> dict:
    """Derive the 7-step court workflow stage from existing case data."""
    stage = {"index": _stage_index(doc), "steps": STAGES, "court_referred": bool(doc.get("court_referral_id"))}
    return {**stage, "label": STAGES[stage["index"]]}


def referral_stage(ref: dict, case: dict | None) -> dict:
    """Stage for a court referral: a court-opened case whose links have not gone out is still 'Court Referral' / 'Accepted'."""
    if ref.get("status") == "declined":
        return {"index": 0, "label": "Declined", "steps": STAGES, "court_referred": True}
    if ref.get("status") == "closed":
        return {"index": court_stage(case)["index"] if case else 1, "label": "Closed by professional", "steps": STAGES, "court_referred": True, "closed": True}
    if not case:
        return {"index": 0, "label": STAGES[0], "steps": STAGES, "court_referred": True}
    stage = court_stage(case)
    if stage["index"] == 1 and ref.get("status") != "accepted":
        stage = {**stage, "index": 0, "label": STAGES[0]}
    return stage


def _stage_index(doc: dict) -> int:
    both = bool(doc.get("responses", {}).get("a") and doc.get("responses", {}).get("b"))
    if doc.get("court_submissions"):
        return 6
    if both and (doc.get("professional_statement") or {}).get("status") == "ready":
        return 5
    if both:
        return 4 if doc.get("report_generated_at") else 3
    if doc.get("status") not in (None, "draft", "pending_invite") or doc.get("responses"):
        return 2
    if doc.get("status") == "pending_invite":
        return 2 if doc.get("invites_sent_at") or not doc.get("opened_by_court") else 1  # court-opened: links wait for the professional
    return 1 if doc.get("court_referral_id") else 2


class ReferralIn(BaseModel):
    professional_id: str
    cause_number: str
    court_name: str = ""
    subject: str = "communication"
    child_initials: str = ""
    parent_a_name: str = ""
    parent_a_email: str = ""
    parent_b_name: str = ""
    parent_b_email: str = ""
    parent_a_phone: str = ""
    parent_b_phone: str = ""
    parent_a_text_mode: str = "neutral"  # none | neutral (no link) | link (private link in the text) — judge's choice per parent
    parent_b_text_mode: str = "neutral"
    note: str = ""
    hearing_date: str = ""
    requested_reports: list[str] = []
    protective_order: bool = False  # parents must never be contacted or scheduled together
    parties_zip: str = ""
    email_parents: bool = False  # True: Align emails both parents their private links now, in the court's name


def _zip_match(pro_zip: str, target: str, distance: float | None, radius: int) -> str:
    """Advisory proximity label: exact ZIP, same 3-digit area, within judge-chosen radius, or none."""
    pro_zip, target = (pro_zip or "").strip()[:5], (target or "").strip()[:5]
    if not target or not pro_zip:
        return ""
    if pro_zip == target:
        return "nearby"
    if pro_zip[:3] == target[:3]:
        return "same_area"
    return "within_radius" if radius > 0 and distance is not None and distance <= radius else ""


_MATCH_RANK = {"nearby": 0, "same_area": 1, "within_radius": 2, "": 3}


def _pro_row(d: dict, target_zip: str, radius: int) -> dict:
    p = d.get("profile") or {}
    dist = zip_distance_miles(p.get("zip", ""), target_zip) if target_zip else None
    return {"id": d["_id"], "name": d.get("name", ""), "pro_role": p.get("pro_role", ""), "organization": p.get("organization", ""),
            "city": p.get("city", ""), "state": p.get("state", ""), "zip": (p.get("zip") or "")[:10], "distance_miles": dist,
            "credentials_verified": d.get("verification_level") == "credentials_verified", "match": _zip_match(p.get("zip", ""), target_zip, dist, radius)}


def rank_professionals(docs: list[dict], target_zip: str, radius: int = 0) -> list[dict]:
    target_zip = target_zip.strip()
    rows = [_pro_row(d, target_zip, radius) for d in docs]
    if not target_zip:
        return rows
    return sorted(rows, key=lambda x: (_MATCH_RANK[x["match"]], x["distance_miles"] if x["distance_miles"] is not None else 99999, 0 if x["zip"] else 1, x["name"].lower()))


REPORT_TYPES = {
    "foundation": ("Foundation Statement", []),
    "agreement": ("Co-Parenting Agreement", []),
    "co_parenting": ("Co-Parenting Assessment", ["co_parenting"]),
    "medical": ("Medical Assessment", ["medical"]),
    "psychological": ("Mental Health Assessment", ["psychological"]),
    "education": ("Educational Assessment", ["education"]),
    "family_violence": ("Family Violence / Safety Assessment", ["safety", "risk", "safety_communication", "safeguards"]),
}


def _valid_reports(keys: list[str]) -> list[str]:
    bad = [k for k in keys if k not in REPORT_TYPES]
    if bad:
        raise HTTPException(status_code=400, detail=f"Unknown report type: {', '.join(bad)}")
    return list(dict.fromkeys(keys))


class HearingDateIn(BaseModel):
    hearing_date: str = ""


def _valid_date(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    try:
        return date.fromisoformat(s).isoformat()
    except ValueError:
        raise HTTPException(status_code=400, detail="Hearing date must be YYYY-MM-DD")


class ParentContactIn(BaseModel):
    role: str
    phone: str = ""
    text_mode: str = "neutral"



class DeclineIn(BaseModel):
    reason: str


class StatementIn(BaseModel):
    """Professional Report fields. The v8 'Legal Lens' template's camelCase names are accepted as aliases."""
    model_config = {"populate_by_name": True}
    role_basis: str = ""
    process_summary: str = ""
    observations: str = ""
    safety_considerations: str = ""
    next_steps: str = ""
    alignment_areas: str = Field("", validation_alias=AliasChoices("alignment_areas", "alignmentAgreements"))
    further_attention: str = Field("", validation_alias=AliasChoices("further_attention", "alignmentDisagreements"))
    partial_alignment: str = Field("", validation_alias=AliasChoices("partial_alignment", "partialAlignment"))
    alignment_summary: str = Field("", validation_alias=AliasChoices("alignment_summary", "alignmentSummary"))
    resources_considered: str = ""
    current_status: str = ""
    role: str = ""
    materials_reviewed: list[str] = []
    dynamic_score: int = 0
    framework_choices: dict = {}
    framework_custom: dict = {}
    level_change_note: str = ""
    status: str = "draft"


class CourtMessageIn(BaseModel):
    text: str


class IndividualSummariesIn(BaseModel):
    a: dict[str, str] = {}
    b: dict[str, str] = {}


def clean_summaries(body: IndividualSummariesIn) -> dict:
    """One neutral line per topic, per parent; blocks custody wording like the statement does."""
    from joint_data import QUESTIONS
    keys = {k for k, _a, _q in QUESTIONS}
    out = {}
    for role in ("a", "b"):
        vals = {k: " ".join(str(v or "").split())[:240] for k, v in getattr(body, role).items() if k in keys}
        for v in vals.values():
            if BANNED_STATEMENT_RE.search(v):
                raise HTTPException(status_code=400, detail="Summaries must not recommend custody or conservatorship outcomes. Please rephrase as a neutral topic summary.")
        out[role] = {k: v for k, v in vals.items() if v}
    return out


class SubmitIn(BaseModel):
    attest: bool = False
    include_legal_report: bool = False
    include_research_sources: bool = False
    agreement_report_id: str | None = None
    packet_mode: str | None = None  # "joint" | "individual"; None = default (individual while joint features are paused, else joint)
    preview: bool = False  # packet preview only: nothing stored, draft Legal Lens allowed


def resolve_packet_mode(doc: dict, requested: str | None) -> str:
    """Owner rule: paused → individual by default and joint is blocked; resumed → professional may choose either."""
    paused = bool(doc.get("joint_paused"))
    mode = requested or ("individual" if paused else "joint")
    if mode not in ("joint", "individual"):
        raise HTTPException(status_code=400, detail="packet_mode must be 'joint' or 'individual'")
    if mode == "joint" and paused:
        raise HTTPException(status_code=423, detail="This step isn't available right now. Your professional will follow up.")
    return mode


SUMMARY_DISCLAIMER = ("Procedural status summary generated from authorized case-status records only. It does not draw on private parent journals, raw assessment answers, "
                      "parent-professional communications, or draft material, and it is not a legal conclusion, credibility determination, or judicial recommendation.")


def _stage_signature(ref: dict, case: dict | None, packets: list) -> str:
    st = court_stage(case) if case else {"index": 0}
    return "|".join([ref.get("status", ""), str(st.get("index", 0)), str(len((case or {}).get("court_submissions") or [])),
                     ((case or {}).get("professional_statement") or {}).get("status", "none"), ",".join(sorted(p.get("status", "") for p in packets))])


HEADLINES = {
    "declined": ("Referral declined", "Declined the referral{reason}.", "Re-referral to another professional.", "Refer the matter to another approved professional."),
    "pending": ("Awaiting professional acceptance", "Referral sent; not yet accepted.", "Professional acceptance.", "None until the professional responds; consider a follow-up if no response within 5 business days."),
    "closed": ("Closed by the professional", "The professional finished the order without a court submission{reason}.", "None — order closed.", "Review the professional's closing note; refer the matter again if further assessment is needed."),
    6: ("Ready for court review", "Referral accepted; documents submitted.", "Court review.", "Review the Joint Alignment Report and Professional Assessment Statement."),
    5: ("Submission pending", "Referral accepted; Professional Statement marked ready.", "Professional submission to the court.", "None; submission expected shortly."),
    3: ("Assessments complete; professional review in progress", "Referral accepted; reviewing the Joint Report.", "Professional Assessment Statement and submission.", "None; await submission."),
    0: ("In progress with the professional", "Referral accepted; case opened.", "Parent assessments and professional review.", "None; await submission."),
}


def _headline(ref: dict, idx: int) -> tuple:
    if ref.get("status") in ("declined", "pending", "closed"):
        h = HEADLINES[ref["status"]]
        note = ref.get("decline_reason") or ref.get("closing_note")
        reason = f": {note}" if note else ""
        return (h[0], h[1].format(reason=reason), h[2], h[3])
    return HEADLINES[6 if idx >= 6 else 5 if idx == 5 else 3 if idx >= 3 else 0]


def _parents_line(case: dict | None, both: bool, done: int) -> str:
    if not case:
        return "Case not yet opened."
    if both:
        return "Both parents completed the ordered assessments."
    return f"{done} of 2 parents completed the assessment." if case.get("status") != "draft" else "Parents not yet invited."


def _joint_line(case: dict | None, idx: int, both: bool, done: int) -> str:
    if idx >= 5:
        return "100% complete and professionally reviewed."
    if idx == 4:
        return "Complete; under professional review."
    if both:
        return "Complete; report pending professional review."
    return f"{done * 50}% complete." if case else "Not started."


def _statement_line(stmt: dict, subs: list) -> str:
    if subs:
        return f"Submitted (version {subs[-1]['version']}, {subs[-1]['submitted_at'][:10]})."
    return "Ready; not yet submitted." if stmt.get("status") == "ready" else "In draft." if stmt else "Not started."


def _communication_line(ref: dict, subs: list, latest_resp: dict | None) -> str:
    if subs:
        comm = f"Final reports submitted to the court portal on {subs[-1]['submitted_at'][:10]}."
        if latest_resp:
            comm += f" Court {'acknowledged receipt' if latest_resp['kind'] == 'acknowledged' else 'requested clarification'} on {latest_resp['at'][:10]}."
        return comm
    if ref.get("responded_at"):
        return f"Professional {ref['status']} the referral on {ref['responded_at'][:10]}."
    return f"Referral sent on {ref.get('created_at', '')[:10]}."


def build_status_summary(ref: dict, case: dict | None, packets: list) -> dict:
    """Rule-based, court-facing snapshot. Uses only stage/audit facts the court is authorized to see."""
    stage = referral_stage(ref, case)
    idx = stage["index"]
    responses = (case or {}).get("responses", {})
    done = sum(1 for k in ("a", "b") if responses.get(k))
    both = done == 2
    stmt = (case or {}).get("professional_statement") or {}
    subs = (case or {}).get("court_submissions") or []
    latest_resp = max((x for p in packets for x in p.get("responses") or []), key=lambda x: x.get("at", ""), default=None)
    current, prof, outstanding, nxt = _headline(ref, idx)
    return {"current_status": current, "professional": prof, "parents": _parents_line(case, both, done), "joint_assessment": _joint_line(case, idx, both, done),
            "professional_statement": _statement_line(stmt, subs), "recent_communication": _communication_line(ref, subs, latest_resp),
            "outstanding": outstanding, "next_action": nxt, "stage_label": stage["label"],
            "generated_at": _iso(_now()), "signature": _stage_signature(ref, case, packets), "disclaimer": SUMMARY_DISCLAIMER}


def hearing_overdue(x: dict, today: date | None = None) -> bool:
    """True when the hearing is within 7 days (or past) and the referral has not been submitted."""
    hd = x.get("hearing_date")
    if not hd or x.get("status") not in ("pending", "accepted"):
        return False
    try:
        return (date.fromisoformat(hd) - (today or _now().date())).days <= 7
    except ValueError:
        return False


def hearing_alert(x: dict, today: date | None = None) -> dict | None:
    """'Hearing in N days — report not yet filed' for the professional's card, the judge's list and both digests (same rule as hearing_overdue)."""
    if not hearing_overdue(x, today) or x.get("filed_report"):
        return None
    days = (date.fromisoformat(x["hearing_date"]) - (today or _now().date())).days
    text = "Hearing today — report not yet filed" if days == 0 else f"Hearing in {days} day{'s' if days != 1 else ''} — report not yet filed" if days > 0 else f"Hearing was {-days} day{'s' if days != -1 else ''} ago — report not filed"
    return {"days": days, "text": text}


BANNED_STATEMENT_RE = re.compile(r"\b(should (be awarded|have|get) (sole|primary|joint) (custody|conservatorship)|award(ed)? custody|recommend(s|ed)? (sole|primary) (custody|conservatorship))\b", re.I)


def _framework_fields(body: StatementIn, doc: dict, library: dict | None) -> dict:
    score = max(1, min(10, int(body.dynamic_score)))
    choices = {k: [str(x) for x in v][:50] for k, v in body.framework_choices.items() if isinstance(v, list)}
    custom = {k: [str(x).strip()[:300] for x in v if str(x).strip()][:10] for k, v in body.framework_custom.items() if isinstance(v, list)}
    return {"dynamic_score": score, "framework_choices": choices, "framework_custom": custom,
            "framework": framework_block(score, choices, custom, (joint_findings(doc) or {}).get("subject_options"), library)}


def _assert_statement_ready(st: dict, prev) -> None:
    if st["level_changed_from"] and not st["level_change_note"]:
        raise HTTPException(status_code=400, detail=f"The Ability Level changed from {prev} to {st['dynamic_score']} since the last submission. Add a neutral one-line reason for the court.")
    if not all(st[k] for k in ("role_basis", "process_summary", "observations", "next_steps")):
        raise HTTPException(status_code=400, detail="Complete role, process, observations and next steps before marking the statement ready")


def _statement_base(body: StatementIn) -> dict:
    st = {k: getattr(body, k).strip()[:5000] for k in STATEMENT_FIELDS}
    st["role"] = body.role.strip()[:80]
    st["materials_reviewed"] = [m for m in body.materials_reviewed if m in STATEMENT_MATERIALS][:20]
    st["level_change_note"] = body.level_change_note.strip()[:300]
    return st


def _level_changed_from(doc: dict, st: dict):
    prev = (doc.get("court_submissions") or [{}])[-1].get("level_score")
    return prev if prev and st.get("dynamic_score") and prev != st["dynamic_score"] else None


def _assert_neutral(st: dict) -> None:
    if BANNED_STATEMENT_RE.search(" ".join(st[k] for k in STATEMENT_FIELDS) + " " + st["level_change_note"]):
        raise HTTPException(status_code=400, detail="The statement must not recommend custody or conservatorship outcomes. Please rephrase as facilitation observations.")


def validated_statement(body: StatementIn, doc: dict, library: dict | None = None) -> dict:
    """Normalize + validate a Professional Statement payload; blocks custody recommendations."""
    status = body.status if body.status in ("draft", "ready") else "draft"
    st = _statement_base(body)
    if body.dynamic_score:
        st.update(_framework_fields(body, doc, library))
    st["level_changed_from"] = _level_changed_from(doc, st)
    if status == "ready":
        _assert_statement_ready(st, (doc.get("court_submissions") or [{}])[-1].get("level_score"))
    _assert_neutral(st)
    st.update({"status": status, "updated_at": _iso(_now()), "version": ((doc.get("professional_statement") or {}).get("version") or 0) + 1})
    return st


def assert_submittable(doc: dict, body: SubmitIn) -> dict:
    """Preconditions for a frozen court submission; returns the court block."""
    court = doc.get("court") or {}
    if not court.get("judge_email"):
        raise HTTPException(status_code=400, detail="This case was not referred by a court. Use Court Packets to send it to a judge directly.")
    if not (doc.get("responses", {}).get("a") and doc.get("responses", {}).get("b")):
        raise HTTPException(status_code=400, detail="Both parents must complete their assessments first")
    from court_notices import parents_missing_ack
    missing = parents_missing_ack(doc)
    if missing:
        raise HTTPException(status_code=400, detail=f"Parent {' and Parent '.join(r.upper() for r in missing)} must acknowledge the three Important Notices before anything is finalized for the court")
    if not body.preview and (doc.get("professional_statement") or {}).get("status") != "ready":
        raise HTTPException(status_code=400, detail="Sign and finalize the Legal Lens Report (Part 3 and attestation) before submitting")
    if not body.attest:
        raise HTTPException(status_code=400, detail="Please attest before submitting to the court")
    return court


def _case_checklist(x: dict, stage: dict, done: list) -> list[dict]:
    idx = stage["index"]
    items = [("Court referral sent", True), ("Professional accepted", x["status"] in ("accepted", "submitted", "closed")), ("Parents invited", idx >= 2),
             ("Parent A completed assessment", done[0]), ("Parent B completed assessment", done[1]), ("Joint Report generated", idx >= 4),
             ("Professional Statement ready", idx >= 5), ("Submitted to court", idx >= 6)]
    return [{"label": label, "done": ok} for label, ok in items]


def _court_report_view(case: dict, packet: dict) -> dict:
    """Neutral, court-facing organization of a submitted Joint Report (no per-parent text)."""
    rep = generate_joint_report(case)
    return {"key": case.get("subject"), "label": case.get("subject_label"), "case_code": case.get("case_code"), "version": packet["submission_version"], "packet_id": packet["id"],
            "alignment": rep.get("alignment_statements") or [],
            "differences": [f"Parents expressed different perspectives regarding {d.get('area', '').lower()}." for d in (rep.get("differences") or []) if isinstance(d, dict)],
            "child_focused": rep.get("child_needs") or []}


def _submitted_material(case: dict | None, packets: list, done: list) -> tuple[list, dict | None, dict | None]:
    if case and packets:
        report = _court_report_view(case, packets[0])
        counts = {"alignment_areas": len(report["alignment"]), "discussion_areas": len(report["differences"]), "completion_pct": 100}
        statement = {**(packets[0].get("statement") or {}), "professional_name": packets[0].get("professional_name"), "submitted_at": packets[0].get("created_at"), "packet_id": packets[0]["id"],
                     "legal_report_included": packets[0].get("legal_report_included", False), "legal_version": packets[0].get("legal_version"), "legal_sha256": packets[0].get("legal_sha256", ""),
                     "legal_summary": packets[0].get("legal_summary"),
                     "agreement_included": packets[0].get("agreement_included", False), "agreement_sha256": packets[0].get("agreement_sha256", ""), "agreement_card": packets[0].get("agreement_card")}
        return [report], counts, statement
    if case:
        return [], {"alignment_areas": None, "discussion_areas": None, "completion_pct": int(sum(done) / 2 * 100)}, None
    return [], None, None


def judicial_case_payload(x: dict, case: dict | None, packets: list, referral_public) -> dict:
    """Judicial case view: procedural status, authorized (submitted) reports and statement only. Never raw parent answers."""
    stage = referral_stage(x, case)
    responses = (case or {}).get("responses", {})
    done = [bool(responses.get("a")), bool(responses.get("b"))]
    reports, counts, statement = _submitted_material(case, packets, done)
    return {"referral": referral_public(x), "case_code": x.get("case_code") or (case or {}).get("case_code"), "stage": stage, "checklist": _case_checklist(x, stage, done),
            "parents_invited": 2 if case and (x.get("invites_emailed") or responses) else 0, "parents_participating": sum(done), "status_summary": x.get("status_summary"), "counts": counts,
            "reports": reports, "statement": statement, "level_history": level_history(packets),
            "submissions": [{"version": p["submission_version"], "packet_id": p["id"], "at": p["created_at"], "sha256": p.get("sha256"), "superseded": p.get("superseded", False),
                             "packet_label": p.get("packet_label") or "Joint Report"} for p in packets],
            "communication_summary": x.get("communication_summary"), "disclaimer": SUMMARY_DISCLAIMER}


@dataclass(frozen=True)
class Ctx:
    """Dependencies shared by every court route factory (replaces 8 positional arguments)."""
    db: object
    get_current_user: object
    app_url: object
    send_email: object
    email_from_name: str
    logger: object
    log_report_event: object
    h: dict = field(default_factory=dict)


async def _load_judge_referral(db, ref_id: str, user: dict) -> dict:
    x = await db.court_referrals.find_one({"id": ref_id, "judge_id": user["_id"]}, {"_id": 0})
    if not x:
        raise HTTPException(status_code=404, detail="Referral not found")
    return x


async def _case_and_packets(db, x: dict, submitted_only: bool = False) -> tuple[dict | None, list]:
    if not x.get("case_id"):
        return None, []
    case = await db.joint_reports.find_one({"id": x["case_id"]}, {"_id": 0})
    if submitted_only:
        packets = await db.court_packets.find({"report_id": x["case_id"], "submission_version": {"$exists": True}}, {"_id": 0, "token_hash": 0, "code_hash": 0, "sessions": 0}).sort("submission_version", -1).to_list(50)
    else:
        packets = await db.court_packets.find({"report_id": x["case_id"]}, {"_id": 0, "responses": 1, "status": 1}).to_list(50)
    return case, packets


def file_public(p: dict | None) -> dict | None:
    """Metadata only for a stored PDF (court order / filed report) — never the storage path."""
    if not p:
        return None
    out = {k: p.get(k) for k in ("filename", "size", "uploaded_at", "uploaded_by_name", "filed_at", "sha256", "no_parent_participation")}
    out["receipt"] = bool(p.get("receipt"))
    return out


PROTECTIVE_ORDER_BLOCK = "Protective order in place: the parents must never be contacted or scheduled together. Work with each parent separately."


def assert_no_joint_contact(doc: dict | None) -> None:
    if doc and doc.get("protective_order"):
        raise HTTPException(status_code=409, detail=PROTECTIVE_ORDER_BLOCK)


def _judge_row(x: dict, case: dict | None, packets: list, referral_public) -> dict:
    """One row of the Judicial Dashboard table."""
    stage = referral_stage(x, case)
    item = {**referral_public(x), "stage": stage}
    if case:
        item.update({"case_code": case.get("case_code"), "submissions": len(case.get("court_submissions") or []),
                     "parents_done": sum(1 for k in ("a", "b") if case.get("responses", {}).get(k)),
                     "statement_status": (case.get("professional_statement") or {}).get("status")})
    saved = x.get("status_summary")
    item["status_summary"] = {**saved, "outdated": saved.get("signature") != _stage_signature(x, case, packets)} if saved else None
    return item


async def _court_event(db, case_id: str | None, action: str, user: dict, at: str | None = None) -> None:
    if case_id:
        await db.access_events.insert_one({"report_id": case_id, "kind": "court", "action": action, "at": at or _iso(_now()), "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Court"})


async def _email_hearing_set(c: "Ctx", x: dict, user: dict, hd: str) -> None:
    pro = await c.db.users.find_one({"_id": x["professional_id"]}, {"name": 1, "email": 1})
    if not (pro and pro.get("email") and hd):
        return
    try:
        await c.send_email(to=pro["email"], case_id=x.get("case_id") or x["id"], kind="hearing_date", to_role="Professional", subject=f"Hearing date set - Cause No. {x['cause_number']}",
                           html=('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
                                 f"<p>Hi {escape(pro.get('name', ''))},</p><p>{escape(user.get('name', 'The court'))} has set the hearing for Cause No. {escape(x['cause_number'])} on <strong>{hd}</strong>. "
                                 "Align will remind you one week before if the Joint Report and Professional Statement have not yet been submitted.</p>"
                                 f'<p><a href="{c.app_url()}/orders" style="color:#5B2A86">Open Court Orders</a></p>'
                                 f'<p style="font-size:12px;color:#888">Sent by {escape(c.email_from_name)}.</p></td></tr></table>'))
    except Exception as exc:
        c.logger.warning("hearing date email failed: %s", exc)


def _shared(db, get_current_user, app_url, send_email, email_from_name, logger, log_report_event) -> dict:
    """Helpers shared by the judge and professional route groups."""

    def referral_public(x: dict) -> dict:
        out = {k: x.get(k) for k in ("id", "judge_name", "judge_email", "court_name", "cause_number", "subject", "child_initials", "parent_a_name", "parent_a_email",
                                     "parent_b_name", "parent_b_email", "parent_a_phone", "parent_b_phone", "parent_a_text_mode", "parent_b_text_mode", "texts_sent_at",
                                     "note", "professional_id", "professional_name", "status", "decline_reason", "closing_note", "closed_at", "case_id", "created_at", "responded_at", "hearing_date", "case_code", "communication_summary", "parties_zip", "professional_zip", "professional_distance_miles", "invites_emailed", "invites_emailed_at",
                                     "protective_order", "instructions_updated_at", "referral_order", "family_violence_alleged", "completion_deadline", "legal_report_ordered", "legal_report_due")}
        out["protective_order"] = bool(x.get("protective_order"))
        out["court_order_pdf"], out["filed_report"] = file_public(x.get("court_order_pdf")), file_public(x.get("filed_report"))
        out["overdue"] = hearing_overdue(x)
        out["hearing_alert"] = hearing_alert(x)
        out["requested_reports"] = [{"key": k, "label": REPORT_TYPES[k][0], "subjects": REPORT_TYPES[k][1]} for k in (x.get("requested_reports") or []) if k in REPORT_TYPES]
        return out

    async def require_judge(user: dict) -> None:
        if user.get("role") != "judge":
            raise HTTPException(status_code=403, detail="Court accounts only")
        if not user.get("approved"):
            raise HTTPException(status_code=403, detail="Your court account is awaiting SA CoParents approval")

    def require_pro(user: dict) -> None:
        if user.get("role") not in ("professional", "admin") or not user.get("approved", True):
            raise HTTPException(status_code=403, detail="Approved professional accounts only")

    async def pro_profile(pid: str) -> dict:
        u = await db.users.find_one({"_id": pid}, {"name": 1, "email": 1, "profile": 1, "verification_level": 1}) or {}
        prof = u.get("profile") or {}
        return {"name": u.get("name", ""), "email": u.get("email", ""), "credentials_verified": u.get("verification_level") == "credentials_verified",
                **{k: prof.get(k, "") for k in ("pro_role", "organization", "license_number", "phone", "city", "state")}}

    return {'referral_public': referral_public, 'require_judge': require_judge, 'require_pro': require_pro, 'pro_profile': pro_profile}


def _judge_routes(c: Ctx) -> APIRouter:
    db, get_current_user, app_url, send_email, email_from_name, logger, h = c.db, c.get_current_user, c.app_url, c.send_email, c.email_from_name, c.logger, c.h
    r = APIRouter()
    referral_public, require_judge = h["referral_public"], h["require_judge"]
    # ---------- judge: refer ----------

    @r.get("/court-dashboard/report-guide")
    async def report_guide(user=Depends(get_current_user)):
        from lens_walkthrough import DISTINCTIONS, QUESTION_OF_SECTION, READER_INTRO, SCALE_NOTE, SIX_QUESTIONS, SOURCE_LEGEND, SOURCE_OF_SECTION, WALKTHROUGH
        await require_judge(user)
        return {"intro": READER_INTRO, "scale": SCALE_NOTE, "questions": [{"q": q, "sections": s} for q, s in SIX_QUESTIONS],
                "legend": [{"kind": k, "label": lb, "desc": d} for k, lb, d in SOURCE_LEGEND], "distinctions": [{"a": a, "b": b, "note": n} for a, b, n in DISTINCTIONS],
                "sections": [{"n": i, "title": t, "what": w, "guardrail": g, "question": QUESTION_OF_SECTION[i], "source": SOURCE_OF_SECTION[i]} for i, (t, w, _h, g) in enumerate(WALKTHROUGH, 1)]}

    @r.get("/court-dashboard/professionals")
    async def referable_professionals(zip: str = "", radius: int = 0, user=Depends(get_current_user)):
        await require_judge(user)
        docs = await db.users.find({"role": {"$in": ["professional", "admin"]}, "approved": True, "profile.accept_court_referrals": {"$ne": False}},
                                   {"name": 1, "profile": 1, "verification_level": 1}).sort("name", 1).to_list(500)
        return rank_professionals(docs, zip, max(0, min(radius, 500)))

    @r.post("/court-dashboard/referrals")
    async def create_referral(body: ReferralIn, user=Depends(get_current_user)):
        await require_judge(user)
        pro = await db.users.find_one({"_id": body.professional_id, "approved": True, "role": {"$in": ["professional", "admin"]}}, {"name": 1, "email": 1, "profile": 1})
        if not pro:
            raise HTTPException(status_code=404, detail="Professional not found or not approved")
        if not body.cause_number.strip():
            raise HTTPException(status_code=400, detail="Cause number is required")
        for k, label in (("parent_a_name", "Parent A name"), ("parent_a_email", "Parent A email"), ("parent_b_name", "Parent B name"), ("parent_b_email", "Parent B email")):
            if not getattr(body, k).strip():
                raise HTTPException(status_code=400, detail=f"{label} is required so each parent receives their own private link")
        if body.parent_a_email.strip().lower() == body.parent_b_email.strip().lower():
            raise HTTPException(status_code=400, detail="Each parent needs a different email address")
        body.requested_reports = ["family_violence"] + [k for k in body.requested_reports if k != "family_violence"]  # safety screen is always included, and first
        ref = _new_referral(body, user, pro)
        case, invites = await _open_case_for_referral(db, ref, pro)
        ref["case_id"] = case["id"]
        ref["invites_emailed"] = False
        if body.email_parents:
            await _email_parents_for_court(ref, pro, invites, send_email, logger)
            ref["invites_emailed"], ref["invites_emailed_at"], ref["invites_emailed_by"] = True, _iso(_now()), "court"
            await db.joint_reports.update_one({"id": case["id"]}, {"$set": {"invites_sent_at": ref["invites_emailed_at"]}})
        await db.court_referrals.insert_one(ref)
        try:
            await send_email(to=pro["email"], case_id=ref["id"], kind="court_referral", to_role="Professional", subject=f"Court referral from {user.get('name', 'the court')} - Cause No. {ref['cause_number']}",
                             html=_referral_email_html(ref, pro, app_url, email_from_name))
        except Exception as exc:
            logger.warning("referral email failed: %s", exc)
        return referral_public(ref)

    return r


async def _open_case_for_referral(db, ref: dict, pro: dict) -> tuple[dict, list]:
    """Open the case and both private parent invitations the moment the court submits. Tokens are created but not emailed
    (the professional sends them after accepting, unless the court chose to email the parents itself)."""
    from joint_data import SAFETY_SUBJECT_KEYS
    from joint_helpers import InviteSpec, create_invitation
    from server import resolve_subjects
    main = next((k for k in ref["requested_reports"] if REPORT_TYPES[k][1] and k != "family_violence"), None) or next((k for k in ref["requested_reports"] if REPORT_TYPES[k][1]), "co_parenting")
    keys = REPORT_TYPES[main][1]
    subject, subject_keys, label = resolve_subjects(keys[0], keys if len(keys) > 1 else [], "")
    rid, now = str(uuid.uuid4()), _iso(_now())
    doc = {"id": rid, "subject": subject, "subjects": subject_keys, "subject_label": label, "is_safety": all(k in SAFETY_SUBJECT_KEYS for k in subject_keys), "kind": "joint_report",
           "case_code": ref["case_code"], "case_reference": f"Cause No. {ref['cause_number']}", "child_name": ref.get("child_initials") or "Child",
           "created_by": pro["_id"], "creator_role": "professional", "professional_id": pro["_id"], "professional_name": pro.get("name", ""), "shared_with": [],
           "participants": {"a": {"user_id": None, "name": ref["parent_a_name"], "email": ref["parent_a_email"], "gender": ""},
                            "b": {"user_id": None, "name": ref["parent_b_name"], "email": ref["parent_b_email"], "gender": ""}},
           "responses": {}, "status": "pending_invite", "created_at": now, "court_referral_id": ref["id"], "opened_by_court": True, "protective_order": bool(ref.get("protective_order")),
           "court": {k: ref.get(k, "") for k in ("judge_id", "judge_name", "judge_email", "court_name", "cause_number")}}
    await db.joint_reports.insert_one(doc)
    invites = []
    for role in ("a", "b"):
        invites.append(await create_invitation(InviteSpec(report_id=rid, role=role, invitee_name=ref[f"parent_{role}_name"], invitee_email=ref[f"parent_{role}_email"],
                                                          inviter_name=pro.get("name", "A professional"), child_name=doc["child_name"], subject_label=label, code=ref["case_code"], via_professional=True, notify=False)))
    return doc, invites


def _court_invite_html(ref: dict, pro: dict, inv: dict, email_from_name: str) -> str:
    from core import invite_link
    from joint_helpers import court_ordered_video_html, court_professional_notice_html
    link = invite_link(inv["token"])
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
            f"<p>Hi {escape(inv.get('invitee_name') or 'there')},</p>"
            f"<p>The <strong>{escape(ref.get('court_name') or 'court')}</strong> (Cause No. {escape(ref['cause_number'])}) has referred your family to SA CoParents Align and asked "
            f"<strong>{escape(pro.get('name', 'an approved professional'))}</strong> to guide the process. It begins with a short private check-in, then your own assessment, each completed on your own and in your own time. "
            "Nothing you enter is shown to the other parent.</p>"
            + court_ordered_video_html() + court_professional_notice_html(inv["token"]) +
            "<p>Please complete it on a device only you can access.</p>"
            f'<p>Your private participation code is:</p><p><strong style="font-size:18px;letter-spacing:2px">{escape(inv["code"])}</strong></p>'
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 24px;text-decoration:none;border-radius:6px">Get started privately</a></p>'
            f"<p>Questions about this invitation? Reply to this email and it goes to {escape(pro.get('name', 'the professional'))}, not to the court.</p>"
            "<p>Please do not forward this invitation.</p>"
            f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)} on behalf of the court. If the button does not work, sign in and enter your participation code instead.</p></td></tr></table>')


async def _email_parents_for_court(ref: dict, pro: dict, invites: list, send_email, logger) -> None:
    from email_utils import EMAIL_FROM_NAME
    for inv in invites:
        try:
            await send_email(to=inv["invitee_email"], subject=f"An invitation from SA CoParents - referred by the {ref.get('court_name') or 'court'}", html=_court_invite_html(ref, pro, inv, EMAIL_FROM_NAME),
                             reply_to=pro.get("email"), case_id=inv["report_id"], kind="invitation", to_role=f"Parent {inv['role'].upper()}")
        except Exception as exc:
            logger.warning("court parent invite email failed: %s", exc)


def _new_referral(body: ReferralIn, user: dict, pro: dict) -> dict:
    reports = _valid_reports(body.requested_reports)
    parties_zip = body.parties_zip.strip()[:10]
    return {"id": str(uuid.uuid4()), "judge_id": user["_id"], "judge_name": user.get("name", ""), "judge_email": user["email"].lower(),
            "professional_zip": ((pro.get("profile") or {}).get("zip") or "")[:10], "professional_distance_miles": zip_distance_miles((pro.get("profile") or {}).get("zip", ""), parties_zip) if parties_zip else None,
            "court_name": body.court_name.strip()[:160] or (user.get("profile") or {}).get("organization", ""), "cause_number": body.cause_number.strip()[:80],
            "subject": body.subject or "communication", "child_initials": body.child_initials.strip()[:10], "parent_a_name": body.parent_a_name.strip()[:120],
            "parent_a_email": body.parent_a_email.strip().lower()[:200], "parent_b_name": body.parent_b_name.strip()[:120], "parent_b_email": body.parent_b_email.strip().lower()[:200],
            "note": body.note.strip()[:2000], "protective_order": bool(body.protective_order), "hearing_date": _valid_date(body.hearing_date), "requested_reports": reports, "parties_zip": parties_zip, "professional_id": pro["_id"], "professional_name": pro.get("name", ""),
            "parent_a_phone": _phone(body.parent_a_phone), "parent_b_phone": _phone(body.parent_b_phone),
            "parent_a_text_mode": _text_mode(body.parent_a_text_mode), "parent_b_text_mode": _text_mode(body.parent_b_text_mode),
            "status": "pending", "created_at": _iso(_now()), "case_code": new_case_code(_main_report_subject(reports))}


def _phone(raw: str) -> str:
    from sms import normalize_phone
    return normalize_phone(raw) if (raw or "").strip() else ""


def _text_mode(raw: str) -> str:
    return raw if raw in ("none", "neutral", "link") else "neutral"


async def text_parents_for_referral(db, ref: dict, pro: dict, invites: list) -> dict:
    """Text each parent who has a mobile number and a text mode other than 'none'. Returns {sent, skipped:[{role, reason}]}."""
    from core import invite_link
    from sms import parent_text_body, send_sms, sms_configured
    out = {"sent": 0, "skipped": []}
    if not sms_configured():
        out["skipped"] = [{"role": r, "reason": "texting not configured"} for r in ("a", "b")]
        return out
    for inv in invites:
        role = inv["role"]
        phone, mode = ref.get(f"parent_{role}_phone") or "", ref.get(f"parent_{role}_text_mode") or "neutral"
        if not phone:
            out["skipped"].append({"role": role, "reason": "no mobile number"})
            continue
        if mode == "none":
            out["skipped"].append({"role": role, "reason": "judge chose no text"})
            continue
        res = await send_sms(phone, parent_text_body(mode, pro.get("name", "your professional"), invite_link(inv["token"]), inv["code"]), case_id=inv["report_id"], kind="invitation_sms", to_role=f"Parent {role.upper()}")
        if res.get("ok"):
            out["sent"] += 1
        else:
            out["skipped"].append({"role": role, "reason": res.get("error", "failed")})
    if out["sent"]:
        now = _iso(_now())
        await db.court_referrals.update_one({"id": ref["id"]}, {"$set": {"texts_sent_at": now}})
        await db.access_events.insert_one({"report_id": ref.get("case_id"), "kind": "lifecycle", "action": f"Invitation text sent to {out['sent']} parent(s) by the professional", "at": now,
                                           "by": pro["_id"], "by_name": pro.get("name", ""), "by_role": "Professional"})
    return out


def _main_report_subject(reports: list[str]) -> str:
    """The main case is the first non-safety report (safety always runs alongside), so the Case ID prefix follows it."""
    main = next((k for k in reports if REPORT_TYPES[k][1] and k != "family_violence"), None) or next((k for k in reports if REPORT_TYPES[k][1]), None)
    return REPORT_TYPES[main][1][0] if main else "co_parenting"


def _referral_email_html(ref: dict, pro: dict, app_url, email_from_name: str) -> str:
    zip_line = ""
    if ref.get("parties_zip"):
        dist = ref.get("professional_distance_miles")
        zip_line = f"<p>Parties' ZIP: <strong>{escape(ref['parties_zip'])}</strong>" + (f" — about {dist} miles from your practice ZIP {escape(ref.get('professional_zip') or '')}." if dist is not None else ".") + "</p>"
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
            f"<p>Hi {escape(pro.get('name', ''))},</p><p><strong>{escape(ref['judge_name'])}</strong> ({escape(ref['court_name'] or 'court')}) has referred a co-parenting matter to you "
            f"(Cause No. {escape(ref['cause_number'])}). Both parents' private links are already prepared. "
            + ("The court has emailed each parent their link; accept the referral to open the case." if ref.get("invites_emailed") else "Accept it in your dashboard, then send each parent their private link with one click.")
            + f" The Joint Report and your Professional Statement return to the court through Align.</p>{zip_line}"
            f'<p><a href="{app_url()}/dashboard" style="color:#5B2A86">Open Court Referrals</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)}.</p></td></tr></table>')


def _judge_case_routes(c: Ctx) -> APIRouter:
    """Judge: list referrals, judicial case view, AI status summary, hearing date."""
    r, db, get_current_user = APIRouter(), c.db, c.get_current_user
    referral_public, require_judge = c.h["referral_public"], c.h["require_judge"]

    @r.get("/court-dashboard/referrals")
    async def judge_referrals(user=Depends(get_current_user)):
        await require_judge(user)
        from orders import parents_progress_for_cases
        refs = await db.court_referrals.find({"judge_id": user["_id"]}, {"_id": 0}).sort("created_at", -1).to_list(300)
        loaded = [(x, *await _case_and_packets(db, x)) for x in refs]
        progress = await parents_progress_for_cases([case for _, case, _ in loaded if case])
        return [{**_judge_row(x, case, packets, referral_public), "parents_progress": progress.get(case["id"]) if case else None} for x, case, packets in loaded]

    @r.post("/court-dashboard/referrals/{ref_id}/refresh-summary")
    async def refresh_summary(ref_id: str, user=Depends(get_current_user)):
        await require_judge(user)
        x = await _load_judge_referral(db, ref_id, user)
        case, packets = await _case_and_packets(db, x)
        summary = build_status_summary(x, case, packets)
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"status_summary": summary}})
        await _court_event(db, x.get("case_id"), f"Court status summary refreshed by {user.get('name', '')}", user, summary["generated_at"])
        return {**summary, "outdated": False}

    @r.get("/court-dashboard/cases/{ref_id}")
    async def judge_case(ref_id: str, user=Depends(get_current_user)):
        await require_judge(user)
        x = await _load_judge_referral(db, ref_id, user)
        case, packets = await _case_and_packets(db, x, submitted_only=True)
        from orders import parents_progress_for_cases
        progress = (await parents_progress_for_cases([case])).get(case["id"]) if case else None
        return {**judicial_case_payload(x, case, packets, referral_public), "parents_progress": progress}

    @r.patch("/court-dashboard/referrals/{ref_id}/hearing-date")
    async def set_hearing_date(ref_id: str, body: HearingDateIn, user=Depends(get_current_user)):
        await require_judge(user)
        x = await _load_judge_referral(db, ref_id, user)
        hd = _valid_date(body.hearing_date)
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"hearing_date": hd}, "$unset": {"hearing_reminder_sent": ""}})
        await _court_event(db, x.get("case_id"), f"Hearing date {'set to ' + hd if hd else 'cleared'} by {user.get('name', '')}", user)
        await _email_hearing_set(c, x, user, hd)
        return {"ok": True, "hearing_date": hd}

    return r


async def run_hearing_reminders(db, send_email, app_url, email_from_name, logger, today: date | None = None) -> int:
    """Email professional + judge 7 days before a hearing when the referral is not yet submitted."""
    today = today or _now().date()
    cutoff = (today + timedelta(days=7)).isoformat()
    refs = await db.court_referrals.find({"hearing_date": {"$gt": "", "$lte": cutoff, "$gte": today.isoformat()}, "status": {"$in": ["pending", "accepted"]},
                                          "hearing_reminder_sent": {"$in": [None]}}, {"_id": 0}).to_list(500)
    sent = 0
    for x in refs:
        pro = await db.users.find_one({"_id": x["professional_id"]}, {"name": 1, "email": 1}) or {}
        days = (date.fromisoformat(x["hearing_date"]) - today).days
        cause = escape(x["cause_number"])
        foot = f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)}.</p></td></tr></table>'
        head = '<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
        try:
            if pro.get("email"):
                await send_email(to=pro["email"], case_id=x.get("case_id") or x["id"], kind="hearing_reminder", to_role="Professional", subject=f"Hearing in {days} days - Cause No. {x['cause_number']} not yet submitted",
                                 html=(head + f"<p>Hi {escape(pro.get('name', ''))},</p><p>The hearing for Cause No. {cause} ({escape(x.get('court_name') or 'court')}) is on <strong>{x['hearing_date']}</strong>. "
                                       "The Professional Legal Report (with your Professional Statement) and the Joint Alignment Report have not yet been submitted to the court.</p>"
                                       f'<p><a href="{app_url()}/orders" style="color:#5B2A86">Open Court Orders</a></p>' + foot))
            await send_email(to=x["judge_email"], case_id=x.get("case_id") or x["id"], kind="hearing_reminder", to_role="Court", subject=f"Hearing in {days} days - Cause No. {x['cause_number']} awaiting submission",
                             html=(head + f"<p>Your Honor,</p><p>The hearing for Cause No. {cause} is on <strong>{x['hearing_date']}</strong>. The referred professional, {escape(x.get('professional_name', ''))}, "
                                   "has not yet submitted the Professional Legal Report and Joint Alignment Report. The professional has been reminded as well.</p>"
                                   f'<p><a href="{app_url()}/court-dashboard" style="color:#5B2A86">Open Court Dashboard</a></p>' + foot))
        except Exception as exc:
            logger.warning("hearing reminder failed for %s: %s", x["id"], exc)
            continue
        now = _iso(_now())
        await db.court_referrals.update_one({"id": x["id"]}, {"$set": {"hearing_reminder_sent": now}})
        if x.get("case_id"):
            await db.access_events.insert_one({"report_id": x["case_id"], "kind": "lifecycle", "action": f"Hearing reminder emailed (hearing {x['hearing_date']})",
                                               "at": now, "by": "system", "by_name": "SA CoParents Align", "by_role": "System"})
        sent += 1
    return sent


async def run_hearing_day_notices(db, send_email, app_url, email_from_name, logger, today: date | None = None) -> int:
    """Morning of the hearing: when the report is still not filed, email the judge (one-click link to the case thread) and drop a bell notification. Once per referral."""
    import uuid as _uuid
    today = today or _now().date()
    refs = await db.court_referrals.find({"hearing_date": today.isoformat(), "status": {"$in": ["pending", "accepted"]}, "filed_report": {"$in": [None]}, "hearing_day_notice_sent": {"$in": [None]}}, {"_id": 0}).to_list(500)
    sent = 0
    for x in refs:
        claimed = await db.court_referrals.update_one({"id": x["id"], "hearing_day_notice_sent": {"$in": [None]}}, {"$set": {"hearing_day_notice_sent": _iso(_now())}})
        if claimed.modified_count != 1:
            continue
        cause, pro_name = escape(x.get("cause_number") or ""), escape(x.get("professional_name") or "the assigned professional")
        thread_link = f"{app_url()}/court/case/{x['id']}#thread"
        stage = "not yet accepted the order" if x.get("status") == "pending" else "not yet filed the report"
        ordered_report = (f" The Court ordered a <strong>Professional Legal Report</strong> in the Order of Referral (due {escape(x.get('legal_report_due') or '')})." if x.get("legal_report_ordered") else "")
        html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
                f"<p>Your Honor,</p><p>The hearing for <strong>Cause No. {cause}</strong> ({escape(x.get('court_name') or 'court')}) is <strong>today, {x['hearing_date']}</strong>. "
                f"{pro_name} has {stage} in SA CoParents Align.{ordered_report}</p>"
                f'<p><a href="{thread_link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">Message {pro_name}</a></p>'
                f'<p style="font-size:13px;color:#555">The link opens the case in your Judicial Portal at the court–professional thread; messages are logged to the case record. '
                f'<a href="{app_url()}/court-dashboard" style="color:#5B2A86">Open the portal</a> instead.</p>'
                f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)}. Procedural status only — no parent answers or messages are included.</p></td></tr></table>')
        try:
            await send_email(to=x["judge_email"], case_id=x.get("case_id") or x["id"], kind="hearing_today", to_role="Court", subject=f"Hearing today - Cause No. {x.get('cause_number') or ''} - report not filed", html=html)
        except Exception as exc:
            logger.warning("hearing-day notice failed for %s: %s", x["id"], exc)
            await db.court_referrals.update_one({"id": x["id"]}, {"$unset": {"hearing_day_notice_sent": ""}})
            continue
        # The professional gets the same-morning alert with a one-click "File with court" link (opens the order with the filing panel in view).
        pro = await db.users.find_one({"_id": x["professional_id"]}, {"name": 1, "email": 1}) or {}
        if pro.get("email"):
            file_link = f"{app_url()}/orders?case={x.get('case_id') or ''}&order={x['id']}#file-{x['id']}"
            action = "accept the order and file your report" if x.get("status") == "pending" else "file your final report"
            pro_html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
                        f"<p>Hi {escape(pro.get('name', ''))},</p><p>The hearing for <strong>Cause No. {cause}</strong> ({escape(x.get('court_name') or 'court')}, {escape(x.get('judge_name') or '')}) is <strong>today, {x['hearing_date']}</strong> "
                        f"and your report has not been filed with the court yet. If it is ready, {action} now — the judge was notified this morning as well.</p>"
                        + (f"<p>The Order of Referral orders a <strong>Professional Legal Report</strong> (Legal Lens Review), due {escape(x.get('legal_report_due') or '')}, with your verification under Section 6C.</p>" if x.get("legal_report_ordered") else "")
                        + f'<p><a href="{file_link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">File with court</a></p>'
                        f'<p style="font-size:13px;color:#555">The link opens this order in your Court Orders page at the filing panel: upload the final PDF and click “File with court”. The judge is notified in their portal and you receive a stamped receipt by email.</p>'
                        f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)}.</p></td></tr></table>')
            try:
                await send_email(to=pro["email"], case_id=x.get("case_id") or x["id"], kind="hearing_today", to_role="Professional", subject=f"Hearing today - Cause No. {x.get('cause_number') or ''} - your report is not filed", html=pro_html)
            except Exception as exc:
                logger.warning("hearing-day professional alert failed for %s: %s", x["id"], exc)
        now = _iso(_now())
        await db.court_notifications.insert_one({"id": str(_uuid.uuid4()), "judge_id": x["judge_id"], "ref_id": x["id"], "case_id": x.get("case_id"), "kind": "hearing_today", "at": now, "read_at": None,
                                                 "text": f"Hearing today for Cause No. {x.get('cause_number') or ''} — {x.get('professional_name') or 'the professional'} has {stage}."})
        if x.get("case_id"):
            await db.access_events.insert_one({"report_id": x["case_id"], "kind": "lifecycle", "action": f"Hearing-day notice emailed to the court (hearing {x['hearing_date']}, report not filed)",
                                               "at": now, "by": "system", "by_name": "SA CoParents Align", "by_role": "System"})
        sent += 1
    return sent


def _pro_routes(c: Ctx) -> APIRouter:
    db, get_current_user, app_url, send_email, logger, h = c.db, c.get_current_user, c.app_url, c.send_email, c.logger, c.h
    r = APIRouter()
    referral_public, require_pro = h['referral_public'], h['require_pro']
    # ---------- professional: referral inbox ----------

    @r.get("/professional/court-referrals")
    async def pro_referrals(user=Depends(get_current_user)):
        require_pro(user)
        refs = await db.court_referrals.find({"professional_id": user["_id"]}, {"_id": 0}).sort("created_at", -1).to_list(200)
        return [referral_public(x) for x in refs]

    @r.get("/professional/court-referrals/{ref_id}")
    async def pro_referral(ref_id: str, user=Depends(get_current_user)):
        require_pro(user)
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0})
        if not x:
            raise HTTPException(status_code=404, detail="Referral not found")
        return referral_public(x)

    @r.post("/professional/court-referrals/{ref_id}/accept")
    async def accept_referral(ref_id: str, user=Depends(get_current_user)):
        require_pro(user)
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"], "status": "pending"}, {"_id": 0})
        if not x:
            raise HTTPException(status_code=404, detail="Pending referral not found")
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"status": "accepted", "responded_at": _iso(_now())}})
        from judge_alerts import notify_judge
        await notify_judge({**x, "professional_name": user.get("name") or x.get("professional_name")}, "accepted")
        nxt = f"/joint/{x['case_id']}" if x.get("case_id") else f"/joint/new?referral={ref_id}"
        return {**referral_public(x), "status": "accepted", "next": nxt}

    @r.get("/professional/court-referrals/{ref_id}/invites")
    async def referral_invites(ref_id: str, user=Depends(get_current_user)):
        """Both parents' private links and codes for a court-opened case (professional on the referral only)."""
        require_pro(user)
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0})
        if not x or not x.get("case_id"):
            raise HTTPException(status_code=404, detail="No court-opened case on this referral")
        invs = await db.invitations.find({"report_id": x["case_id"]}, {"_id": 0}).sort("role", 1).to_list(4)
        return {"case_id": x["case_id"], "invites_emailed": bool(x.get("invites_emailed")), "invites_emailed_at": x.get("invites_emailed_at"), "invites_emailed_by": x.get("invites_emailed_by"),
                "texts_sent_at": x.get("texts_sent_at"), **{k: x.get(k) for k in ("parent_a_phone", "parent_b_phone", "parent_a_text_mode", "parent_b_text_mode")},
                "invitations": [{"id": i["id"], "role": i["role"], "invitee_name": i["invitee_name"], "invitee_email": i["invitee_email"], "code": i["code"], "link": invite_link(i["token"]), "status": i["status"],
                                 "first_opened_at": i.get("first_opened_at"), "last_opened_at": i.get("last_opened_at"), "opens": int(i.get("opens") or 0)} for i in invs]}

    @r.post("/professional/court-referrals/{ref_id}/send-invites")
    async def send_referral_invites(ref_id: str, user=Depends(get_current_user)):
        """Email both parents their private links (professional-branded template)."""
        require_pro(user)
        from joint_helpers import InviteSpec, send_invite_email
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"], "status": {"$in": ["pending", "accepted"]}}, {"_id": 0})
        if not x or not x.get("case_id"):
            raise HTTPException(status_code=404, detail="No court-opened case on this referral")
        if x["status"] != "accepted":
            raise HTTPException(status_code=400, detail="Accept the referral first, then send the parents their private links.")
        case = await db.joint_reports.find_one({"id": x["case_id"]}, {"_id": 0, "child_name": 1, "subject_label": 1}) or {}
        sent = 0
        async for inv in db.invitations.find({"report_id": x["case_id"], "status": "pending"}, {"_id": 0}):
            try:
                await send_invite_email(InviteSpec(report_id=inv["report_id"], role=inv["role"], invitee_name=inv["invitee_name"], invitee_email=inv["invitee_email"], inviter_name=user.get("name", ""),
                                                   child_name=case.get("child_name", ""), subject_label=case.get("subject_label", ""), code=inv["code"], via_professional=True, court_ordered=True), inv["token"])
                sent += 1
            except Exception as exc:
                logger.warning("referral invite email failed: %s", exc)
        now = _iso(_now())
        await db.joint_reports.update_one({"id": x["case_id"]}, {"$set": {"invites_sent_at": now}})
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"invites_emailed": True, "invites_emailed_at": now, "invites_emailed_by": "professional", "status": "accepted", "responded_at": x.get("responded_at") or now}})
        invites = await db.invitations.find({"report_id": x["case_id"], "status": "pending"}, {"_id": 0}).to_list(2)
        texts = await text_parents_for_referral(db, x, user, invites)
        return {"ok": True, "sent": sent, "texts": texts}

    @r.post("/professional/court-referrals/{ref_id}/text-parents")
    async def text_referral_parents(ref_id: str, user=Depends(get_current_user)):
        """Text (again) each parent who has a mobile number — same content rule the judge chose per parent."""
        require_pro(user)
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"], "status": "accepted"}, {"_id": 0})
        if not x or not x.get("case_id"):
            raise HTTPException(status_code=404, detail="Accepted order with an open case not found")
        invites = await db.invitations.find({"report_id": x["case_id"], "status": "pending"}, {"_id": 0}).to_list(2)
        if not invites:
            raise HTTPException(status_code=400, detail="Both parents have already joined — nothing to text")
        return await text_parents_for_referral(db, x, user, invites)

    @r.patch("/professional/court-referrals/{ref_id}/parent-contact")
    async def update_parent_contact(ref_id: str, body: ParentContactIn, user=Depends(get_current_user)):
        """Professional adds or corrects a parent's mobile number / text rule on an order the judge sent them."""
        require_pro(user)
        if body.role not in ("a", "b"):
            raise HTTPException(status_code=400, detail="role must be a or b")
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"], "status": {"$in": ["pending", "accepted"]}}, {"_id": 0, "id": 1})
        if not x:
            raise HTTPException(status_code=404, detail="Order not found")
        phone = _phone(body.phone)
        if body.phone.strip() and not phone:
            raise HTTPException(status_code=400, detail="Enter a valid mobile number (10 digits for US, or +country code)")
        upd = {f"parent_{body.role}_phone": phone, f"parent_{body.role}_text_mode": _text_mode(body.text_mode)}
        await db.court_referrals.update_one({"id": ref_id}, {"$set": upd})
        return {"ok": True, **upd}

    @r.post("/professional/court-referrals/{ref_id}/decline")
    async def decline_referral(ref_id: str, body: DeclineIn, user=Depends(get_current_user)):
        require_pro(user)
        x = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"], "status": "pending"}, {"_id": 0})
        if not x:
            raise HTTPException(status_code=404, detail="Pending referral not found")
        reason = body.reason.strip()[:500]
        if not reason:
            raise HTTPException(status_code=400, detail="Please give the court a brief reason")
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"status": "declined", "decline_reason": reason, "responded_at": _iso(_now())}})
        if x.get("case_id"):  # court-opened case never started: close it and void both parent links (soft)
            await db.joint_reports.update_one({"id": x["case_id"], "status": "pending_invite"}, {"$set": {"status": "cancelled", "archived": True, "cancelled_reason": "referral_declined", "cancelled_at": _iso(_now())}})
            await db.invitations.update_many({"report_id": x["case_id"], "status": "pending"}, {"$set": {"status": "cancelled"}})
        try:
            await send_email(to=x["judge_email"], case_id=x["id"], kind="court_referral_declined", to_role="Court", subject=f"Referral declined - Cause No. {x['cause_number']}",
                             html=('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
                                   f"<p>Your Honor,</p><p>{escape(user.get('name', ''))} is unable to accept the referral for Cause No. {escape(x['cause_number'])}.</p>"
                                   f"<blockquote style=\"border-left:3px solid #5B2A86;padding-left:12px;color:#444\">{escape(reason)}</blockquote>"
                                   f'<p><a href="{app_url()}/court-dashboard" style="color:#5B2A86">Refer to another professional</a></p></td></tr></table>'))
        except Exception as exc:
            logger.warning("decline email failed: %s", exc)
        return {"ok": True}

    return r


def _org_key(user: dict) -> str:
    return ((user.get("profile") or {}).get("organization") or "").strip().lower()


def statement_view(doc: dict, level_hist: list | None = None, compare: dict | None = None) -> dict | None:
    """The Professional Statement block folded into the one Professional Legal Report PDF (None when nothing has been written yet)."""
    st = doc.get("professional_statement") or {}
    if not any(st.get(k) for k in STATEMENT_FIELDS) and not st.get("framework"):
        return None
    return {"statement": st, "findings": joint_findings(doc), "level_history": level_hist or [], "compare": compare, "attestation_text": STATEMENT_ATTESTATION}


async def _legal_pdf_bytes(db, doc: dict, include_sources: bool = False, preview: bool = False) -> tuple[bytes, dict]:
    """Finalized Professional Legal Report PDF (Legal Lens sections + Professional Statement) + court-safe summary snapshot for a frozen court submission."""
    from legal_lens import classify_individual, classify_joint, court_summary, readiness
    from legal_lens import INTRO_TEXT, SAFETY_ALERT
    from pdf_lens import build_legal_lens_pdf
    rep = await db.professional_reports.find_one({"case_id": doc["id"]}, {"_id": 0})
    if preview and (not rep or rep.get("format") == "lens_v3") and (rep or {}).get("status") not in ("final", "submitted_to_court"):
        from lens_v3 import draft_pdf_for_court
        return await draft_pdf_for_court(db, doc, rep)
    if not rep or rep.get("status") not in ("final", "submitted_to_court"):
        raise HTTPException(status_code=400, detail="Sign and finalize the Legal Lens Report before submitting to the court")
    if rep.get("format") == "lens_v3":
        from lens_v3 import court_summary_v3
        snap = rep.get("snapshot") or {}
        stored = await db.legal_report_files.find_one({"case_id": doc["id"], "version": rep.get("version")}, {"_id": 0, "pdf": 1})
        if not stored or not snap:
            raise HTTPException(status_code=400, detail="The finalized Legal Lens Report PDF is missing; start a new version and finalize again")
        if not preview:
            await db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": {"status": "submitted_to_court", "updated_at": _iso(_now())}})
        return bytes(stored["pdf"]), court_summary_v3(rep, snap["C"], snap["S"], snap["rows"])
    if rep.get("format") == "lens_v2":
        from lens_v2 import court_summary_v2, frozen_view
        from pdf_lens_v2 import build_legal_report_pdf
        from safety_review import assert_export_clean
        view = await frozen_view(db, rep, doc)
        if not preview:
            await db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": {"status": "submitted_to_court", "updated_at": _iso(_now())}})
        return assert_export_clean(build_legal_report_pdf(view), "Legal Lens Report"), court_summary_v2(rep, {"part2": view["report"]["part2"], "topics": view["topics"]})
    summary = court_summary(rep)
    packets = await db.court_packets.find({"report_id": doc["id"], "frozen": True}, {"_id": 0, "submission_version": 1, "created_at": 1, "statement": 1, "legal_summary": 1}).to_list(100)
    view = {"report": rep, "readiness": readiness(doc), "classification": {"parent_a": classify_individual(rep.get("parent_a_rating")), "parent_b": classify_individual(rep.get("parent_b_rating")), "joint": classify_joint(rep.get("joint_rating"))},
            "notes": {"tagline": "SA CoParents — Starting With Alignment, Ending With Agreement", "safety": "Safety findings may alter or override ordinary co-parenting, mediation, communication, or joint-process recommendations.",
                      "rating": "The rating does not automatically determine the process. Safety screening, professional judgment, court orders, and the specific needs of the child remain controlling considerations.",
                      "alert": SAFETY_ALERT, "intro": INTRO_TEXT},
            "case": {"id": doc["id"], "case_code": doc.get("case_code"), "child_name": doc.get("child_name"), "subject_label": doc.get("subject_label")},
            "statement": statement_view(doc, level_history(packets), await _compare_rows(db, doc, summary))}
    if not preview:
        await db.professional_reports.update_one({"case_id": doc["id"]}, {"$set": {"status": "submitted_to_court", "updated_at": _iso(_now())}})
    rb = rep.get("research_base") or {}
    if include_sources and rb.get("citations"):
        summary["research_sources"] = {"citations": rb["citations"][:10], "fetched_at": rb.get("fetched_at"), "model": rb.get("model"),
                                       "note": "Cited web sources consulted by the professional for the Research Base under Options & Resources. Sources only — no findings, diagnoses or recommendations are drawn from them."}
    from safety_review import assert_export_clean
    return assert_export_clean(build_legal_lens_pdf(view), "Legal Lens report"), summary


async def _agreement_pdf_bytes(db, doc: dict, user: dict, agreement_id: str | None) -> tuple[bytes | None, dict | None]:
    """Explicitly selected, ready Co-Parenting Agreement (same professional, same parents) → PDF + neutral judge card."""
    if not agreement_id:
        return None, None
    from agreement_model import court_agreement_card
    from pdf_report import build_agreement_pdf
    from joint_engine import generate_agreement
    ag = await db.joint_reports.find_one({"id": agreement_id, "kind": "agreement", "created_by": user["_id"]}, {"_id": 0})
    if not ag or ag.get("status") not in ("ready", "closed"):
        raise HTTPException(status_code=400, detail="Choose a completed Co-Parenting Agreement that you created for these parents")
    emails = lambda d: {(d.get("participants", {}).get(s) or {}).get("email", "").lower() for s in ("a", "b")}  # noqa: E731
    if emails(ag) != emails(doc):
        raise HTTPException(status_code=400, detail="That Co-Parenting Agreement belongs to different parents than this case")
    from safety_gate import safety_status
    safety = await safety_status(db, emails(ag), user["_id"])
    return build_agreement_pdf(generate_agreement(ag), doc=ag, safety=safety), court_agreement_card(ag, safety)


async def agreement_options(db, doc: dict, user: dict) -> list:
    """Ready agreements by this professional for the same two parents (for the submit-to-court picker)."""
    em = {(doc.get("participants", {}).get(s) or {}).get("email", "").lower() for s in ("a", "b")}
    cur = db.joint_reports.find({"kind": "agreement", "created_by": user["_id"], "status": {"$in": ["ready", "closed"]}}, {"_id": 0, "id": 1, "case_code": 1, "child_name": 1, "participants": 1, "report_generated_at": 1, "created_at": 1})
    return [{"id": a["id"], "case_code": a.get("case_code"), "child_name": a.get("child_name"), "date": (a.get("report_generated_at") or a.get("created_at") or "")[:10]}
            async for a in cur if {(a.get("participants", {}).get(s) or {}).get("email", "").lower() for s in ("a", "b")} == em]


@dataclass(frozen=True)
class Submission:
    """One frozen court submission (inputs shared by the packet, the case record and the audit line)."""
    pid: str
    rid: str
    user: dict
    court: dict
    st: dict
    version: int
    now: datetime
    shas: dict
    legal_meta: dict


def _frozen_packet(s: Submission) -> dict:
    return {"id": s.pid, "report_id": s.rid, "professional_id": s.user["_id"], "professional_name": s.user.get("name", ""), "judge_name": s.court.get("judge_name", ""),
            "judge_email": s.court["judge_email"], "court_name": s.court.get("court_name", ""), "cause_number": s.court.get("cause_number", ""),
            "cover_letter": s.st.get("process_summary", ""), "statement": s.st, "report_ids": [s.rid], "include_session_outcome": False, "include_closing_summary": False,
            "attestation_text": STATEMENT_ATTESTATION, "attested_at": _iso(s.now), "token_hash": hashlib.sha256(secrets.token_bytes(32)).hexdigest(), "code_hash": "",
            "code_attempts": 0, "sessions": [], "status": "sent", "responses": [], "opened_count": 0, "download_count": 0, "submission_version": s.version,
            "frozen": True, "sha256": s.shas["sha256"], "created_at": _iso(s.now), "expires_at": _iso(s.now + timedelta(days=3650)), **s.legal_meta}


def _submission_record(s: Submission) -> dict:
    fw = s.st.get("framework") or {}
    return {"version": s.version, "packet_id": s.pid, "submitted_at": _iso(s.now), "submitted_by": s.user.get("name", ""), **s.shas, **s.legal_meta,
            "statement_version": s.st.get("version"), "judge_name": s.court.get("judge_name", ""), "court_name": s.court.get("court_name", ""),
            "level_score": fw.get("score"), "level_label": fw.get("label"), "level_change_note": s.st.get("level_change_note") or "", "level_changed_from": s.st.get("level_changed_from")}


async def _own_case(db, rid: str, user: dict) -> dict:
    doc = await db.joint_reports.find_one({"id": rid, "professional_id": user["_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Case not found")
    return doc


async def _org_library(db, user: dict) -> dict:
    key = _org_key(user)
    d = await db.org_libraries.find_one({"key": key}, {"_id": 0}) if key else None
    return clean_library((d or {}).get("library") or {})


async def _effective_library(db, user: dict) -> dict:
    own, org = clean_library(user.get("resource_library") or {}), await _org_library(db, user)
    return {k: list(dict.fromkeys(own[k] + org[k])) for k in own}


def _statement_payload(doc: dict, user: dict, lens: dict | None, packets: list, org_lib: dict) -> dict:
    return {**_statement_block(doc), **_lens_block(lens, packets), **_library_block(user, org_lib), **_findings_block(doc), **_court_block(doc)}


def _statement_block(doc: dict) -> dict:
    return {"statement": doc.get("professional_statement") or {k: "" for k in STATEMENT_FIELDS} | {"status": "draft", "role": "", "materials_reviewed": []},
            "attestation_text": STATEMENT_ATTESTATION, "roles": STATEMENT_ROLES, "materials": STATEMENT_MATERIALS}


def _lens_block(lens: dict | None, packets: list) -> dict:
    lens = lens or {}
    return {"legal_lens": {"status": lens.get("status", "not_started"), "signature_name": lens.get("signature_name", ""), "has_research_base": bool((lens.get("research_base") or {}).get("citations"))},
            "level_history": level_history(packets)}


def _library_block(user: dict, org_lib: dict) -> dict:
    return {"library": clean_library(user.get("resource_library") or {}), "org_library": org_lib, "organization": (user.get("profile") or {}).get("organization") or ""}


def _findings_block(doc: dict) -> dict:
    findings = joint_findings(doc)
    return {"findings": findings, "subject_options": (findings or {}).get("subject_options") or [], "suggested_score": suggested_score(doc), "tiers": [tier_for(t["range"][0]) for t in TIERS.values()]}


def _court_block(doc: dict) -> dict:
    paused = bool(doc.get("joint_paused"))
    return {"court": doc.get("court"), "stage": court_stage(doc), "submissions": doc.get("court_submissions") or [],
            "packet": {"joint_paused": paused, "mode": "individual" if paused else (doc.get("court_packet_mode") or "joint")}}


def _statement_pdf_bytes(doc: dict, pro: dict, compare: dict | None = None) -> bytes:
    subs = doc.get("court_submissions") or []
    hist = [{"version": s["version"], "at": s.get("submitted_at"), "score": s.get("level_score"), "label": s.get("level_label"), "note": s.get("level_change_note"), "changed_from": s.get("level_changed_from")} for s in subs]
    return build_professional_statement_pdf({"professional": pro, "statement": doc.get("professional_statement") or {}, "court": doc.get("court") or {}, "findings": joint_findings(doc), "level_history": hist, "compare": compare,
                                             "case_code": doc.get("case_code"), "subject_label": doc.get("subject_label"), "child_name": doc.get("child_name"),
                                             "attestation_text": STATEMENT_ATTESTATION, "date": _iso(_now())[:10]})


async def _compare_rows(db, doc: dict, legal_summary: dict | None) -> dict | None:
    """Previous frozen submission vs. the submission being built (same shape as level_history rows)."""
    from coparenting_tiers import _growth_progress, _ratings
    packets = await db.court_packets.find({"report_id": doc["id"], "frozen": True}, {"_id": 0, "submission_version": 1, "created_at": 1, "statement": 1, "legal_summary": 1}).to_list(100)
    hist = level_history(packets)
    if not hist:
        return None
    st = doc.get("professional_statement") or {}
    cur = {"version": len(hist) + 1, "at": _iso(_now()), "score": (st.get("framework") or {}).get("score"), "note": st.get("level_change_note") or "",
           "ratings": _ratings(legal_summary), "growth": _growth_progress(legal_summary)}
    return {"prev": hist[-1], "cur": cur}


async def _submission_pdfs(db, doc: dict, pro: dict, app_url, include_sources: bool = False, preview: bool = False) -> tuple[bytes, bytes, dict]:
    """Joint Report PDF + the ONE Professional Legal Report PDF (Legal Lens sections with the Professional Statement folded in) + court-safe summary."""
    joint_pdf = build_joint_pdf({**generate_joint_report(doc), "professional": {"name": pro["name"], "credentials_verified": pro["credentials_verified"]},
                                 "verify": {"case_code": doc.get("case_code"), "url": f"{app_url()}/verify?code={doc.get('case_code')}"}})
    legal_pdf, legal_summary = await _legal_pdf_bytes(db, doc, include_sources, preview)
    return joint_pdf, legal_pdf, legal_summary


async def _persist_submission(db, s: Submission, doc: dict, combined: bytes, legal_pdf: bytes | None, agreement_pdf: bytes | None = None) -> dict:
    """Store the hash-sealed frozen PDF, the court packet and the case's submission record; supersede earlier versions."""
    await db.court_frozen_pdfs.insert_one({"packet_id": s.pid, "report_id": s.rid, "version": s.version, "pdf": Binary(combined), **s.shas, "created_at": _iso(s.now), **s.legal_meta,
                                           **({"legal_pdf": Binary(legal_pdf)} if legal_pdf else {}), **({"agreement_pdf": Binary(agreement_pdf)} if agreement_pdf else {})})
    if s.version > 1:
        await db.court_packets.update_many({"report_id": s.rid, "submission_version": {"$exists": True}}, {"$set": {"superseded": True}})
    await db.court_packets.insert_one(_frozen_packet(s))
    sub = _submission_record(s)
    from court_packets import _ai_disclosure
    sub["ai_disclosure"] = _ai_disclosure(doc)
    await db.joint_reports.update_one({"id": s.rid}, {"$push": {"court_submissions": sub}, "$set": {"report_generated_at": doc.get("report_generated_at") or _iso(s.now)}})
    if doc.get("court_referral_id"):
        await db.court_referrals.update_one({"id": doc["court_referral_id"]}, {"$set": {"status": "submitted", "submitted_at": _iso(s.now)}})
    return sub


def _submission_email_html(user: dict, court: dict, version: int, app_url, email_from_name: str, court_summary: str | None = None, ai_disclosure: str | None = None) -> str:
    summary = ""
    if court_summary:
        paras = "".join(f"<p style='margin:0 0 8px'>{escape(p.strip())}</p>" for p in court_summary.split("\n") if p.strip())
        summary = (f'<div style="margin:16px 0;padding:14px 16px;border:2px solid #5B2A86;border-radius:8px;background:#f8f5ff">'
                   f'<p style="margin:0 0 8px;font-size:12px;font-weight:700;letter-spacing:.04em;color:#5B2A86;text-transform:uppercase">Concise Court / Referral Summary — from the professional\'s report</p>{paras}</div>')
    if ai_disclosure:
        summary += f'<p style="margin:12px 0 0;font-size:12px;color:#555;font-style:italic">{escape(ai_disclosure)}</p>'
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
            f"<p>Your Honor,</p><p>{escape(user.get('name', ''))} has submitted the Professional Legal Report and the Joint Alignment Report for Cause No. {escape(court.get('cause_number', ''))}"
            f" (version {version}). The documents are locked and hash-sealed; open them in your Court Dashboard.</p>{summary}"
            f'<p><a href="{app_url()}/court-dashboard" style="color:#5B2A86">Open the Court Dashboard</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(email_from_name)}.</p></td></tr></table>')


def _library_routes(c: Ctx) -> APIRouter:
    """Professional: personal + organization resource libraries."""
    db, get_current_user, require_pro = c.db, c.get_current_user, c.h['require_pro']
    r = APIRouter()

    @r.get("/me/resource-library")
    async def get_library(user=Depends(get_current_user)):
        require_pro(user)
        return {**clean_library(user.get("resource_library") or {}), "organization": (user.get("profile") or {}).get("organization") or "", "org_library": await _org_library(db, user)}

    @r.put("/me/resource-library")
    async def put_library(body: dict, user=Depends(get_current_user)):
        require_pro(user)
        lib = clean_library(body)
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"resource_library": lib}})
        return lib

    @r.put("/org/resource-library")
    async def put_org_library(body: dict, user=Depends(get_current_user)):
        require_pro(user)
        key = _org_key(user)
        if not key:
            raise HTTPException(status_code=400, detail="Add an organization to your professional profile to share a library")
        lib = clean_library(body)
        await db.org_libraries.update_one({"key": key}, {"$set": {"key": key, "name": (user.get("profile") or {}).get("organization"), "library": lib, "updated_by": user.get("name", ""), "updated_at": _iso(_now())}}, upsert=True)
        return lib

    return r


def _statement_routes(c: Ctx) -> APIRouter:
    """Professional: read, save and export the Professional Assessment Statement."""
    db, get_current_user, pro_profile = c.db, c.get_current_user, c.h['pro_profile']
    r = APIRouter()

    @r.get("/joint/reports/{rid}/professional-statement")
    async def get_statement(rid: str, user=Depends(get_current_user)):
        doc = await _own_case(db, rid, user)
        lens = await db.professional_reports.find_one({"case_id": rid}, {"_id": 0, "status": 1, "signature_name": 1})
        packets = await db.court_packets.find({"report_id": rid, "frozen": True}, {"_id": 0, "submission_version": 1, "created_at": 1, "statement": 1, "superseded": 1, "legal_summary": 1}).sort("submission_version", 1).to_list(100)
        from safety_gate import safety_status
        em = {(doc.get("participants", {}).get(s) or {}).get("email", "").lower() for s in ("a", "b")} - {""}
        return _statement_payload(doc, user, lens, packets, await _org_library(db, user)) | {"agreement_options": await agreement_options(db, doc, user), "agreement_safety": await safety_status(db, em, user["_id"])}

    @r.put("/joint/reports/{rid}/professional-statement")
    async def save_statement(rid: str, body: StatementIn, user=Depends(get_current_user)):
        doc = await _own_case(db, rid, user)
        st = {**validated_statement(body, doc, await _effective_library(db, user)), "updated_by": user.get("name", "")}
        await db.joint_reports.update_one({"id": rid}, {"$set": {"professional_statement": st}})
        await c.log_report_event(rid, f"Professional Statement {'marked ready' if st['status'] == 'ready' else 'draft saved'} (v{st['version']})", user)
        return {"statement": st, "stage": court_stage({**doc, "professional_statement": st})}

    @r.get("/joint/reports/{rid}/individual-summaries")
    async def get_individual_summaries(rid: str, user=Depends(get_current_user)):
        from joint_data import QUESTIONS
        doc = await _own_case(db, rid, user)
        parts = doc.get("participants") or {}
        return {"topics": [{"key": k, "area": a} for k, a, _q in QUESTIONS], "summaries": doc.get("individual_summaries") or {"a": {}, "b": {}},
                "parents": {r: (parts.get(r) or {}).get("name") or f"Parent {r.upper()}" for r in ("a", "b")}}

    @r.put("/joint/reports/{rid}/individual-summaries")
    async def save_individual_summaries(rid: str, body: IndividualSummariesIn, user=Depends(get_current_user)):
        doc = await _own_case(db, rid, user)
        summaries = clean_summaries(body)
        fields = {f"{role}:{k}": v for role, vals in summaries.items() for k, v in vals.items()}
        if fields:
            import jev
            try:
                flags = await jev.neutrality_check(fields)
            except Exception:  # noqa: BLE001
                raise HTTPException(status_code=503, detail="The neutrality check is temporarily unavailable. Please try saving again in a moment.")
            if flags:
                from joint_data import QUESTIONS
                names = {x: (doc.get("participants") or {}).get(x, {}).get("name") or f"Parent {x.upper()}" for x in ("a", "b")}
                areas = {k: a for k, a, _q in QUESTIONS}
                lines = [f"{names[f['field'].split(':')[0]]} — {areas.get(f['field'].split(':')[1], f['field'])}: \"{f['sentence']}\" ({f['issue'].replace('_', ' ')})" for f in flags]
                raise HTTPException(status_code=400, detail="Neutrality check — please rephrase before saving: " + " | ".join(lines))
        await db.joint_reports.update_one({"id": doc["id"]}, {"$set": {"individual_summaries": summaries}})
        await c.log_report_event(rid, "Individual Perspective Report topic summaries saved (neutrality check passed)", user)
        return {"summaries": summaries}

    @r.get("/joint/reports/{rid}/professional-statement.pdf")
    async def statement_pdf(rid: str, user=Depends(get_current_user)):
        """The one Professional Legal Report PDF (Legal Lens sections + Professional Statement) — kept at the old address for existing links."""
        from legal_lens import _lens_view
        from pdf_lens import build_legal_lens_pdf
        from safety_review import assert_export_clean
        doc = await _own_case(db, rid, user)
        rep = await db.professional_reports.find_one({"case_id": rid}, {"_id": 0})
        if not rep:
            raise HTTPException(status_code=400, detail="Open the Legal Lens Report for this case first")
        if rep.get("format") == "lens_v3":
            stored = await db.legal_report_files.find_one({"case_id": rid, "version": rep.get("version")}, {"_id": 0, "pdf": 1})
            if stored:
                return Response(content=bytes(stored["pdf"]), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="legal-lens-report-{doc.get("case_code") or rid[:8]}.pdf"'})
            from lens_v3 import LensV3Store
            s3 = LensV3Store(db, __import__("lens_v3")._noop)
            return Response(content=assert_export_clean(s3.assemble(doc, await s3.context(doc), rep)["pdf"], "Legal Lens Report"), media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="legal-lens-report-{doc.get("case_code") or rid[:8]}-DRAFT.pdf"'})
        if rep.get("format") == "lens_v2":
            from lens_v2 import frozen_view
            from pdf_lens_v2 import build_legal_report_pdf
            return Response(content=assert_export_clean(build_legal_report_pdf(await frozen_view(db, rep, doc)), "Legal Lens Report"), media_type="application/pdf",
                            headers={"Content-Disposition": f'attachment; filename="legal-lens-report-{doc.get("case_code") or rid[:8]}.pdf"'})
        return Response(content=assert_export_clean(build_legal_lens_pdf(await _lens_view(db, rep, doc)), "Legal Lens report"), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="professional-legal-report-{doc.get("case_code") or rid[:8]}.pdf"'})

    return r


def _submit_routes(c: Ctx) -> APIRouter:
    """Professional: frozen, hash-sealed submission to the referring court."""
    db, require_pro, pro_profile, get_current_user = c.db, c.h['require_pro'], c.h['pro_profile'], c.get_current_user
    r = APIRouter()

    @r.post("/joint/reports/{rid}/court-packet-preview")
    async def court_packet_preview(rid: str, body: SubmitIn, user=Depends(get_current_user)):
        """Exact merged packet the court would receive for these options — nothing is recorded or frozen."""
        require_pro(user)
        doc = await _own_case(db, rid, user)
        body = SubmitIn(**{**body.model_dump(), "attest": True, "preview": True})
        assert_submittable(doc, body)
        bundle = await _build_bundle(db, doc, await pro_profile(user["_id"]), c.app_url, user, body)
        return Response(content=bundle["combined"], media_type="application/pdf", headers={"Content-Disposition": 'inline; filename="court-packet-PREVIEW.pdf"', "X-Packet-Preview": "1"})

    @r.post("/joint/reports/{rid}/submit-to-court")
    async def submit_to_court(rid: str, body: SubmitIn, user=Depends(get_current_user)):
        require_pro(user)
        doc = await _own_case(db, rid, user)
        body = SubmitIn(**{**body.model_dump(), "preview": False})
        court = assert_submittable(doc, body)
        bundle = await _build_bundle(db, doc, await pro_profile(user["_id"]), c.app_url, user, body)
        version = len(doc.get("court_submissions") or []) + 1
        prev = (doc.get("court_submissions") or [{}])[-1].get("packet_mode") or doc.get("court_packet_mode")
        if prev and prev != bundle["mode"]:
            await c.log_report_event(rid, f"Court packet format switched from {prev} to {bundle['mode']}", user)
        await db.joint_reports.update_one({"id": rid}, {"$set": {"court_packet_mode": bundle["mode"]}})
        sub = await _persist_submission(db, _build_submission(rid, user, court, doc, version, bundle), doc, bundle["combined"], bundle["legal_pdf"], bundle["agreement_pdf"])
        await _log_submission(c, rid, user, court, version, sub, bundle)
        await _notify_court(c, user, court, doc, version, bundle["legal_summary"])
        return {"submission": sub, "stage": court_stage({**doc, "court_submissions": [sub]})}

    return r


async def _build_bundle(db, doc: dict, pro: dict, app_url, user: dict, body: SubmitIn) -> dict:
    """All PDFs for one submission: the Professional Legal Report (one document) + joint OR individual perspective reports; Agreement only when explicitly selected; and the merged packet."""
    mode = resolve_packet_mode(doc, body.packet_mode)
    joint_pdf, legal_pdf, legal_summary = await _submission_pdfs(db, doc, pro, app_url, body.include_research_sources, body.preview)
    if mode == "individual":
        from pdf_individual import build_individual_reports_pdf
        from safety_review import assert_export_clean
        joint_pdf = assert_export_clean(build_individual_reports_pdf(doc, pro), "Individual Perspective Reports")
    agreement_pdf, agreement_card = await _agreement_pdf_bytes(db, doc, user, body.agreement_report_id)
    from safety_review import assert_export_clean
    combined = assert_export_clean(merge_pdfs([legal_pdf, joint_pdf] + ([agreement_pdf] if agreement_pdf else [])), "Court packet")
    return {"mode": mode, "joint_pdf": joint_pdf, "stmt_pdf": legal_pdf, "legal_pdf": legal_pdf, "legal_summary": legal_summary, "agreement_pdf": agreement_pdf, "agreement_card": agreement_card, "combined": combined}


def _build_submission(rid: str, user: dict, court: dict, doc: dict, version: int, b: dict) -> Submission:
    legal_pdf, agreement_pdf = b["legal_pdf"], b["agreement_pdf"]
    return Submission(pid=str(uuid.uuid4()), rid=rid, user=user, court=court, st=doc["professional_statement"], version=version, now=_now(),
                      shas={"sha256": _sha(b["combined"]), "joint_sha256": _sha(b["joint_pdf"]), "statement_sha256": _sha(b["stmt_pdf"])},
                      legal_meta={"legal_report_included": bool(legal_pdf), "legal_sha256": _sha(legal_pdf) if legal_pdf else "", "legal_version": version if legal_pdf else None, "legal_summary": b["legal_summary"],
                                  "agreement_included": bool(agreement_pdf), "agreement_sha256": _sha(agreement_pdf) if agreement_pdf else "", "agreement_card": b["agreement_card"],
                                  "packet_mode": b.get("mode", "joint"), "packet_label": ("Individual Perspective Reports" if b.get("mode") == "individual" else "Joint Report")})


async def _log_submission(c: Ctx, rid: str, user: dict, court: dict, version: int, sub: dict, b: dict) -> None:
    extras = "" if not b["agreement_pdf"] else " + Co-Parenting Agreement"
    main = "Individual Perspective Reports" if b.get("mode") == "individual" else "Joint Report"
    await c.log_report_event(rid, f"Submitted Professional Legal Report + {main}{extras} to {court.get('court_name') or 'the court'} (v{version}, SHA-256 {sub['sha256'][:12]}…)", user)
    await c.log_report_event(rid, "LEGAL_REPORT_SHARED", user)


async def _notify_court(c: Ctx, user: dict, court: dict, doc: dict, version: int, legal_summary: dict | None) -> None:
    try:
        await c.send_email(to=court["judge_email"], case_id=doc["id"], kind="court_submission", to_role="Court", subject=f"Submission received - Cause No. {court.get('cause_number', '')} (v{version})",
                           html=_submission_email_html(user, court, version, c.app_url, c.email_from_name, (legal_summary or {}).get("court_summary"), __import__("court_packets")._ai_disclosure(doc)))
    except Exception as exc:
        c.logger.warning("submission email failed: %s", exc)


def build_router(db, get_current_user, app_url, send_email, email_from_name, logger, log_report_event) -> APIRouter:
    h = _shared(db, get_current_user, app_url, send_email, email_from_name, logger, log_report_event)
    c = Ctx(db, get_current_user, app_url, send_email, email_from_name, logger, log_report_event, h)
    r = APIRouter()
    for factory in (_judge_routes, _judge_case_routes, _pro_routes, _library_routes, _statement_routes, _submit_routes):
        r.include_router(factory(c))
    from court_messages import build_router as build_messages
    r.include_router(build_messages(db, get_current_user, app_url, send_email, email_from_name, h["require_judge"], h["require_pro"]))
    return r
