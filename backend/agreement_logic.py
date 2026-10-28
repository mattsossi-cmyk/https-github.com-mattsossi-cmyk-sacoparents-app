"""
SA CoParents - Foundation Statement sharing and Co-Parenting Agreement rules.

Pure Python (standard library only) so it can be tested on its own. The FastAPI routes in
foundation_routes.py call these functions; the server is the only place agreement changes
are made, so one parent can never accept or sign on the other parent's behalf.

The agreement JSON produced here is exactly what coparenting-agreement.html expects in
CoParentingAgreement.load(state, viewer).
"""

from __future__ import annotations

import copy
import hashlib
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from agreement_sections import FINAL_TEXT, SECTION_IDS, item_defs, sections

ROLES = ("mother", "father")
ROLE_LABEL = {"mother": "Mother", "father": "Father"}
MAX_CHILDREN = 5
AREAS = ("med", "edu", "couns", "extra")
FINAL_CHOICES = ("mediator", "coordinator", "court_order", "status_quo")

MAX_TEXT = 2000
MAX_NOTE = 1000
MAX_NAME = 120
NO_MEDIATOR = {"children"}   # who the agreement covers must match; it can't be set aside

# In-app notifications (never name a topic, an answer or a choice).
READY = "Your agreement is ready to sign"
CO_SIGNED = "Your co-parent has signed \u2014 your signature is needed"
CHANGED = "The agreement changed, please review and sign again"
SIGNED = "Your agreement is signed"
AMEND_READY = "An amendment is ready to sign"


class AgreementError(ValueError):
    """A request the rules don't allow. The message is safe to show to the parent."""


# --------------------------------------------------------------------------------------
# Foundation Statement fields (same names in the Mother's and Father's files)
# --------------------------------------------------------------------------------------

def _children_fields() -> List[str]:
    out = []
    for i in range(1, MAX_CHILDREN + 1):
        out += [f"child{i}_init", f"child{i}_age",
                f"needs_c{i}_dev", f"needs_c{i}_action",
                f"ptg_c{i}_now", f"ptg_c{i}_goal",
                f"dev_c{i}_devices", f"dev_c{i}_owner", f"dev_c{i}_apps"]
    return out


STATEMENT_CHECKBOXES = {
    "prio_consistency", "prio_respect_coparent", "prio_conflict_free", "prio_extracurricular",
    "prio_routines", "prio_open_comm", "prio_academics", "prio_moral_values",
    "commit_no_badmouth", "commit_no_messenger", "commit_transitions", "commit_call_access",
    "school_counselor_allowed", "counselor_neutral", "school_records_equal", "protocol_support",
    "covenant_commit", "attend_greet_freely", "attend_no_friction",
    "phone_travels", "charge_central", "passwords_shared", "call_protection",
    "no_reading_messages", "location_child_safety", "no_tracking_coparent",
    "no_post_coparent", "no_child_social_pressure", "no_location_posts", "notify_online_24h",
    "dis_keep_from_children", "dis_in_writing", "dis_child_voice",
    "med_emergency", "med_routine", "med_records", "edu_daily", "edu_deadlines",
    "med_doctors", "med_medicines", "school_messages", "school_conferences", "school_iep504",
    "couns_section5", "couns_urgent", "couns_continue",
    "extra_continue", "extra_written", "extra_child_interest",
    "confirm_sign",
}
STATEMENT_RADIOS = {"rate_joy", "rate_academic", "rate_trans", "rate_sleep"} | {f"{a}_final" for a in AREAS}
STATEMENT_TEXT = set(_children_fields()) | {
    "parent_name", "statement_date", "purpose", "vision", "priority_elaboration",
    "specific_commitments", "goals_12mo", "home_security", "observed_stressors",
    "counseling_strategy", "father_cost_share", "mother_cost_share", "max_activities",
    "bullying_concerns", "bully_school_action", "bully_confidence_action",
    "bully_coparent_action", "bully_digital_action",
    "phone_age", "social_age", "curfew_school", "curfew_weekend",
    "controls_app", "device_free_times", "purchase_rules", "call_window",
    "photo_posting_rule", "gaming_chat_rules", "med_emergency_hours", "review_months",
    "sig_typed", "signed_at",
} | {f"{a}_{f}" for a in AREAS for f in ("notice", "opinion", "days", "notes")}

# Proposals for the agreement's schedule, holidays, decisions, other costs and moving sections.
PROPOSAL_FIELDS = {"sched_regular", "sched_exchanges", "holidays_plan", "decision_making", "expenses_plan",
                   "relocation_notice_days", "relocation_plan"}
STATEMENT_TEXT |= PROPOSAL_FIELDS

STATEMENT_FIELDS = STATEMENT_CHECKBOXES | STATEMENT_RADIOS | STATEMENT_TEXT

