"""Admin-editable report menus: options for the Court, the Resource Directory (verification dates) and the Professional Roster (disclosures).
Stored as one override document; every report render reads the current menus, and finalized reports freeze them in their snapshot."""
import re
import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

import lens_v3_html as H

SEEDED_OPTION_KEYS = tuple(o["key"] for o in H.OPTIONS)
DEFAULT_RESOURCES = [{"key": "hcc", "name": "Helping Children Cope with Divorce", "forText": "Four-hour co-parenting class, $35", "contact": "family-service.org", "verified": True, "verified_on": "2026-05-01"}]
DEFAULT_ROSTER = [
    {"key": "brad", "name": "Brad Craig", "role": "", "credentials": "", "forText": "", "contact": "", "disclosure": "", "verified": False, "verified_on": ""},
    {"key": "kelly", "name": "Kelly Bernstein", "role": "", "credentials": "", "forText": "", "contact": "", "disclosure": "", "verified": False, "verified_on": ""},
]
_KEY = re.compile(r"^[a-z0-9_-]{2,24}$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _s(v, n: int) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def roster_to_resource(r: dict) -> dict:
    """A roster professional prints like any resource row: name · role, what for, contact · Relationship: disclosure."""
    name = r["name"] + (f" · {r['role']}" if r.get("role") else "") + (f", {r['credentials']}" if r.get("credentials") else "")
    contact = r.get("contact") or ""
    if r.get("disclosure"):
        contact = (contact + " · " if contact else "") + f"Relationship: {r['disclosure']}"
    return {"key": r["key"], "name": name, "forText": r.get("forText") or "", "contact": contact, "verified": bool(r.get("verified")), "verified_on": r.get("verified_on") or "", "roster": True}


def defaults() -> dict:
    return {"options": [dict(o) for o in H.OPTIONS], "resources": [dict(r) for r in DEFAULT_RESOURCES], "roster": [dict(r) for r in DEFAULT_ROSTER]}


def credential_status(r: dict, today: date | None = None) -> dict | None:
    """Expired licences drop a roster professional out of the reports; expiring ones are flagged to admins."""
    exp = r.get("license_expires")
    if not exp:
        return None
    today = today or datetime.now(timezone.utc).date()
    try:
        days = (date.fromisoformat(exp) - today).days
    except ValueError:
        return None
    if days < 0:
        return {"key": r["key"], "name": r["name"], "status": "expired", "license_expires": exp, "days": days, "license_url": r.get("license_url") or ""}
    if days <= 60:
        return {"key": r["key"], "name": r["name"], "status": "expiring", "license_expires": exp, "days": days, "license_url": r.get("license_url") or ""}
    return None


def _effective_roster(roster: list) -> list:
    return [{**r, "verified": False} if (credential_status(r) or {}).get("status") == "expired" else r for r in roster]


def render_menus(m: dict) -> dict:
    """What the report generator and builder consume (roster folded into resources; platform never editable)."""
    return {"options": m["options"], "resources": m["resources"] + [roster_to_resource(r) for r in _effective_roster(m["roster"])], "platform": H.PLATFORM}


def _clean(body: dict) -> dict:
    out, seen = {"options": [], "resources": [], "roster": []}, set()
    for o in body.get("options") or []:
        k = _s(o.get("key"), 24).lower()
        if not _KEY.match(k) or k in seen:
            raise HTTPException(status_code=400, detail=f"Option key '{k}' is missing, invalid or repeated (letters, digits, - or _ only).")
        seen.add(k)
        if not _s(o.get("name"), 90) or not _s(o.get("short"), 120) or not _s(o.get("what"), 400):
            raise HTTPException(status_code=400, detail=f"Option '{k}': name, short phrase and 'what it is' are all required.")
        out["options"].append({"key": k, "name": _s(o.get("name"), 90), "short": _s(o.get("short"), 120), "what": _s(o.get("what"), 400),
                               **({"fvLine": _s(o.get("fvLine"), 300)} if _s(o.get("fvLine"), 300) else {}), **({"comm": True} if o.get("comm") or k == "proto" else {})})
    missing = [k for k in SEEDED_OPTION_KEYS if k not in seen]
    if missing:
        raise HTTPException(status_code=400, detail="The seeded options can be edited but not removed; missing: " + ", ".join(missing) + ".")
    for kind, n in (("resources", "Resource"), ("roster", "Roster entry")):
        for r in body.get(kind) or []:
            k = _s(r.get("key"), 24).lower()
            if not _KEY.match(k) or k in seen:
                raise HTTPException(status_code=400, detail=f"{n} key '{k}' is missing, invalid or repeated.")
            seen.add(k)
            if not _s(r.get("name"), 120):
                raise HTTPException(status_code=400, detail=f"{n} '{k}': a name is required.")
            d = _s(r.get("verified_on"), 10)
            if d and not _DATE.match(d):
                raise HTTPException(status_code=400, detail=f"{n} '{r.get('name')}': the verification date must be YYYY-MM-DD.")
            ver = bool(r.get("verified"))
            if ver and not d:
                raise HTTPException(status_code=400, detail=f"{n} '{r.get('name')}' is marked verified but has no verification date.")
            e = {"key": k, "name": _s(r.get("name"), 120), "forText": _s(r.get("forText"), 160), "contact": _s(r.get("contact"), 200), "verified": ver, "verified_on": d}
            if kind == "roster":
                e.update({"role": _s(r.get("role"), 80), "credentials": _s(r.get("credentials"), 80), "disclosure": _s(r.get("disclosure"), 240),
                          "license_url": _s(r.get("license_url"), 300), "license_expires": _s(r.get("license_expires"), 10)})
                if e["license_url"] and not re.match(r"^https?://", e["license_url"]):
                    raise HTTPException(status_code=400, detail=f"Roster entry '{e['name']}': the licence lookup link must start with http:// or https://.")
                if e["license_expires"] and not _DATE.match(e["license_expires"]):
                    raise HTTPException(status_code=400, detail=f"Roster entry '{e['name']}': the licence expiry date must be YYYY-MM-DD.")
                if ver and not (e["role"] and e["disclosure"]):
                    raise HTTPException(status_code=400, detail=f"Roster entry '{e['name']}': a verified professional needs a role and a relationship disclosure (write 'None' if there is none).")
            out[kind].append(e)
    return out


async def load_menus(db) -> dict:
    doc = await db.report_menus.find_one({"_id": "current"}, {"_id": 0})
    m = {**defaults(), **{k: doc[k] for k in ("options", "resources", "roster") if doc and k in doc}}
    return {**render_menus(m), "roster_raw": m["roster"], "resources_raw": m["resources"]}


class MenusIn(BaseModel):
    options: list[dict] = []
    resources: list[dict] = []
    roster: list[dict] = []


def build_router(db, get_current_user, log_event) -> APIRouter:
    r = APIRouter()

    def admin(user):
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin only")

    async def _current() -> dict:
        doc = await db.report_menus.find_one({"_id": "current"}, {"_id": 0})
        m = {**defaults(), **{k: doc[k] for k in ("options", "resources", "roster") if doc and k in doc}}
        return {**m, "platform": H.PLATFORM, "seeded_option_keys": list(SEEDED_OPTION_KEYS), "customized": bool(doc) and not doc.get("reset"),
                "credential_alerts": [a for a in (credential_status(r) for r in m["roster"]) if a],
                "updated_at": (doc or {}).get("updated_at"), "updated_by": (doc or {}).get("updated_by")}

    async def _record(clean: dict, user: dict, now: str, **extra) -> None:
        await db.report_menus_history.insert_one({"id": uuid.uuid4().hex[:12], **clean, "saved_at": now, "saved_by": user.get("email", ""), **extra})

    def _changed(new: dict, old: dict | None) -> list:
        return [k for k in ("options", "resources", "roster") if old is None or new.get(k) != old.get(k)]

    @r.get("/admin/report-menus")
    async def get_menus(user=Depends(get_current_user)):
        admin(user)
        return await _current()

    @r.put("/admin/report-menus")
    async def put_menus(body: MenusIn, user=Depends(get_current_user)):
        admin(user)
        clean = _clean(body.model_dump())
        now = datetime.now(timezone.utc).isoformat()
        await db.report_menus.replace_one({"_id": "current"}, {"_id": "current", **clean, "reset": False, "updated_at": now, "updated_by": user.get("email", "")}, upsert=True)
        await _record(clean, user, now, kind="save")
        return await _current()

    @r.get("/admin/report-menus/history")
    async def history(user=Depends(get_current_user)):
        """Who changed which menu and when (newest first), with one-click restore."""
        admin(user)
        rows = await db.report_menus_history.find({}, {"_id": 0}).sort("saved_at", -1).to_list(60)
        out = []
        for i, h in enumerate(rows):
            prev = rows[i + 1] if i + 1 < len(rows) else None
            out.append({"id": h.get("id"), "saved_at": h.get("saved_at"), "saved_by": h.get("saved_by"), "kind": h.get("kind", "save"), "restored_from": h.get("restored_from"),
                        "changed": _changed(h, prev), "counts": {k: len(h.get(k) or []) for k in ("options", "resources", "roster")}})
        return out

    @r.post("/admin/report-menus/restore/{hid}")
    async def restore(hid: str, user=Depends(get_current_user)):
        admin(user)
        h = await db.report_menus_history.find_one({"id": hid}, {"_id": 0})
        if not h:
            raise HTTPException(status_code=404, detail="That version is not in the history")
        clean = _clean({k: h.get(k) or [] for k in ("options", "resources", "roster")})
        now = datetime.now(timezone.utc).isoformat()
        await db.report_menus.replace_one({"_id": "current"}, {"_id": "current", **clean, "reset": False, "updated_at": now, "updated_by": user.get("email", "")}, upsert=True)
        await _record(clean, user, now, kind="restore", restored_from=hid)
        return await _current()

    @r.post("/admin/report-menus/reset")
    async def reset_menus(user=Depends(get_current_user)):
        """Back to the package seed; the override document is kept (soft reset) and the history keeps every earlier save."""
        admin(user)
        now = datetime.now(timezone.utc).isoformat()
        await db.report_menus.replace_one({"_id": "current"}, {"_id": "current", **defaults(), "reset": True, "updated_at": now, "updated_by": user.get("email", "")}, upsert=True)
        await _record(defaults(), user, now, kind="reset")
        return await _current()

    return r
