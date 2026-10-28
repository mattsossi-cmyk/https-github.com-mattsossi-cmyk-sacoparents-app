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
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

ROLES = ("mother", "father")
ROLE_LABEL = {"mother": "Mother", "father": "Father"}
MAX_CHILDREN = 5
AREAS = ("med", "edu", "couns", "extra")
FINAL_CHOICES = ("mediator", "coordinator", "court_order", "status_quo")

MAX_TEXT = 2000
MAX_NOTE = 1000
MAX_NAME = 120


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
        "med_emergency", "med_emergency_hours", "med_routine", "med_records",
        "edu_daily", "edu_deadlines", "couns_section5", "couns_urgent", "couns_continue",
        "extra_continue", "extra_written", "extra_child_interest", "review_months",
    }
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

AGREEMENT_CHECKS = [
    "commit_no_badmouth", "commit_no_messenger", "commit_call_access", "commit_transitions",
    "dis_keep_from_children", "dis_in_writing",
    "school_counselor_allowed", "counselor_neutral", "school_records_equal",
    "covenant_commit", "attend_greet_freely", "attend_no_friction",
    "protocol_support",
    "phone_travels", "charge_central", "passwords_shared",
    "call_protection", "no_reading_messages", "location_child_safety", "no_tracking_coparent",
    "no_post_coparent", "no_child_social_pressure", "no_location_posts", "notify_online_24h",
    "dis_child_voice",
    "med_emergency", "med_routine", "med_records", "edu_daily", "edu_deadlines",
    "couns_section5", "couns_urgent", "couns_continue",
    "extra_continue", "extra_written", "extra_child_interest",
]
AGREEMENT_TEXT = [
    "phone_age", "social_age", "curfew_school", "curfew_weekend",
    "controls_app", "device_free_times", "purchase_rules", "call_window",
    "photo_posting_rule", "gaming_chat_rules",
] + [f"{a}_{f}" for a in AREAS for f in ("notice", "opinion")]
AGREEMENT_LONG = [
    "bully_school_action", "bully_confidence_action", "bully_coparent_action", "bully_digital_action",
] + [f"{a}_notes" for a in AREAS]
AGREEMENT_NUMBERS = ["max_activities", "review_months", "med_emergency_hours"] + [f"{a}_days" for a in AREAS]
AGREEMENT_CHOICES = [f"{a}_final" for a in AREAS]


def item_types(child_slots: List[int]) -> Dict[str, str]:
    """Every agreement item id and its type, for the children in this agreement."""
    types: Dict[str, str] = {}
    for i in child_slots:
        types[f"child{i}"] = "text"
        types[f"ptg_c{i}_goal"] = "long"
        for k in ("devices", "owner", "apps"):
            types[f"dev_c{i}_{k}"] = "text"
    types["shared_purpose"] = "joint"
    types["cost_split"] = "split"
    for k in AGREEMENT_CHECKS:
        types[k] = "check"
    for k in AGREEMENT_TEXT:
        types[k] = "text"
    for k in AGREEMENT_LONG:
        types[k] = "long"
    for k in AGREEMENT_NUMBERS:
        types[k] = "number"
    for k in AGREEMENT_CHOICES:
        types[k] = "choice"
    return types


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


def ready_to_sign(state: Dict[str, Any]) -> bool:
    return all(status_of(it) in ("agreed", "out") for it in state["items"].values())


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
        "history": [],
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
        raise AgreementError("This agreement is in effect. Start a change before sharing new proposals.")
    fresh = new_agreement(shares, names)
    state = copy.deepcopy(state)
    state["sharedBy"] = {r: state["sharedBy"].get(r) or fresh["sharedBy"][r] for r in ROLES}
    state["names"] = {r: fresh["names"][r] or state["names"].get(r, "") for r in ROLES}
    state["childSlots"] = sorted(set(state["childSlots"]) | set(fresh["childSlots"]))
    types = item_types(state["childSlots"])
    for item_id in types:
        old = state["items"].get(item_id)
        new = fresh["items"].get(item_id) or _init_item(types[item_id], "", "")
        if old is None or (not old["log"] and not old["notes"]):
            state["items"][item_id] = new
    if state["signatures"]["mother"] or state["signatures"]["father"]:
        state["signatures"] = {"mother": None, "father": None}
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
    state["signatures"] = {"mother": None, "father": None}


def apply_action(state: Dict[str, Any], role: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Apply one parent's action and return the new agreement. Never trusts the browser:
    the role comes from the logged-in user, and every rule is checked here.

    payload.action is one of:
      accept       {id}                       agree to what the other parent proposed
      propose      {id, value, leaveOut}      suggest wording, or propose leaving the item out
      use_option   {id, fromRole}             pick one parent's answer in a "Needs discussion" item
      note         {id, text}                 add a note
      sign         {name}                     sign the current version
      start_change {}                         open a new version of an agreement in effect
    """
    if role not in ROLES:
        raise AgreementError("Only a parent set up as Mother or Father can change the agreement.")
    if not isinstance(payload, dict):
        raise AgreementError("Unknown request.")
    state = copy.deepcopy(state)
    action = payload.get("action")
    now = _now()

    if action == "start_change":
        if state["status"] != "in_effect":
            raise AgreementError("Only an agreement that is in effect can be changed this way.")
        state["history"].append({
            "version": state["version"], "effectiveAt": state["effectiveAt"],
            "signatures": copy.deepcopy(state["signatures"]), "items": copy.deepcopy(state["items"]),
        })
        state["version"] += 1
        state["status"] = "draft"
        state["effectiveAt"] = None
        _clear_signatures(state)
        return state

    if state["status"] != "draft":
        raise AgreementError("This version is in effect. Start a change to edit it.")

    if action == "sign":
        if not ready_to_sign(state):
            raise AgreementError("Every item must be agreed or left out before signing.")
        if state["signatures"][role]:
            raise AgreementError("You've already signed this version.")
        name = str(payload.get("name") or "").strip()[:MAX_NAME]
        if not name:
            raise AgreementError("Please type your full name to sign.")
        state["signatures"][role] = {"name": name, "at": now}
        if state["signatures"]["mother"] and state["signatures"]["father"]:
            state["status"] = "in_effect"
            state["effectiveAt"] = now
        return state

    item_id = payload.get("id")
    types = item_types(state["childSlots"])
    if item_id not in state["items"] or item_id not in types:
        raise AgreementError("That item isn't part of this agreement.")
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
        _clear_signatures(state)
        return state

    if action == "use_option":
        src = payload.get("fromRole")
        if st != "discussion" or src not in ROLES:
            raise AgreementError("There are no answers to choose between here.")
        value = it["options"][src]
        log_text = f"chose {ROLE_LABEL[src]}'s answer"
        leave_out = False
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
    it["accepted"] = {role: True, _other(role): False}
    it["log"].append({"by": role, "action": log_text, "at": now})
    _clear_signatures(state)
    return state


def can_withdraw(state: Dict[str, Any]) -> bool:
    """A parent may stop sharing (deleting the draft for both) only before a first version is in effect."""
    return state["status"] == "draft" and state["version"] == 1 and not state["history"]


def needs_response(state: Dict[str, Any], role: str) -> int:
    """How many items are waiting on this parent (for badges and reminders)."""
    n = 0
    for it in state["items"].values():
        st = status_of(it)
        if st in ("discussion", "empty") or (st == "proposed" and not it["accepted"][role]):
            n += 1
    return n
