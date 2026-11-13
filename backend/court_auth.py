"""Court (judge / court staff) sign-in with a 6-digit emailed code, plus the admin-managed list of approved court email domains.
Court accounts only: professionals and parents keep password sign-in. A code request is honoured for (a) an existing court
account, (b) an email on the court_invites list, or (c) an email whose domain is on court_domains (new accounts are created
on first verification and auto-approved). Codes are stored hashed, expire after 10 minutes, allow 5 attempts, 3 requests / 10 min."""
import hashlib
import os
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, EmailStr
from pymongo import ReturnDocument

from auth import public_user, set_auth_cookies
from auth_utils import hash_password
from core import app_url, db, logger
from email_utils import EMAIL_FROM_NAME, send_email

CODE_TTL_MIN, MAX_ATTEMPTS, MAX_REQUESTS_PER_10_MIN = 10, 5, 3
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$")
PUBLIC_MAIL = {"gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com", "live.com", "icloud.com", "me.com", "aol.com", "protonmail.com", "proton.me", "msn.com", "comcast.net", "att.net", "sbcglobal.net"}
COURT_ROLES = ("Judge", "Associate judge", "Court coordinator", "Staff attorney / briefing attorney", "Other court staff")
DEFAULT_COURT_DOMAINS = {"bexar.org": "Bexar County, Texas — courts"}


async def seed_court_domains() -> None:
    """One-time seed of the approved court domains (runs at startup; an admin removal is never re-applied)."""
    for domain, note in DEFAULT_COURT_DOMAINS.items():
        if await db.court_domain_seeds.find_one({"domain": domain}):
            continue
        now = _now().isoformat()
        if not await db.court_domains.find_one({"domain": domain}):
            await db.court_domains.insert_one({"domain": domain, "note": note, "added_by": "system", "added_by_name": "SA CoParents Align", "added_at": now})
            logger.info("approved court domain seeded: %s", domain)
        await db.court_domain_seeds.insert_one({"domain": domain, "seeded_at": now})


class CodeRequestIn(BaseModel):
    email: EmailStr


class CodeVerifyIn(BaseModel):
    email: EmailStr
    code: str
    name: str = ""
    organization: str = ""
    pro_role: str = ""
    agreements_accepted: bool = False


class DomainIn(BaseModel):
    domain: str
    note: str = ""


def _now():
    return datetime.now(timezone.utc)


def _hash(email: str, code: str) -> str:
    return hashlib.sha256(f"{email}:{code}".encode()).hexdigest()


def _domain(email: str) -> str:
    return email.rsplit("@", 1)[-1].lower()


async def _eligibility(email: str) -> tuple[dict | None, dict | None, dict | None]:
    """(existing user, court invite, approved domain) — any one of them makes the email eligible."""
    user = await db.users.find_one({"email": email})
    invite = await db.court_invites.find_one({"email": email})
    parts = _domain(email).split(".")
    candidates = [".".join(parts[i:]) for i in range(len(parts) - 1)]  # courts.bexar.org matches bexar.org
    domain = await db.court_domains.find_one({"domain": {"$in": candidates}}) if candidates else None
    return user, invite, domain