# The ONLY statement fields that ever leave a parent's account (when they choose to share).
SHARED_FIELDS = sorted(
    {f"child{i}_{k}" for i in range(1, MAX_CHILDREN + 1) for k in ("init", "age")}
    | {f"ptg_c{i}_goal" for i in range(1, MAX_CHILDREN + 1)}
    | {f"dev_c{i}_{k}" for i in range(1, MAX_CHILDREN + 1) for k in ("devices", "owner", "apps")}
    | {
        "commit_no_badmouth", "commit_no_messenger", "commit_transitions", "commit_call_access",
        "school_counselor_allowed", "counselor_neutral", "school_records_equal", "protocol_support",
        "covenant_commit", "father_cost_share", "mother_cost_share", "max_activities",
        "bully_school_action", "bully_confidence_action", "bully_coparent_action", "bully_digital_action",
        "attend_greet_freely", "attend_no_friction",
        "phone_age", "social_age", "curfew_school", "curfew_weekend",
        "controls_app", "device_free_times", "purchase_rules", "phone_travels", "charge_central",
        "passwords_shared", "call_window", "call_protection", "no_reading_messages",
        "location_child_safety", "no_tracking_coparent", "no_post_coparent",
        "no_child_social_pressure", "no_location_posts", "photo_posting_rule",
        "gaming_chat_rules", "notify_online_24h",
        "dis_keep_from_children", "dis_in_writing", "dis_child_voice",
        "med_emergency", "med_emergency_hours", "med_routine", "med_records", "med_doctors", "med_medicines",
        "school_messages", "school_conferences", "school_iep504",
        "edu_daily", "edu_deadlines", "couns_section5", "couns_urgent", "couns_continue",
        "extra_continue", "extra_written", "extra_child_interest", "review_months",
    }
    | PROPOSAL_FIELDS
    | {f"{a}_{f}" for a in AREAS for f in ("notice", "opinion", "days", "final", "notes")}
)


def clean_statement(data: Dict[str, Any]) -> Dict[str, Any]:
    """Keep only known statement fields with the right kind of value. Unknown keys are dropped."""
    if not isinstance(data, dict):
        raise AgreementError("The statement must be a set of answers.")
    out: Dict[str, Any] = {}
    for key, value in data.items():
        if key not in STATEMENT_FIELDS:
            continue
        if key in STATEMENT_CHECKBOXES:
            out[key] = value is True
        elif key in STATEMENT_RADIOS:
            out[key] = None if value in (None, "") else str(value)[:40]
        else:
            out[key] = "" if value is None else str(value)[:MAX_TEXT]
    return out


def shared_subset(statement: Dict[str, Any]) -> Dict[str, Any]:
    """The part of a statement that is copied into the agreement when a parent shares."""
    return {k: statement[k] for k in SHARED_FIELDS if k in statement}


def is_signed(statement: Dict[str, Any]) -> bool:
    return bool(str(statement.get("signed_at") or "").strip() and str(statement.get("sig_typed") or "").strip())


# --------------------------------------------------------------------------------------
# Agreement items (must match buildSections() in coparenting-agreement.html)
# --------------------------------------------------------------------------------------

def item_types(child_slots: List[int]) -> Dict[str, str]:
    """Every agreement item id and its type, for the children in this agreement (from agreement_sections)."""
    return {d["id"]: "joint" if d.get("joint") else d["type"] for d in item_defs(child_slots)}


def _extract(share: Optional[Dict[str, Any]], item_id: str) -> Any:
    if not share:
        return ""
    m = re.fullmatch(r"child(\d)", item_id)
    if m:
        i = m.group(1)
        initials = str(share.get(f"child{i}_init") or "").strip()
        if not initials:
            return ""
        age = str(share.get(f"child{i}_age") or "").strip()
        return f"{initials} ({age})" if age else initials
    if item_id == "cost_split":
        f = str(share.get("father_cost_share") or "").strip()
        mo = str(share.get("mother_cost_share") or "").strip()
        return "" if (f == "" and mo == "") else f"{f}/{mo}"
    if item_id == "shared_purpose":
        return ""
    return share.get(item_id, "")


def _is_empty(v: Any) -> bool:
    return v is None or v is False or str(v).strip() in ("", "/")


def _norm(v: Any) -> str:
    return re.sub(r"\s+", " ", str("" if v is None else v).strip().lower())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _new_item() -> Dict[str, Any]:
    return {"value": None, "leaveOut": False, "accepted": {"mother": False, "father": False},
            "options": None, "notes": [], "log": []}


def _init_item(kind: str, mv: Any, fv: Any) -> Dict[str, Any]:
    it = _new_item()
    if kind == "check":
        mt, ft = mv is True, fv is True
        if mt or ft:
            it["value"] = True
            it["accepted"] = {"mother": mt, "father": ft}
        else:
            it["leaveOut"] = True
            it["accepted"] = {"mother": True, "father": True}
        return it
    me, fe = _is_empty(mv), _is_empty(fv)
    if me and fe:
        if kind != "joint":
            it["leaveOut"] = True
            it["accepted"] = {"mother": True, "father": True}
        return it
    if me or fe:
        it["value"] = str(fv) if me else str(mv)
        it["accepted"] = {"mother": not me, "father": not fe}
        return it
    if _norm(mv) == _norm(fv):
        it["value"] = str(mv)
        it["accepted"] = {"mother": True, "father": True}
        return it
    it["options"] = {"mother": str(mv), "father": str(fv)}
    return it


