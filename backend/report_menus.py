"""Admin-editable report menus: options for the Court, the Resource Directory (verification dates) and the Professional Roster (disclosures).
Stored as one override document; every report render reads the current menus, and finalized reports freeze them in their snapshot."""
import re
from datetime import datetime, timezone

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


def render_menus(m: dict) -> dict:
    """What the report generator and builder consume (roster folded into resources; platform never editable)."""
    return {"options": m["options"], "resources": m["resources"] + [roster_to_resource(r) for r in m["roster"]], "platform": H.PLATFORM}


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
                e.update({"role": _s(r.get("role"), 80), "credentials": _s(r.get("credentials"), 80), "disclosure": _s(r.get("disclosure"), 240)})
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
                "updated_at": (doc or {}).get("updated_at"), "updated_by": (doc or {}).get("updated_by")}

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
        await db.report_menus_history.insert_one({**clean, "saved_at": now, "saved_by": user.get("email", "")})
        return await _current()

    @r.post("/admin/report-menus/reset")
    async def reset_menus(user=Depends(get_current_user)):
        """Back to the package seed; the override document is kept (soft reset) and the history keeps every earlier save."""
        admin(user)
        now = datetime.now(timezone.utc).isoformat()
        await db.report_menus.replace_one({"_id": "current"}, {"_id": "current", **defaults(), "reset": True, "updated_at": now, "updated_by": user.get("email", "")}, upsert=True)
        return await _current()

    return r