def _code_email_html(code: str) -> str:
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
            "<p>Your one-time sign-in code for the SA CoParents Align Judicial Portal is:</p>"
            f'<p><strong style="font-size:28px;letter-spacing:6px">{escape(code)}</strong></p>'
            f"<p>It expires in {CODE_TTL_MIN} minutes and works once. Enter it on the sign-in page you have open; we will never ask for it by phone or email.</p>"
            "<p>If you did not request a code, you can ignore this message — nothing happens without it.</p>"
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}.</p></td></tr></table>')


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    @r.post("/auth/court/code/request")
    async def request_code(body: CodeRequestIn):
        email = body.email.lower()
        user, invite, domain = await _eligibility(email)
        if user and user.get("role") != "judge":
            raise HTTPException(status_code=403, detail="This email belongs to a professional or parent account. Sign in with your password instead.")
        if user and user.get("declined"):
            raise HTTPException(status_code=403, detail="This court account has been declined. Contact SA CoParents Align.")
        if not (user or invite or domain):
            raise HTTPException(status_code=403, detail="This email is not set up for court access. Ask SA CoParents Align to add your court's email domain or send you an invitation.")
        since = (_now() - timedelta(minutes=10)).isoformat()
        if await db.court_login_codes.count_documents({"email": email, "created_at": {"$gte": since}}) >= MAX_REQUESTS_PER_10_MIN:
            raise HTTPException(status_code=429, detail="Too many codes requested. Please wait a few minutes and try again.")
        code = f"{secrets.randbelow(1_000_000):06d}"
        await db.court_login_codes.update_many({"email": email, "used": False}, {"$set": {"used": True, "superseded": True}})
        await db.court_login_codes.insert_one({"id": str(uuid.uuid4()), "email": email, "code_hash": _hash(email, code), "attempts": 0, "used": False,
                                               "created_at": _now().isoformat(), "expires_at": (_now() + timedelta(minutes=CODE_TTL_MIN)).isoformat()})
        try:
            await send_email(to=email, subject=f"Your court sign-in code - {EMAIL_FROM_NAME}", html=_code_email_html(code), kind="court_login_code", to_role="Court")
        except Exception as exc:
            logger.warning("court code email failed: %s", exc)
            raise HTTPException(status_code=502, detail="We could not send the code email right now. Please try again.")
        return {"ok": True, "new_account": user is None, "court_name": (invite or {}).get("court_name") or (domain or {}).get("note") or "", "expires_in_minutes": CODE_TTL_MIN}

    @r.post("/auth/court/code/verify")
    async def verify_code(body: CodeVerifyIn, response: Response):
        email = body.email.lower()
        code = re.sub(r"\D", "", body.code)
        rec = await db.court_login_codes.find_one({"email": email, "used": False}, sort=[("created_at", -1)])
        if not rec or rec["expires_at"] < _now().isoformat():
            raise HTTPException(status_code=400, detail="That code has expired. Request a new one.")
        if rec["attempts"] >= MAX_ATTEMPTS:
            raise HTTPException(status_code=400, detail="Too many attempts. Request a new code.")
        if len(code) != 6 or not secrets.compare_digest(rec["code_hash"], _hash(email, code)):
            bumped = await db.court_login_codes.find_one_and_update({"id": rec["id"], "attempts": {"$lt": MAX_ATTEMPTS}}, {"$inc": {"attempts": 1}}, return_document=ReturnDocument.AFTER)
            left = MAX_ATTEMPTS - (bumped["attempts"] if bumped else MAX_ATTEMPTS)
            raise HTTPException(status_code=400, detail=f"That code is not right. {left} attempt{'s' if left != 1 else ''} left." if left > 0 else "That code is not right. Request a new code.")
        user, invite, domain = await _eligibility(email)
        if user and user.get("role") != "judge":
            raise HTTPException(status_code=403, detail="This email belongs to a professional or parent account. Sign in with your password instead.")
        if user and user.get("declined"):
            raise HTTPException(status_code=403, detail="This court account has been declined. Contact SA CoParents Align.")
        if not user:
            if not (invite or domain):
                raise HTTPException(status_code=403, detail="This email is no longer set up for court access.")
            if not body.name.strip():
                raise HTTPException(status_code=400, detail="Please enter your name to create your court account.")
            if not body.agreements_accepted:
                raise HTTPException(status_code=400, detail="Please accept the Judicial Portal terms to continue.")
        await db.court_login_codes.update_one({"id": rec["id"]}, {"$set": {"used": True, "used_at": _now().isoformat()}})  # consumed only once everything else is in order
        if not user:
            now = _now().isoformat()
            user = {"_id": str(uuid.uuid4()), "email": email, "name": body.name.strip()[:120], "role": "judge", "approved": True, "verification_level": "credentials_verified",
                    "password_hash": hash_password(secrets.token_urlsafe(32)), "auth_method": "email_code", "created_at": now, "agreements_accepted_at": now,
                    "profile": {"organization": (body.organization.strip() or (invite or {}).get("court_name") or (domain or {}).get("note") or "")[:160],
                                "pro_role": body.pro_role.strip()[:80] if body.pro_role.strip() in COURT_ROLES else "Judge", "phone": "", "city": "", "state": "TX", "zip": ""},
                    "approved_via": "court_invite" if invite else f"court_domain:{_domain(email)}", "invited_by": (invite or {}).get("invited_by")}
            await db.users.insert_one(user)
            if invite:
                await db.court_invites.update_one({"email": email}, {"$set": {"status": "registered", "registered_at": now}})
            from judge_alerts import send_judge_welcome
            await send_judge_welcome(user)
            try:
                await send_email(to=os.environ["ADMIN_EMAIL"], subject=f"New court account via approved domain - {EMAIL_FROM_NAME}", kind="admin_alert", to_role="Admin",
                                 html=('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif">'
                                       f"<p>A court account was created and auto-approved by email-code sign-in:</p><p><strong>{escape(user['name'])}</strong><br/>{escape(email)}<br/>{escape(user['profile']['organization'])}</p>"
                                       f'<p><a href="{app_url()}/dashboard" style="color:#5B2A86">Review court accounts</a></p></td></tr></table>'))
            except Exception as exc:
                logger.warning("admin notice for court account failed: %s", exc)
        else:
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"last_code_login_at": _now().isoformat()}})
        set_auth_cookies(response, user["_id"], email, int(user.get("session_version") or 0))
        return public_user(user)

    # ---------- admin: approved court domains ----------
    def _admin(user):
        if user.get("role") != "admin":
            raise HTTPException(status_code=403, detail="Admin only")

    @r.get("/admin/court-domains")
    async def list_domains(user=Depends(get_current_user)):
        _admin(user)
        return await db.court_domains.find({}, {"_id": 0}).sort("domain", 1).to_list(200)

    @r.post("/admin/court-domains")
    async def add_domain(body: DomainIn, user=Depends(get_current_user)):
        _admin(user)
        domain = body.domain.strip().lower().lstrip("@")
        if "@" in domain:
            domain = domain.rsplit("@", 1)[-1]
        if not DOMAIN_RE.match(domain):
            raise HTTPException(status_code=400, detail="Enter a domain such as bexar.org")
        if domain in PUBLIC_MAIL:
            raise HTTPException(status_code=400, detail="Public email providers cannot be approved court domains")
        doc = {"domain": domain, "note": body.note.strip()[:160], "added_by": user["_id"], "added_by_name": user.get("name", ""), "added_at": _now().isoformat()}
        await db.court_domains.update_one({"domain": domain}, {"$set": doc}, upsert=True)
        return {k: v for k, v in doc.items() if k != "added_by"}

    @r.delete("/admin/court-domains/{domain}")
    async def remove_domain(domain: str, user=Depends(get_current_user)):
        _admin(user)
        res = await db.court_domains.delete_one({"domain": domain.strip().lower()})
        if not res.deleted_count:
            raise HTTPException(status_code=404, detail="Domain not found")
        return {"ok": True}

    return r