def _child_slots(shares: Dict[str, Optional[Dict[str, Any]]]) -> List[int]:
    return [i for i in range(1, MAX_CHILDREN + 1)
            if any(s and str(s.get(f"child{i}_init") or "").strip() for s in shares.values())]


def status_of(it: Dict[str, Any]) -> str:
    a = it["accepted"]
    if a["mother"] and a["father"]:
        return "out" if it["leaveOut"] else "agreed"
    if a["mother"] or a["father"]:
        return "proposed"
    return "discussion" if it["options"] else "empty"


# --------------------------------------------------------------------------------------
# Topics (one topic = one section): matched, open, needs a mediator, or signed
# --------------------------------------------------------------------------------------

def _ensure(state: Dict[str, Any]) -> Dict[str, Any]:
    """Fills fields added later; an agreement locked before amendments existed gets its original record."""
    state.setdefault("sectionNotes", {})
    state.setdefault("mediator", {})
    state.setdefault("outcomes", {})
    state.setdefault("amendments", [])
    state.setdefault("amendSignatures", {"mother": None, "father": None})
    state.setdefault("history", [])
    if state.get("status") == "in_effect" and not state.get("original"):
        st = section_statuses(state)
        matched = [k for k, v in st.items() if v == "matched"]
        digest = state.get("finalHash") or version_hash(state)
        state["original"] = {"version": state["version"], "hash": digest, "versionId": version_id(state["version"], digest),
                             "effectiveAt": state.get("effectiveAt"), "signatures": copy.deepcopy(state["signatures"]),
                             "sections": matched, "lines": clause_lines(state, set(matched)), "openCount": 0}
    return state


def normalized(state: Dict[str, Any]) -> Dict[str, Any]:
    return _ensure(copy.deepcopy(state))


def version_id(version: Any, digest: str) -> str:
    return f"{version}-{(digest or '')[:12]}"


