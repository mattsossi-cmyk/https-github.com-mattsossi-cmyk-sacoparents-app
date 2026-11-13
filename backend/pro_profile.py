"""Professional profile: report-cover contact details and cover images (headshot / firm logo) in Emergent Object Storage,
plus an opt-in public (unguessable-URL) copy of the headshot for the email signature."""
import io
import secrets
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from PIL import Image
from pydantic import BaseModel

from core import db
from storage import APP_NAME, get_object, put_object

SLOTS = ("headshot", "firm_logo", "signature")
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
MAX_IMAGE = 2 * 1024 * 1024


class ContactIn(BaseModel):
    phone: str = ""
    organization: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip: str = ""
    pro_role: str = ""
    bar_number: str = ""
    license_number: str = ""


CONTACT_KEYS = tuple(ContactIn.model_fields)


class SignaturePhotoIn(BaseModel):
    enabled: bool


def _square_jpeg(data: bytes, size: int = 160) -> bytes:
    im = Image.open(io.BytesIO(data)).convert("RGB")
    side = min(im.size)
    left, top = (im.width - side) // 2, (im.height - side) // 2
    out = io.BytesIO()
    im.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS).save(out, "JPEG", quality=86, optimize=True)
    return out.getvalue()


def _pro(user):
    if user.get("role") not in ("professional", "admin"):
        raise HTTPException(status_code=403, detail="Professional access required.")


def _slot(slot: str) -> str:
    if slot not in SLOTS:
        raise HTTPException(status_code=404, detail="Unknown image slot")
    return slot


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()
    me = APIRouter(prefix="/me/profile")

    @me.get("/contact")
    async def get_contact(user=Depends(get_current_user)):
        _pro(user)
        p = user.get("profile") or {}
        return {k: p.get(k, "") for k in CONTACT_KEYS} | {"images": {k: bool(v) for k, v in (p.get("images") or {}).items()}}

    @me.put("/contact")
    async def set_contact(body: ContactIn, user=Depends(get_current_user)):
        _pro(user)
        upd = {f"profile.{k}": (v or "").strip()[:200] for k, v in body.model_dump().items()}
        upd["profile.zip"] = upd["profile.zip"][:10]
        await db.users.update_one({"_id": user["_id"]}, {"$set": upd})
        return {k.split(".", 1)[1]: v for k, v in upd.items()}

    @me.post("/image/{slot}")
    async def upload_image(slot: str, file: UploadFile = File(...), user=Depends(get_current_user)):
        _pro(user)
        slot = _slot(slot)
        ext = IMAGE_TYPES.get(file.content_type or "")
        if not ext:
            raise HTTPException(status_code=400, detail="Upload a JPG, PNG or WebP image")
        data = await file.read()
        if len(data) > MAX_IMAGE:
            raise HTTPException(status_code=413, detail="Image must be 2 MB or smaller")
        res = put_object(f"{APP_NAME}/profile/{user['_id']}/{slot}-{uuid.uuid4()}.{ext}", data, file.content_type)
        ref = {"path": res["path"], "content_type": file.content_type, "uploaded_at": datetime.now(timezone.utc).isoformat()}
        await db.users.update_one({"_id": user["_id"]}, {"$set": {f"profile.images.{slot}": ref}})
        return {"slot": slot, "uploaded_at": ref["uploaded_at"]}

    @me.delete("/image/{slot}")
    async def remove_image(slot: str, user=Depends(get_current_user)):
        _pro(user)
        unset = {f"profile.images.{_slot(slot)}": ""}
        if slot == "headshot":
            unset["profile.signature_photo_token"] = ""  # no headshot, nothing to publish
        await db.users.update_one({"_id": user["_id"]}, {"$unset": unset})
        return {"ok": True}

    @me.get("/image/{slot}")
    async def get_image(slot: str, user=Depends(get_current_user)):
        ref = ((user.get("profile") or {}).get("images") or {}).get(_slot(slot))
        if not ref:
            raise HTTPException(status_code=404, detail="No image")
        data, ct = get_object(ref["path"])
        return Response(content=data, media_type=ref.get("content_type") or ct, headers={"Cache-Control": "private, max-age=300"})

    @me.put("/signature-photo")
    async def set_signature_photo(body: SignaturePhotoIn, user=Depends(get_current_user)):
        """Opt-in: publish the headshot at an unguessable URL so email clients can show it in the signature."""
        _pro(user)
        p = user.get("profile") or {}
        if not body.enabled:
            await db.users.update_one({"_id": user["_id"]}, {"$unset": {"profile.signature_photo_token": ""}})
            return {"enabled": False, "token": None}
        if not (p.get("images") or {}).get("headshot"):
            raise HTTPException(status_code=400, detail="Upload a headshot under Report Cover Contact first")
        token = p.get("signature_photo_token") or secrets.token_urlsafe(24)
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"profile.signature_photo_token": token}})
        return {"enabled": True, "token": token}

    @r.get("/public/signature-photo/{token}")
    async def public_signature_photo(token: str):
        """Square 160px JPEG of the headshot; exists only while the professional keeps the switch on."""
        if not (20 <= len(token) <= 64):
            raise HTTPException(status_code=404, detail="Not found")
        u = await db.users.find_one({"profile.signature_photo_token": token}, {"profile.images.headshot": 1})
        ref = (((u or {}).get("profile") or {}).get("images") or {}).get("headshot")
        if not ref:
            raise HTTPException(status_code=404, detail="Not found")
        data, _ct = get_object(ref["path"])
        return Response(content=_square_jpeg(data), media_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})

    r.include_router(me)
    return r