def _sections(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sections(state["childSlots"])


def section_of(state: Dict[str, Any], item_id: str) -> Optional[str]:
    for sec in _sections(state):
        if any(d.get("id") == item_id for d in sec["items"]):
            return sec["id"]
    return None


def locked_sections(state: Dict[str, Any]) -> set:
    out = set((state.get("original") or {}).get("sections") or [])
    for a in state.get("amendments") or []:
        out |= set(a["sections"])
    return out


def section_statuses(state: Dict[str, Any]) -> Dict[str, str]:
    """signed (locked) | matched | mediator | open | empty (no items, e.g. goals with no children)."""
    locked, outcomes, marks = locked_sections(state), state.get("outcomes") or {}, state.get("mediator") or {}
    out: Dict[str, str] = {}
    for sec in _sections(state):
        ids = [d["id"] for d in sec["items"] if "sub" not in d and d["id"] in state["items"]]
        if not ids:
            out[sec["id"]] = "empty"
        elif sec["id"] in locked:
            out[sec["id"]] = "signed"
        elif sec["id"] in outcomes or all(status_of(state["items"][i]) in ("agreed", "out") for i in ids):
            out[sec["id"]] = "matched"
        else:
            out[sec["id"]] = "mediator" if sec["id"] in marks else "open"
    return out


def open_topics(state: Dict[str, Any]) -> int:
    """Topics not in the signed agreement yet (count only, never their names)."""
    st = section_statuses(state).values()
    if state.get("status") != "in_effect":
        return sum(1 for v in st if v in ("open", "mediator"))
    return sum(1 for v in st if v not in ("signed", "empty"))


def open_note(n: int) -> str:
    if n <= 0:
        return ""
    if n == 1:
        return "1 topic is still being worked out and may be added later by amendment."
    return f"{n} topics are still being worked out and may be added later by amendment."


def amendment_sections(state: Dict[str, Any]) -> List[str]:
    """After signing: the open topics that are now matched, waiting to be signed as the next amendment."""
    if state.get("status") != "in_effect":
        return []
    return [k for k, v in section_statuses(state).items() if v == "matched"]


def ready_to_sign(state: Dict[str, Any]) -> bool:
    """Every topic is matched or marked "needs a mediator", and there is at least one clause to sign."""
    if state.get("status", "draft") != "draft":
        return False
    if "open" in section_statuses(state).values():
        return False
    return any(r[0] == "item" for r in draft_lines(state))


# --------------------------------------------------------------------------------------
# Creating and updating from shares
# --------------------------------------------------------------------------------------

def new_agreement(shares: Dict[str, Optional[Dict[str, Any]]], names: Dict[str, str]) -> Dict[str, Any]:
    """First draft. shares = {'mother': shared_subset or None, 'father': shared_subset or None}."""
    slots = _child_slots(shares)
    state = {
        "version": 1,
        "status": "draft",
        "createdAt": _now(),
        "names": {r: str(names.get(r) or "")[:MAX_NAME] for r in ROLES},
        "sharedBy": {r: bool(shares.get(r)) for r in ROLES},
        "childSlots": slots,
        "items": {},
        "signatures": {"mother": None, "father": None},
        "effectiveAt": None,
        "finalHash": None,
        "history": [],
        "sectionNotes": {},
    }
    for item_id, kind in item_types(slots).items():
        state["items"][item_id] = _init_item(kind, _extract(shares.get("mother"), item_id),
                                             _extract(shares.get("father"), item_id))
    return state


def apply_share(state: Optional[Dict[str, Any]], shares: Dict[str, Optional[Dict[str, Any]]],
                names: Dict[str, str]) -> Dict[str, Any]:
    """
    A parent shared (or re-shared) their proposals.
    - No agreement yet: create the first draft.
    - Draft: rebuild only the items nobody has acted on yet, so earlier accepts, suggestions
      and notes are kept. Newly added children get their items.
    - In effect: refused; a parent must start a change first.
    """
    if state is None:
        return new_agreement(shares, names)
    if state["status"] != "draft":
        raise AgreementError("This agreement is signed and locked. Open topics are added by amendment.")
    fresh = new_agreement(shares, names)
    before = state
    state = normalized(state)
    state["sharedBy"] = {r: state["sharedBy"].get(r) or fresh["sharedBy"][r] for r in ROLES}
    state["names"] = {r: fresh["names"][r] or state["names"].get(r, "") for r in ROLES}
    state["childSlots"] = sorted(set(state["childSlots"]) | set(fresh["childSlots"]))
    types = item_types(state["childSlots"])
    for item_id in types:
        old = state["items"].get(item_id)
        new = fresh["items"].get(item_id) or _init_item(types[item_id], "", "")
        if old is None or (not old["log"] and not old["notes"]):
            state["items"][item_id] = new
    if _content(state) != _content(before):
        state["version"] += 1
        _clear_signatures(state)
    return state


# --------------------------------------------------------------------------------------
# Parent actions
# --------------------------------------------------------------------------------------

def _other(role: str) -> str:
    return "father" if role == "mother" else "mother"


def _clean_value(kind: str, value: Any) -> Any:
    if kind == "check":
        if value is not True:
            raise AgreementError("Use 'Propose leaving out' to remove this item.")
        return True
    if kind == "choice":
        if value not in FINAL_CHOICES:
            raise AgreementError("Please pick one of the listed options.")
        return value
    if kind == "number":
        s = str(value).strip()
        if not re.fullmatch(r"\d{1,3}", s) or int(s) < 1:
            raise AgreementError("Please enter a whole number.")
        return s
    if kind == "split":
        m = re.fullmatch(r"\s*(\d{1,3})\s*/\s*(\d{1,3})\s*", str(value))
        if not m or int(m.group(1)) + int(m.group(2)) != 100:
            raise AgreementError("Father and Mother should add up to 100%.")
        return f"{int(m.group(1))}/{int(m.group(2))}"
    s = str(value if value is not None else "").strip()
    if not s:
        raise AgreementError("Please write something first.")
    return s[:MAX_TEXT]


def _clear_signatures(state: Dict[str, Any]) -> None:
    """Clears what is being signed now: the draft's signatures, or the pending amendment's (signed parts keep theirs)."""
    if state.get("status", "draft") == "draft":
        state["signatures"] = {"mother": None, "father": None}
    state["amendSignatures"] = {"mother": None, "father": None}


def _content(state: Dict[str, Any]) -> Any:
    """What a version is made of: the children and every item's wording and status (not notes or comments)."""
    return (state["childSlots"], {k: (it["value"], it["leaveOut"], it["accepted"], it["options"])
                                  for k, it in state["items"].items()})


def _new_version(state: Dict[str, Any]) -> None:
    """Every change to the draft makes a new numbered version and clears all approvals."""
    state["version"] += 1
    _clear_signatures(state)


def _locked_check(state: Dict[str, Any], section: Optional[str]) -> None:
    if section in locked_sections(state):
        raise AgreementError("This part is signed and locked. It can't be changed.")


def _sign_box(state: Dict[str, Any], role: str, payload: Dict[str, Any], sigs: Dict[str, Any], digest: str, now: str) -> None:
    if payload.get("version") is None:
        raise AgreementError("Please sign the version you read: its number is shown above the signing box.")
    if str(payload.get("version")) != str(state["version"]):
        raise AgreementError(f"The agreement changed and is now version {state['version']}. Please read it again before signing.")
    if sigs[role]:
        raise AgreementError("You've already signed this version.")
    name = str(payload.get("name") or "").strip()[:MAX_NAME]
    if not name:
        raise AgreementError("Please type your full name to sign.")
    sigs[role] = {"name": name, "at": now, "version": state["version"], "hash": digest}


def _both_signed(sigs: Dict[str, Any]) -> bool:
    m, f = sigs["mother"], sigs["father"]
    return bool(m and f and m.get("hash") == f.get("hash") and m.get("version") == f.get("version"))


def apply_action(state: Dict[str, Any], role: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply one parent's action and return the new agreement. Never trusts the browser:
    the role comes from the logged-in user, and every rule is checked here.

    payload.action is one of:
      accept         {id}                     agree to what the other parent proposed
      propose        {id, value, leaveOut}    suggest wording, or propose leaving the item out
      use_option     {id, fromRole}           pick an answer in a "Needs discussion" item (the other parent's = agreed)
      note           {id, text}               add a note to an item
      comment        {section, text}          add a comment to a topic
      mediator       {section, on}            mark a topic "needs a mediator" (on=false: the parent who marked it unmarks)
      outcome        {section, text}          record a mediator's outcome for a marked topic (a clause once both sign)
      sign           {name, version}          sign the agreement (matched topics only), tied to this version
      sign_amendment {name, version}          sign the amendment that adds newly matched topics
    Signed parts are locked: nothing edits them, and amendments only add topics.
    """
    if role not in ROLES:
        raise AgreementError("Only a parent set up as Mother or Father can change the agreement.")
    if not isinstance(payload, dict):
        raise AgreementError("Unknown request.")
    state = normalized(state)
    action = payload.get("action")
    now = _now()

    if action == "comment":
        section = payload.get("section")
        if section not in SECTION_IDS:
            raise AgreementError("That section isn't part of this agreement.")
        _locked_check(state, section)
        text = str(payload.get("text") or "").strip()[:MAX_NOTE]
        if not text:
            raise AgreementError("Please write a comment first.")
        state["sectionNotes"].setdefault(section, []).append({"by": role, "text": text, "at": now})
        return state

    if action == "sign":
        if state["status"] != "draft":
            raise AgreementError("The agreement is already signed. New topics are added by amendment.")
        if not ready_to_sign(state):
            raise AgreementError("Every topic must be agreed or marked \u201cneeds a mediator\u201d before you can sign.")
        digest = version_hash(state)
        _sign_box(state, role, payload, state["signatures"], digest, now)
        if _both_signed(state["signatures"]):
            st = section_statuses(state)
            matched = [k for k, v in st.items() if v == "matched"]
            state.update(status="in_effect", effectiveAt=now, finalHash=digest)
            state["original"] = {"version": state["version"], "hash": digest, "versionId": version_id(state["version"], digest),
                                 "effectiveAt": now, "signatures": copy.deepcopy(state["signatures"]), "sections": matched,
                                 "lines": draft_lines(state), "openCount": sum(1 for v in st.values() if v == "mediator")}
        return state

    if action == "sign_amendment":
        ids = amendment_sections(state)
        if not ids:
            raise AgreementError("There's no amendment to sign yet.")
        digest = amendment_hash(state)
        sigs = state["amendSignatures"]
        _sign_box(state, role, payload, sigs, digest, now)
        if _both_signed(sigs):
            state["amendments"].append({
                "number": len(state["amendments"]) + 1, "version": state["version"], "hash": digest,
                "versionId": version_id(state["version"], digest), "linkedTo": state["original"]["versionId"],
                "signedAt": now, "signatures": copy.deepcopy(sigs), "sections": ids, "lines": amendment_lines(state),
            })
            state["amendSignatures"] = {"mother": None, "father": None}
        return state

    if action in ("mediator", "outcome"):
        section = payload.get("section")
        if section not in SECTION_IDS or section in NO_MEDIATOR:
            raise AgreementError("That topic can't be set aside for a mediator.")
        _locked_check(state, section)
        st = section_statuses(state).get(section)
        marks, outcomes = state["mediator"], state["outcomes"]
        if action == "mediator" and payload.get("on") is not False:
            if st != "open":
                raise AgreementError("Only a topic that isn't agreed yet can be marked \u201cneeds a mediator\u201d.")
            marks[section] = {"by": role, "at": now}
        elif action == "mediator":
            if (marks.get(section) or {}).get("by") != role or section in outcomes:
                raise AgreementError("Only the parent who marked this topic can remove the mark.")
            del marks[section]
        else:
            if section not in marks:
                raise AgreementError("Mark this topic \u201cneeds a mediator\u201d first.")
            text = str(payload.get("text") or "").strip()[:MAX_TEXT]
            if not text:
                raise AgreementError("Please write the mediator's outcome first.")
            outcomes[section] = {"text": text, "by": role, "at": now}
        _new_version(state)
        return state

    if action == "start_change":
        raise AgreementError("A signed agreement stays locked. Open topics are added by amendment.")

    item_id = payload.get("id")
    types = item_types(state["childSlots"])
    if item_id not in state["items"] or item_id not in types:
        raise AgreementError("That item isn't part of this agreement.")
    section = section_of(state, item_id)
    _locked_check(state, section)
    if section in state["outcomes"]:
        raise AgreementError("A mediator's outcome is recorded for this topic. Change the outcome instead.")
    kind = types[item_id]
    it = state["items"][item_id]
    st = status_of(it)

    if action == "note":
        text = str(payload.get("text") or "").strip()[:MAX_NOTE]
        if not text:
            raise AgreementError("Please write a note first.")
        it["notes"].append({"by": role, "text": text, "at": now})
        return state

    if action == "accept":
        if st != "proposed" or it["accepted"][role]:
            raise AgreementError("There's nothing from the other parent to accept here.")
        it["accepted"][role] = True
        it["log"].append({"by": role, "action": "agreed to leave this out" if it["leaveOut"] else "accepted", "at": now})
        _new_version(state)
        return state

    accepted = {role: True, _other(role): False}
    if action == "use_option":
        src = payload.get("fromRole")
        if st != "discussion" or src not in ROLES:
            raise AgreementError("There are no answers to choose between here.")
        value = it["options"][src]
        leave_out = False
        if src == role:
            log_text = "chose their own answer"
        else:
            # The other parent wrote this answer, so choosing it means both parents agree.
            accepted = {"mother": True, "father": True}
            log_text = f"accepted {ROLE_LABEL[src]}'s answer"
    elif action == "propose":
        leave_out = payload.get("leaveOut") is True
        value = it["value"] if leave_out else _clean_value("text" if kind in ("joint", "long") else kind,
                                                            payload.get("value"))
        log_text = "proposed leaving this out" if leave_out else (
            "proposed including this" if kind == "check" else "suggested this wording")
    else:
        raise AgreementError("Unknown request.")

    it["value"] = value
    it["leaveOut"] = leave_out
    it["options"] = None
    it["accepted"] = accepted
    it["log"].append({"by": role, "action": log_text, "at": now})
    _new_version(state)
    return state


def can_withdraw(state: Dict[str, Any]) -> bool:
    """A parent may stop sharing (deleting the draft for both) only before any version has been approved by both."""
    return state["status"] == "draft" and not state.get("history")


def needs_response(state: Dict[str, Any], role: str) -> int:
    """How many items are waiting on this parent (for badges): only in open topics, never set-aside or signed ones."""
    st = section_statuses(state)
    n = 0
    for sec in _sections(state):
        if st.get(sec["id"]) != "open":
            continue
        for d in sec["items"]:
            it = state["items"].get(d.get("id"))
            if not it:
                continue
            s_ = status_of(it)
            if s_ in ("discussion", "empty") or (s_ == "proposed" and not it["accepted"][role]):
                n += 1
    return n


def readiness_step(my_signed: bool, my_shared: bool, state: Optional[Dict[str, Any]]) -> str:
    """Which "From Alignment to Agreement" step to offer. Uses only what the co-parent chose to share."""
    if state:
        return "add_mine" if (my_signed and not my_shared and state["status"] == "draft") else "open_agreement"
    return "create" if my_signed else "finish_statement"



# --------------------------------------------------------------------------------------
# The text of a version (what is approved, hashed and printed in the final PDF)
# --------------------------------------------------------------------------------------

def _child_label(state: Dict[str, Any], i: int) -> str:
    it = state["items"].get(f"child{i}") or {}
    return it.get("value") or (it.get("options") or {}).get("mother") or (it.get("options") or {}).get("father") or f"Child {i}"


def display_value(d: Dict[str, Any], v: Any) -> str:
    if d["type"] == "check":
        return d["text"]
    if d["type"] == "choice":
        return FINAL_TEXT.get(v, str(v))
    if d["type"] == "split":
        f, _, m = str(v).partition("/")
        return f"Father {f or '?'}% / Mother {m or '?'}%"
    if d["type"] == "number":
        return f"{v} {d.get('unit', '')}".strip()
    return str(v)


def label_of(state: Dict[str, Any], d: Dict[str, Any]) -> str:
    label = d.get("label") or ""
    return f"{_child_label(state, d['childLabel'])}: {label}" if d.get("childLabel") else label


def clause_lines(state: Dict[str, Any], sec_ids: set) -> List[List[str]]:
    """[kind, label, text] rows (section | sub | item) for these topics: agreed wording only, or the mediator's outcome."""
    rows: List[List[str]] = []
    outcomes = state.get("outcomes") or {}
    for sec in _sections(state):
        if sec["id"] not in sec_ids:
            continue
        body: List[List[str]] = []
        if sec["id"] in outcomes:
            body.append(["item", "Outcome recorded from mediation", outcomes[sec["id"]]["text"]])
        else:
            sub = None
            for d in sec["items"]:
                if "sub" in d:
                    sub = d["sub"]
                    continue
                it = state["items"].get(d["id"])
                if not it or status_of(it) != "agreed":
                    continue
                if sub:
                    body.append(["sub", sub, ""])
                    sub = None
                body.append(["item", label_of(state, d), display_value(d, it["value"])])
        if body:
            rows += [["section", sec["title"], ""]] + body
    return rows


def draft_lines(state: Dict[str, Any]) -> List[List[str]]:
    """What the parents sign: matched topics as clauses, plus how many topics are still being worked out."""
    st = section_statuses(state)
    rows = clause_lines(state, {k for k, v in st.items() if v == "matched"})
    note = open_note(sum(1 for v in st.values() if v in ("open", "mediator")))
    return rows + ([["note", "", note]] if note else [])


def version_lines(state: Dict[str, Any]) -> List[List[str]]:
    if state.get("status") == "in_effect" and state.get("original"):
        return state["original"]["lines"]
    return draft_lines(state)


def amendment_lines(state: Dict[str, Any]) -> List[List[str]]:
    ids = amendment_sections(state)
    rows = clause_lines(state, set(ids))
    note = open_note(open_topics(state) - len(ids))
    return rows + ([["note", "", note]] if note else [])


def _text(head: List[str], rows: List[List[str]]) -> str:
    body = []
    for kind, label, text in rows:
        if kind == "section":
            body.append(f"\n{label.upper()}")
        elif kind == "sub":
            body.append(f"  {label}")
        elif kind == "note":
            body.append(f"\n{text}")
        else:
            body.append(f"- {label + ': ' if label else ''}{text}")
    return "\n".join(head + body)


def version_text(state: Dict[str, Any]) -> str:
    head = [f"SA CoParents Co-Parenting Agreement, version {state['version']}",
            "Children: " + ", ".join(_child_label(state, i) for i in state["childSlots"])]
    return _text(head, draft_lines(state))


def version_hash(state: Dict[str, Any]) -> str:
    """SHA-256 of the version's text: both signatures must carry the same one for the agreement to lock."""
    return hashlib.sha256(version_text(state).encode("utf-8")).hexdigest()


def amendment_hash(state: Dict[str, Any]) -> str:
    n = len(state.get("amendments") or []) + 1
    head = [f"Amendment {n} to SA CoParents Co-Parenting Agreement {state['original']['versionId']}, version {state['version']}"]
    return hashlib.sha256(_text(head, amendment_lines(state)).encode("utf-8")).hexdigest()


def signing_view(state: Dict[str, Any]) -> Dict[str, Any]:
    """What can be signed right now: the agreement (draft), the next amendment, or nothing."""
    v = state["version"]
    if state.get("status") != "in_effect":
        digest = version_hash(state)
        n = sum(1 for x in section_statuses(state).values() if x in ("open", "mediator"))
        return {"kind": "agreement", "version": v, "versionId": version_id(v, digest), "hash": digest,
                "ready": ready_to_sign(state), "signatures": state["signatures"], "note": open_note(n)}
    ids = amendment_sections(state)
    if not ids:
        return {"kind": None, "version": v, "note": open_note(open_topics(state))}
    digest = amendment_hash(state)
    return {"kind": "amendment", "number": len(state["amendments"]) + 1, "version": v, "versionId": version_id(v, digest),
            "hash": digest, "ready": True, "signatures": state["amendSignatures"], "sections": ids,
            "note": open_note(open_topics(state) - len(ids))}


def signed_view(state: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Only what both parents signed (stays viewable during a hold). None before the first signing."""
    if not state.get("original"):
        return None
    return {"original": state["original"], "amendments": state.get("amendments") or [], "openTopics": open_topics(state),
            "names": state.get("names") or {}, "history": history(state)}


def history(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The signed agreement, then each signed amendment: date, version ID, topics signed, topics still open after it."""
    o = state.get("original")
    if not o:
        return []

    def titles(lines: List[List[str]]) -> List[str]:
        return [label for kind, label, _ in lines if kind == "section"]

    left = o.get("openCount", 0)
    out = [{"kind": "agreement", "number": 0, "at": o["effectiveAt"], "versionId": o["versionId"],
            "topics": titles(o["lines"]), "openAfter": left}]
    for a in state.get("amendments") or []:
        left = max(0, left - len(a.get("sections") or []))
        out.append({"kind": "amendment", "number": a["number"], "at": a["signedAt"], "versionId": a["versionId"],
                    "linkedTo": a["linkedTo"], "topics": titles(a["lines"]), "openAfter": left})
    return out


def answers_changed(old: Dict[str, Any], new: Dict[str, Any]) -> bool:
    """True when any statement answer (not the signature fields) differs; blank, None and False count as the same."""
    def norm(v: Any) -> Any:
        return "" if v in (None, False, "") else v
    keys = (set(old) | set(new)) - {"confirm_sign", "sig_typed", "signed_at"}
    return any(norm(old.get(k)) != norm(new.get(k)) for k in keys)


def _sig_count(state: Dict[str, Any]) -> int:
    key = "amendSignatures" if state.get("status") == "in_effect" else "signatures"
    return sum(1 for r in ROLES if (state.get(key) or {}).get(r))


def signing_events(before: Dict[str, Any], after: Dict[str, Any], action: str) -> List[Tuple[str, str]]:
    """(to, message) notifications for signing; to = "both" or "other"."""
    if action in ("sign", "sign_amendment"):
        if (after["status"] == "in_effect" and before.get("status") != "in_effect") or \
                len(after.get("amendments") or []) > len(before.get("amendments") or []):
            return [("both", SIGNED)]
        return [("other", CO_SIGNED)]
    if after["version"] == before["version"]:
        return []
    if _sig_count(before):
        return [("both", CHANGED)]
    if after["status"] == "draft" and ready_to_sign(after) and not ready_to_sign(before):
        return [("both", READY)]
    if amendment_sections(after) and not amendment_sections(before):
        return [("both", AMEND_READY)]
    return []


# ---------------------------------------------------------------- What changed since a parent last signed

NOT_IN_SIGNED = "(not in the version you signed)"
REMOVED = "(removed)"
OPEN_TITLE = "Topics still being worked out"


def approval_snapshot(state: Dict[str, Any], action: Optional[str]) -> Optional[Dict[str, Any]]:
    """What this parent is signing right now (taken before the action), to compare with the next version they sign."""
    if action == "sign":
        return {"kind": "agreement", "version": state["version"], "lines": draft_lines(state)}
    if action == "sign_amendment":
        return {"kind": "amendment", "number": len(state.get("amendments") or []) + 1, "version": state["version"],
                "lines": amendment_lines(state)}
    return None


def _entries(lines: List[List[str]]) -> Dict[Tuple[str, str, str], Tuple[str, str, str]]:
    """(topic, sub, key) -> (topic, label, text) in page order; bullet clauses are keyed by their wording."""
    out: Dict[Tuple[str, str, str], Tuple[str, str, str]] = {}
    sec, sub = "", ""
    for kind, label, text in lines:
        if kind == "section":
            sec, sub = label, ""
        elif kind == "sub":
            sub = label
        elif kind == "note":
            out[(OPEN_TITLE, "", "note")] = (OPEN_TITLE, "Count", text)
        else:
            shown = f"{sub}: {label}" if sub and label else label
            out[(sec, sub, label or text)] = (sec, shown, text)
    return out


def diff_lines(old: List[List[str]], new: List[List[str]]) -> List[Dict[str, Any]]:
    """Topic by topic: each clause that was added, removed or reworded, with its old and new wording."""
    a, b = _entries(old), _entries(new)
    rows: List[Tuple[str, Dict[str, str]]] = []
    for k, (sec, label, text) in b.items():
        if k not in a:
            rows.append((sec, {"label": label or text, "before": NOT_IN_SIGNED, "after": text if label else "Included"}))
        elif a[k][2] != text:
            rows.append((sec, {"label": label, "before": a[k][2], "after": text}))
    for k, (sec, label, text) in a.items():
        if k not in b:
            rows.append((sec, {"label": label or text, "before": text if label else "Included", "after": REMOVED}))
    out: List[Dict[str, Any]] = []
    for sec, item in rows:
        group = next((g for g in out if g["section"] == sec), None)
        if not group:
            group = {"section": sec, "items": []}
            out.append(group)
        group["items"].append(item)
    return out


def change_note(approved: Optional[Dict[str, Any]], state: Dict[str, Any], signing: Dict[str, Any],
                role: str) -> Optional[Dict[str, Any]]:
    """For a parent asked to sign again: what changed since the version they last signed. Never says who changed it."""
    kind = signing.get("kind")
    if not approved or not kind or (signing.get("signatures") or {}).get(role) or approved.get("kind") != kind:
        return None
    if kind == "amendment" and approved.get("number") != signing.get("number"):
        return None
    now = draft_lines(state) if kind == "agreement" else amendment_lines(state)
    return {"version": approved["version"], "sections": diff_lines(approved["lines"], now)}


# ---------------------------------------------------------------- Mediator handout

def pending_amendment(state: Dict[str, Any]) -> Optional[int]:
    """The number of the amendment waiting for signatures, if any."""
    sg = signing_view(state)
    return sg.get("number") if sg.get("kind") == "amendment" else None


def handout_topics(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Topics marked "needs a mediator", each with the questions still to decide. Never anyone's answers."""
    st = section_statuses(state)
    out: List[Dict[str, Any]] = []
    for sec in _sections(state):
        if st.get(sec["id"]) != "mediator":
            continue
        qs: List[str] = []
        sub = None
        for d in sec["items"]:
            if "sub" in d:
                sub = d["sub"]
                continue
            it = state["items"].get(d["id"])
            if it and status_of(it) in ("agreed", "out"):
                continue
            q = label_of(state, d) if d.get("label") else f"Whether to include: \u201c{d.get('text', '')}\u201d"
            qs.append(f"{sub}: {q}" if sub else q)
        out.append({"title": sec["title"], "questions": qs})
    return out
