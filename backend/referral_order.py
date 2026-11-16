"""Digital Order of Referral to SA CoParents Align — Bexar County family district courts only.

draft (judge or court staff fill it in) -> signed (judge only; immutable, SHA-256 hashed) -> filed (staff record the clerk's filing,
optionally upload the file-stamped PDF). A signed order is never edited: void it and start a new one.

Integration with this app: court accounts are role "judge"; the account's title (profile.pro_role) "Judge" marks the signer, other
court titles are staff. The judge picks their Bexar district in the Judicial Portal (profile.judicial_district). Signing opens the case
through the existing referral flow (court_referrals + joint_reports + parent invitations) so the professional can send the links."""
import hashlib
import html
import re
import secrets
from datetime import date, datetime, timedelta, timezone
from html import escape
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, Field

from core import PRO_ROLES, app_url, db, logger
from referral_order_template import TEMPLATE_VERSION, render_order_html

CENTRAL = ZoneInfo("America/Chicago")
# The 14 Bexar County civil district courts that hear family cases.
BEXAR_FAMILY_DISTRICTS = ["37th", "45th", "57th", "73rd", "131st", "150th", "166th", "224th", "225th", "285th", "288th", "407th", "408th", "438th"]
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _central_display(dt: datetime) -> str:
    local = dt.astimezone(CENTRAL)
    return f"{local.strftime('%B')} {local.day}, {local.year} at {local.strftime('%I:%M %p').lstrip('0')} CT"


def _norm_district(value: str | None) -> str:
    v = (value or "").strip().lower().replace("judicial district", "").replace("district", "").strip()
    return re.sub(r"\s+", "", v)


def is_bexar_district(value: str | None) -> bool:
    return _norm_district(value) in {d.lower() for d in BEXAR_FAMILY_DISTRICTS}


def user_district(user: dict) -> str:
    return (user.get("profile") or {}).get("judicial_district") or ""


def is_judge_title(user: dict) -> bool:
    """The signer: a court account whose title is Judge (admins may sign for testing). Coordinators, clerks and staff attorneys are staff."""
    return user.get("role") == "admin" or (user.get("role") == "judge" and "judge" in ((user.get("profile") or {}).get("pro_role") or "").lower())


class OrderFields(BaseModel):
    cause_number: str = ""
    child_names: str = ""
    minor_child_label: str = Field("child", pattern="^(child|children)$")
    judicial_district: str = ""
    appointed_professional: str = ""        # name & credentials as printed on the order
    professional_id: str | None = None      # the professional's Align account
    referral_date: str | None = None        # yyyy-mm-dd
    completion_deadline: str | None = None
    invite_days: str = ""                   # §1 invitation link within N days of the order
    register_days: str = ""                 # §1 register within N days of the link
    assess_coparenting: bool = False
    assess_foundation: bool = False
    assess_agreement: bool = False
    assess_legal_report: bool = False       # §2 court orders the Professional Legal Report (Legal Lens Review)
    fv_alleged: bool = False
    fv_no_evidence: bool = False
    fv_not_determined: bool = False
    protective_order: bool = False
    po_cause_number: str = ""
    po_expires: str | None = None           # yyyy-mm-dd
    report_days: str = ""                   # §7 report within N days after the deadline
    incomplete_days: str = ""               # §7 incomplete-participation report within N days
    cost_option: str | None = Field(None, pattern="^(equal|alternative)$")
    petitioner_percent: str | None = None
    respondent_percent: str | None = None
    cost_waiver: bool = False
    waiver_party: str = ""
    waiver_terms: str = ""
    retainer: bool = False
    retainer_amount: str = ""
    retainer_days: str = ""
    pay_deadline: bool = False
    invoice_days: str = ""
    addl_expenses: bool = False
    judge_name: str = ""
    petitioner_name: str = ""
    petitioner_tbn: str = ""
    respondent_name: str = ""
    respondent_tbn: str = ""
    # Not printed on the order: where the professional sends the private links once the order is signed.
    parent_a_name: str = ""
    parent_a_email: str = ""
    parent_b_name: str = ""
    parent_b_email: str = ""


class CreateOrder(BaseModel):
    case_id: str | None = None


class SignOrder(BaseModel):
    typed_name: str = Field(min_length=3, max_length=120)
    attest: bool


class VoidOrder(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class DistrictIn(BaseModel):
    judicial_district: str = ""


def validate_for_signing(f: dict, linked_case: bool) -> tuple[list[str], list[str]]:
    """(errors, warnings). Errors block signing."""
    errors, warnings = [], []
    if not (f.get("cause_number") or "").strip():
        errors.append("Cause number is required.")
    if not (f.get("child_names") or "").strip():
        errors.append("Child's name(s) are required.")
    if not is_bexar_district(f.get("judicial_district")):
        errors.append("Judicial district must be one of the Bexar County family courts: " + ", ".join(BEXAR_FAMILY_DISTRICTS) + ".")
    if not (f.get("appointed_professional") or "").strip():
        errors.append("Appointed SA CoParents Align professional is required.")
    if not f.get("professional_id"):
        errors.append("Choose the appointed professional from the roster so they can be notified.")
    rd, cd = f.get("referral_date"), f.get("completion_deadline")
    if not rd:
        errors.append("Referral date is required.")
    if not cd:
        errors.append("Completion deadline is required.")
    if rd and cd and cd < rd:
        errors.append("Completion deadline must be on or after the referral date.")
    for key, label in (("invite_days", "Section 1: days for the professional to send the invitation links"), ("register_days", "Section 1: days for each parent to register"),
                       ("report_days", "Section 7: days after the deadline for the report"), ("incomplete_days", "Section 7: days for the Report of Incomplete Participation")):
        if not str(f.get(key) or "").strip().isdigit() or int(f[key]) < 1:
            errors.append(f"{label} — enter a whole number of days.")
    if not (f.get("assess_coparenting") or f.get("assess_foundation") or f.get("assess_agreement")):
        errors.append("Select at least one assessment or document in Section 2.")
    if f.get("assess_agreement") and not f.get("assess_foundation"):
        errors.append("Section 5A requires Foundation Statements before a Co-Parenting Agreement. Select Foundation Statement too.")
    if f.get("protective_order") and not (f.get("po_cause_number") or "").strip():
        errors.append("Section 3: enter the protective order's cause number.")
    opt = f.get("cost_option")
    if opt not in ("equal", "alternative"):
        errors.append("Choose a cost allocation (A or B) in Section 8.")
    if opt == "alternative":
        try:
            m, d = float(f.get("petitioner_percent") or "x"), float(f.get("respondent_percent") or "x")
            if m < 0 or d < 0 or abs(m + d - 100) > 0.001:
                errors.append("Alternative cost percentages must add up to 100%.")
        except ValueError:
            errors.append("Enter both cost percentages for the alternative allocation.")
    if f.get("cost_waiver") and not ((f.get("waiver_party") or "").strip() and (f.get("waiver_terms") or "").strip()):
        errors.append("Section 8C: name the party and the reduction or waiver terms.")
    if f.get("retainer") and not ((f.get("retainer_amount") or "").strip() and str(f.get("retainer_days") or "").strip().isdigit()):
        errors.append("Section 8D: enter the retainer amount and the number of days to pay it.")
    if f.get("pay_deadline") and not str(f.get("invoice_days") or "").strip().isdigit():
        errors.append("Section 8D: enter the number of days to pay each invoice.")
    if not linked_case:
        a, b = (f.get("parent_a_email") or "").strip().lower(), (f.get("parent_b_email") or "").strip().lower()
        if not ((f.get("parent_a_name") or "").strip() and (f.get("parent_b_name") or "").strip() and EMAIL_RE.match(a) and EMAIL_RE.match(b)):
            errors.append("Add both parents' names and email addresses (not printed on the order) so the professional can send their private links.")
        elif a == b:
            errors.append("Each parent needs their own email address.")
    if not (f.get("fv_alleged") or f.get("fv_no_evidence") or f.get("fv_not_determined") or f.get("protective_order")):
        warnings.append("No family violence / IPV selection is checked in Section 3.")
    if (f.get("fv_alleged") or f.get("protective_order")) and f.get("assess_agreement"):
        warnings.append("Family violence is alleged or a protective order is in effect, and a Co-Parenting Agreement is selected. Section 5A already limits it to where safe and appropriate.")
    return errors, warnings


def proposed_order_html(share_url: str = "") -> str:
    """The blank proposed order: no case data, safe to share publicly."""
    html_doc = render_order_html(OrderFields().model_dump())
    banner = ('<div style="text-align:center;font:bold 11pt Arial;border:1.5px solid #000;padding:6px;margin-bottom:12px">PROPOSED ORDER — Bexar County Family District Courts '
              f"({', '.join(BEXAR_FAMILY_DISTRICTS)})</div>")
    html_doc = html_doc.replace('<main class="paper">', '<main class="paper">' + banner, 1)
    if share_url:
        title, desc = "Proposed Order of Referral to SA CoParents Align — Bexar County", "A child-focused, court-ordered path: each parent completes private assessments, a neutral professional reviews them, and the Court decides."
        og = (f'<meta property="og:type" content="article"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">'
              f'<meta property="og:url" content="{share_url}"><meta property="og:image" content="{app_url()}/align-hero-ai.jpg"><meta name="description" content="{desc}">')
        html_doc = html_doc.replace("</head>", og + "</head>", 1)
    return html_doc


def _banner(html_doc: str, text: str) -> str:
    return html_doc.replace('<main class="paper">', f'<main class="paper"><div style="text-align:center;font:bold 12pt Arial;color:#B42318;border:2px solid #B42318;padding:6px;margin-bottom:12px">{html.escape(text)}</div>', 1)


def _draft_banner(html_doc: str) -> str:
    return _banner(html_doc, "DRAFT — NOT SIGNED")


def _initials(names: str) -> str:
    first = re.split(r"[,&/]| and ", names or "")[0].strip()
    return "".join(p[0].upper() + "." for p in first.split() if p[:1].isalpha())[:10]


def _public(order: dict) -> dict:
    return {k: v for k, v in order.items() if k != "signed_html"}


def _legal_report_due(f: dict) -> str | None:
    """Completion deadline + Section 7 report days (yyyy-mm-dd), when the Professional Legal Report is ordered."""
    if not (f.get("assess_legal_report") and f.get("completion_deadline") and str(f.get("report_days") or "").isdigit()):
        return None
    try:
        return (date.fromisoformat(f["completion_deadline"]) + timedelta(days=int(f["report_days"]))).isoformat()
    except ValueError:
        return None


def order_pdf(order: dict) -> tuple[bytes, str]:
    """(pdf bytes, filename). Signed/filed/void orders print the fingerprint of the hashed document of record in the footer."""
    from referral_order_pdf import build_order_pdf
    f = order["fields"]
    head = f"Order of Referral to SA CoParents Align · Cause No. {f.get('cause_number') or '—'} · {f.get('judicial_district') or ''} Judicial District, Bexar County"
    if order["status"] == "draft":
        pdf = build_order_pdf(render_order_html(f), footer_lines=[head, f"Document ID {order['id']} · DRAFT — not signed. The SHA-256 fingerprint is recorded when the judge signs."], watermark="DRAFT")
        return pdf, f"Order of Referral {f.get('cause_number') or order['id']} - DRAFT.pdf"
    sig = order["signature"]
    lines = [head, f"Document ID {order['id']} · Electronically signed by {sig['name']}, {sig['signed_at_display']} · Template {order['template_version']}", f"SHA-256 fingerprint of the signed document of record: {order['sha256']}"]
    if order.get("filed_date"):
        lines[1] += f" · Filed with the District Clerk {order['filed_date']}"
    if order["status"] == "void":
        lines.insert(0, f"VOID — this order was voided on {(order.get('voided_at') or '')[:10]} and is no longer in effect")
        return build_order_pdf(order["signed_html"], footer_lines=lines, watermark="VOID", watermark_rgb=(246, 214, 210)), f"Order of Referral {f.get('cause_number')} - VOID.pdf"
    return build_order_pdf(order["signed_html"], footer_lines=lines), f"Order of Referral {f.get('cause_number')} - signed.pdf"


async def _after_signed(order: dict, user: dict) -> dict:
    """Open (or attach to) the case so the appointed professional can send the parents their links, then notify the professional."""
    from court_workflow import ReferralIn, _court_event, _new_referral, _open_case_for_referral
    from email_utils import EMAIL_FROM_NAME, send_email
    f = order["fields"]
    stamp = {"order_id": order["id"], "sha256": order["sha256"], "signed_at": order["signature"]["signed_at"], "signed_by": order["signature"]["name"], "template_version": order["template_version"]}
    legal = {"legal_report_ordered": bool(f.get("assess_legal_report")), "legal_report_due": _legal_report_due(f)}
    pro = await db.users.find_one({"_id": f.get("professional_id"), "approved": True, "role": {"$in": list(PRO_ROLES)}}, {"name": 1, "email": 1, "profile": 1})
    if not pro:
        raise RuntimeError("appointed professional not found or not approved")
    ref = await db.court_referrals.find_one({"id": order.get("case_id")}, {"_id": 0}) if order.get("case_id") else None
    if ref is None:
        reports = [k for k, on in (("co_parenting", f.get("assess_coparenting")), ("foundation", f.get("assess_foundation")), ("agreement", f.get("assess_agreement"))) if on]
        body = ReferralIn(professional_id=pro["_id"], cause_number=f["cause_number"], court_name=f"{f['judicial_district']} Judicial District Court, Bexar County", child_initials=_initials(f.get("child_names", "")),
                          parent_a_name=f["parent_a_name"], parent_a_email=f["parent_a_email"], parent_b_name=f["parent_b_name"], parent_b_email=f["parent_b_email"],
                          parent_a_text_mode="none", parent_b_text_mode="none", requested_reports=reports, hearing_date="", protective_order=bool(f.get("protective_order")),
                          note=f"Digital Order of Referral signed {order['signature']['signed_at_display']}. Completion deadline {f.get('completion_deadline')}.")
        ref = _new_referral(body, user, pro)
        case, _invites = await _open_case_for_referral(db, ref, pro)
        ref["case_id"] = case["id"]
        ref.update({"referral_order": stamp, "family_violence_alleged": bool(f.get("fv_alleged")), "completion_deadline": f.get("completion_deadline"), **legal})
        await db.court_referrals.insert_one(dict(ref))
        await db.referral_orders.update_one({"id": order["id"]}, {"$set": {"case_id": ref["id"], "joint_report_id": case["id"]}})
        created = True
    else:
        upd = {"referral_order": stamp, "family_violence_alleged": bool(f.get("fv_alleged")) or bool(ref.get("family_violence_alleged")), "completion_deadline": f.get("completion_deadline"), **legal}
        if f.get("protective_order"):
            upd["protective_order"] = True
            if ref.get("case_id"):
                await db.joint_reports.update_one({"id": ref["case_id"]}, {"$set": {"protective_order": True}})
        await db.court_referrals.update_one({"id": ref["id"]}, {"$set": upd})
        created = False
    await _court_event(db, ref.get("case_id"), f"Order of Referral signed electronically by {order['signature']['name']} (Document {order['id']}, SHA-256 {order['sha256'][:12]}…)", user)
    link = f"{app_url()}/orders?case={ref.get('case_id') or ''}&order={ref['id']}"
    html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"<p>Hi {escape(pro.get('name', ''))},</p>"
            f"<p>{escape(order['signature']['name'])} ({escape(f['judicial_district'])} Judicial District Court, Bexar County) has signed a digital <strong>Order of Referral to SA CoParents Align</strong> "
            f"appointing you for <strong>Cause No. {escape(f['cause_number'])}</strong>{' and the case has been opened in your Court Orders' if created else ' on your existing order'}. "
            f"Completion deadline: <strong>{escape(f.get('completion_deadline') or '')}</strong>.</p>"
            + (f"<p>The Court has ordered a <strong>Professional Legal Report</strong> (Legal Lens Review) under Sections 2 and 7 — due <strong>{escape(legal['legal_report_due'] or '')}</strong> ({escape(str(f.get('report_days') or ''))} days after the completion deadline), with your verification under Section 6C.</p>" if legal["legal_report_ordered"] else "")
            + "<p>Under Section 1 of the order, please accept the order and send both parents their private links from your Court Orders page. The signed order (with its SHA-256 fingerprint) is attached to the order there.</p>"
            f'<p><a href="{link}" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:12px 22px;text-decoration:none;border-radius:6px;font-weight:bold">Open the order</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. The parents\' names and emails are shown only inside your portal.</p></td></tr></table>')
    try:
        await send_email(to=pro["email"], case_id=ref["id"], kind="court_referral", to_role="Professional", subject=f"Signed Order of Referral - Cause No. {f['cause_number']} - {EMAIL_FROM_NAME}", html=html)
    except Exception as exc:
        logger.warning("order-of-referral professional email failed for %s: %s", order["id"], exc)
    return ref


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()
    base = "/court-dashboard/referral-orders"  # not /court/... — that prefix is the public Court Packet token route

    async def bexar_court_user(user=Depends(get_current_user)) -> dict:
        if user.get("role") not in ("judge", "admin"):
            raise HTTPException(status_code=403, detail="Court accounts only")
        if user.get("role") != "admin" and not is_bexar_district(user_district(user)):
            raise HTTPException(status_code=403, detail="The digital Order of Referral is available to Bexar County family district courts only. Choose your court in the Judicial Portal first.")
        return user

    async def audit(order_id: str, user: dict, action: str, request: Request | None = None, detail=None) -> None:
        await db.referral_order_audit.insert_one({"order_id": order_id, "at": _now().isoformat(), "action": action, "user_id": user["_id"], "user_email": user.get("email"), "user_name": user.get("name", ""),
                                                  "role": user.get("role"), "title": (user.get("profile") or {}).get("pro_role", ""), "ip": request.client.host if request and request.client else None,
                                                  "user_agent": (request.headers.get("user-agent") or "")[:200] if request else None, "detail": detail})

    async def load(order_id: str, user: dict, *, for_write: bool = False) -> dict:
        order = await db.referral_orders.find_one({"id": order_id}, {"_id": 0})
        # another court's order is not visible at all (404, not 403)
        if not order or (user.get("role") != "admin" and _norm_district(order["fields"].get("judicial_district")) != _norm_district(user_district(user))):
            raise HTTPException(status_code=404, detail="Order not found")
        if for_write and order["status"] != "draft":
            raise HTTPException(status_code=409, detail="Signed orders cannot be edited. Void it and start a new order.")
        return order

    # ---- the judge picks their Bexar district (or clears it)
    @r.put("/court-dashboard/judicial-district")
    async def set_district(body: DistrictIn, user=Depends(get_current_user)):
        if user.get("role") != "judge":
            raise HTTPException(status_code=403, detail="Court accounts only")
        value = next((d for d in BEXAR_FAMILY_DISTRICTS if _norm_district(d) == _norm_district(body.judicial_district)), "")
        if body.judicial_district.strip() and not value:
            raise HTTPException(status_code=400, detail="Choose one of the Bexar County family district courts")
        await db.users.update_one({"_id": user["_id"]}, {"$set": {"profile.judicial_district": value, "profile.county": "Bexar" if value else ""}})
        return {"ok": True, "judicial_district": value, "districts": BEXAR_FAMILY_DISTRICTS}

    @r.get(f"{base}/meta")
    async def meta(user=Depends(bexar_court_user)):
        pros = [{"id": d["_id"], "name": d.get("name", ""), "pro_role": (d.get("profile") or {}).get("pro_role", "")}
                async for d in db.users.find({"role": {"$in": list(PRO_ROLES)}, "approved": True}, {"name": 1, "profile.pro_role": 1}).sort("name", 1)]
        return {"districts": BEXAR_FAMILY_DISTRICTS, "template_version": TEMPLATE_VERSION, "professionals": pros, "my_district": user_district(user) or ("" if user.get("role") == "admin" else ""), "can_sign": is_judge_title(user)}

    # ---- blank proposed order for any signed-in user
    @r.get(f"{base}/proposed", response_class=HTMLResponse)
    async def proposed_order(user=Depends(get_current_user)):
        return HTMLResponse(proposed_order_html())

    @r.get(f"{base}/proposed.pdf")
    async def proposed_order_pdf(user=Depends(get_current_user)):
        from referral_order_pdf import build_order_pdf
        pdf = build_order_pdf(proposed_order_html(), footer_lines=["Proposed Order of Referral to SA CoParents Align · Bexar County family district courts · sacoparentsalign.com"])
        return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": 'inline; filename="Proposed Order of Referral - SA CoParents Align.pdf"'})

    # ---- public, no-login copy of the BLANK order for LinkedIn. Never filled-in or signed orders.
    @r.get("/public/proposed-order", response_class=HTMLResponse)
    async def public_proposed_order():
        return HTMLResponse(proposed_order_html(share_url=f"{app_url()}/api/public/proposed-order"), headers={"Cache-Control": "public, max-age=3600"})

    @r.post(base)
    async def create(body: CreateOrder, request: Request, user=Depends(bexar_court_user)):
        fields = OrderFields(judicial_district=user_district(user), referral_date=datetime.now(CENTRAL).date().isoformat(), judge_name=user.get("name", "") if is_judge_title(user) and user.get("role") == "judge" else "").model_dump()
        linked = None
        if body.case_id:
            q = {"id": body.case_id} if user.get("role") == "admin" else {"id": body.case_id, "judge_id": user["_id"]}
            ref = await db.court_referrals.find_one(q, {"_id": 0})
            if not ref:
                raise HTTPException(status_code=404, detail="Case not found")
            if await db.referral_orders.find_one({"case_id": ref["id"], "status": {"$in": ["draft", "signed", "filed"]}}, {"_id": 0, "id": 1}):
                raise HTTPException(status_code=409, detail="This case already has an Order of Referral in progress or signed")
            reports = ref.get("requested_reports") or []
            fields.update({"cause_number": ref.get("cause_number", ""), "professional_id": ref.get("professional_id"), "appointed_professional": ref.get("professional_name", ""),
                           "assess_coparenting": "co_parenting" in reports, "assess_foundation": "foundation" in reports or "agreement" in reports, "assess_agreement": "agreement" in reports,
                           "fv_alleged": bool(ref.get("family_violence_alleged")) or "family_violence" in reports, "completion_deadline": ref.get("completion_deadline"),
                           "protective_order": bool(ref.get("protective_order")), "assess_legal_report": bool(reports),
                           "parent_a_name": ref.get("parent_a_name", ""), "parent_a_email": ref.get("parent_a_email", ""), "parent_b_name": ref.get("parent_b_name", ""), "parent_b_email": ref.get("parent_b_email", "")})
            linked = ref["id"]
        order = {"id": secrets.token_hex(12), "status": "draft", "case_id": linked, "county": "Bexar", "fields": fields, "template_version": TEMPLATE_VERSION,
                 "created_by": user["_id"], "created_by_name": user.get("name", ""), "created_at": _now().isoformat(), "updated_at": _now().isoformat()}
        await db.referral_orders.insert_one(dict(order))
        await audit(order["id"], user, "created", request, {"case_id": linked})
        return _public(order)

    @r.get(base)
    async def list_orders(user=Depends(bexar_court_user)):
        q = {} if user.get("role") == "admin" else {"fields.judicial_district": user_district(user)}
        rows = await db.referral_orders.find(q, {"_id": 0, "signed_html": 0}).sort("updated_at", -1).to_list(300)
        return {"orders": rows, "can_sign": is_judge_title(user), "my_district": user_district(user)}

    @r.get(base + "/{order_id}")
    async def get_order(order_id: str, user=Depends(bexar_court_user)):
        order = await load(order_id, user)
        errors, warnings = validate_for_signing(order["fields"], bool(order.get("case_id")))
        return {**_public(order), "errors": errors, "warnings": warnings, "can_sign": is_judge_title(user)}

    @r.put(base + "/{order_id}")
    async def update(order_id: str, fields: OrderFields, user=Depends(bexar_court_user)):
        order = await load(order_id, user, for_write=True)
        f = fields.model_dump()
        if f["judicial_district"] and not is_bexar_district(f["judicial_district"]):
            raise HTTPException(status_code=400, detail="Only Bexar County family district courts can use this order")
        if user.get("role") != "admin":
            f["judicial_district"] = user_district(user)  # the order always belongs to the signer's own court
        if f["cost_option"] != "alternative":
            f["petitioner_percent"] = f["respondent_percent"] = None
        if not f["protective_order"]:
            f["po_cause_number"], f["po_expires"] = "", None
        if not f["cost_waiver"]:
            f["waiver_party"] = f["waiver_terms"] = ""
        if not f["retainer"]:
            f["retainer_amount"] = f["retainer_days"] = ""
        if not f["pay_deadline"]:
            f["invoice_days"] = ""
        if f.get("professional_id"):
            pro = await db.users.find_one({"_id": f["professional_id"], "approved": True, "role": {"$in": list(PRO_ROLES)}}, {"name": 1})
            if not pro:
                raise HTTPException(status_code=400, detail="Choose an approved professional from the roster")
            f["appointed_professional"] = f["appointed_professional"].strip() or pro.get("name", "")
        for k in ("parent_a_email", "parent_b_email"):
            f[k] = (f[k] or "").strip().lower()
        await db.referral_orders.update_one({"id": order_id}, {"$set": {"fields": f, "updated_at": _now().isoformat()}})
        errors, warnings = validate_for_signing(f, bool(order.get("case_id")))
        return {"ok": True, "errors": errors, "warnings": warnings}

    @r.post(base + "/{order_id}/sign")
    async def sign(order_id: str, body: SignOrder, request: Request, user=Depends(bexar_court_user)):
        if not is_judge_title(user):
            raise HTTPException(status_code=403, detail="Only the judge can sign the order")
        if not body.attest:
            raise HTTPException(status_code=400, detail="Confirm the signature statement to sign")
        order = await load(order_id, user, for_write=True)
        f = dict(order["fields"])
        errors, _ = validate_for_signing(f, bool(order.get("case_id")))
        if errors:
            raise HTTPException(status_code=400, detail=" ".join(errors))
        signed_at = _now()
        f["signed_date"] = signed_at.astimezone(CENTRAL).date().isoformat()
        f["judge_name"] = f.get("judge_name") or body.typed_name.strip()
        signature = {"name": body.typed_name.strip(), "signed_at_display": _central_display(signed_at)}
        html_doc = render_order_html(f, signature=signature, document_id=order_id)   # rendered on the server: the document of record
        digest = hashlib.sha256(html_doc.encode("utf-8")).hexdigest()
        full_sig = {**signature, "user_id": user["_id"], "email": user.get("email"), "signed_at": signed_at.isoformat(), "ip": request.client.host if request.client else None}
        res = await db.referral_orders.update_one({"id": order_id, "status": "draft"}, {"$set": {"status": "signed", "fields": f, "signed_html": html_doc, "sha256": digest, "signature": full_sig, "updated_at": signed_at.isoformat()}})
        if res.modified_count != 1:
            raise HTTPException(status_code=409, detail="Order was already signed")
        await audit(order_id, user, "signed", request, {"sha256": digest, "template": TEMPLATE_VERSION})
        order = await db.referral_orders.find_one({"id": order_id}, {"_id": 0, "signed_html": 0})
        try:
            ref = await _after_signed(order, user)
            order["case_id"] = ref["id"]
        except Exception as exc:  # the signature stands; the failure is logged for follow-up
            logger.exception("order-of-referral post-sign flow failed for %s: %s", order_id, exc)
            await db.referral_orders.update_one({"id": order_id}, {"$set": {"notify_failed": True}})
            order["notify_failed"] = True
        return {**order, "can_sign": True}

    async def _can_view_document(order: dict, user: dict) -> bool:
        role = user.get("role")
        if role == "admin":
            return True
        if role == "judge":
            return _norm_district(order["fields"].get("judicial_district")) == _norm_district(user_district(user))
        if role in PRO_ROLES and order["status"] != "draft":
            if order["fields"].get("professional_id") == user["_id"]:
                return True
            return bool(order.get("case_id")) and await db.court_referrals.find_one({"id": order["case_id"], "professional_id": user["_id"]}, {"_id": 1}) is not None
        return False

    # The order preview is framed by the portal page itself: allow same-origin framing for this document only (everything else stays DENY).
    _FRAME_OK = {"X-Frame-Options": "SAMEORIGIN", "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'self'; script-src 'self' 'unsafe-inline' https://assets.emergent.sh"}

    @r.get(base + "/{order_id}/document", response_class=HTMLResponse)
    async def document(order_id: str, download: int = 0, user=Depends(get_current_user)):
        order = await db.referral_orders.find_one({"id": order_id}, {"_id": 0})
        if not order or not await _can_view_document(order, user):
            raise HTTPException(status_code=404, detail="Order not found")
        if order["status"] == "draft":
            return HTMLResponse(_draft_banner(render_order_html(order["fields"])), headers=_FRAME_OK)
        if download:  # the exact bytes that were hashed, as a file (viewers/proxies may decorate inline HTML)
            return Response(content=order["signed_html"].encode("utf-8"), media_type="application/octet-stream",
                            headers={"Content-Disposition": f'attachment; filename="Order of Referral {order_id} - signed.html"', "X-Document-SHA256": order["sha256"]})
        shown = order["signed_html"]
        if order["status"] == "void":  # the hashed original is untouched (?download=1); the on-screen copy is clearly marked
            shown = _banner(shown, f"VOID — this order was voided on {(order.get('voided_at') or '')[:10]} and is no longer in effect")
        return HTMLResponse(shown, headers={**_FRAME_OK, "X-Document-SHA256": order["sha256"]})

    @r.get(base + "/{order_id}/document.pdf")
    async def document_pdf(order_id: str, user=Depends(get_current_user)):
        order = await db.referral_orders.find_one({"id": order_id}, {"_id": 0})
        if not order or not await _can_view_document(order, user):
            raise HTTPException(status_code=404, detail="Order not found")
        pdf, filename = order_pdf(order)
        headers = {"Content-Disposition": f'inline; filename="{filename}"'}
        if order.get("sha256"):
            headers["X-Document-SHA256"] = order["sha256"]
        return Response(content=pdf, media_type="application/pdf", headers=headers)

    @r.get(base + "/{order_id}/filed-copy")
    async def filed_copy(order_id: str, user=Depends(get_current_user)):
        order = await db.referral_orders.find_one({"id": order_id}, {"_id": 0, "signed_html": 0})
        if not order or not await _can_view_document(order, user) or not order.get("filed_copy"):
            raise HTTPException(status_code=404, detail="Order not found")
        from object_storage import get_object
        data, ctype = await get_object(order["filed_copy"]["storage_path"])
        return Response(content=data, media_type=ctype or "application/pdf", headers={"Content-Disposition": f'inline; filename="Order of Referral {order_id} - file-stamped.pdf"'})

    @r.post(base + "/{order_id}/filed")
    async def mark_filed(order_id: str, request: Request, filed_date: str = Form(...), file: UploadFile | None = File(None), user=Depends(bexar_court_user)):
        order = await load(order_id, user)
        if order["status"] not in ("signed", "filed"):
            raise HTTPException(status_code=409, detail="Only a signed order can be marked filed")
        try:
            datetime.strptime(filed_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Enter the filing date")
        update = {"status": "filed", "filed_date": filed_date, "filed_recorded_by": user["_id"], "updated_at": _now().isoformat()}
        if file is not None:
            data = await file.read(MAX_UPLOAD_BYTES + 1)
            if len(data) > MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="File is larger than 15 MB")
            if not data.startswith(b"%PDF"):
                raise HTTPException(status_code=400, detail="Upload the file-stamped order as a PDF")
            from object_storage import put_object
            stored = await put_object(f"referral-orders/{order_id}/filed-{secrets.token_hex(4)}.pdf", data, "application/pdf")
            update["filed_copy"] = {"storage_path": stored["path"], "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "uploaded_by": user["_id"], "uploaded_at": _now().isoformat(), "filename": (file.filename or "filed.pdf")[:120]}
        await db.referral_orders.update_one({"id": order_id}, {"$set": update})
        if order.get("case_id"):
            from court_workflow import _court_event
            ref = await db.court_referrals.find_one({"id": order["case_id"]}, {"_id": 0, "case_id": 1})
            await db.court_referrals.update_one({"id": order["case_id"]}, {"$set": {"referral_order.filed_date": filed_date, "referral_order.filed_copy": bool(file is not None or order.get("filed_copy"))}})
            await _court_event(db, (ref or {}).get("case_id"), f"Order of Referral filed with the District Clerk on {filed_date}" + (" (file-stamped copy uploaded)" if file is not None else ""), user)
        await audit(order_id, user, "filed", request, {"filed_date": filed_date, "upload": file is not None})
        return {"ok": True}

    @r.post(base + "/{order_id}/void")
    async def void(order_id: str, body: VoidOrder, request: Request, user=Depends(bexar_court_user)):
        if not is_judge_title(user):
            raise HTTPException(status_code=403, detail="Only the judge can void an order")
        order = await load(order_id, user)
        if order["status"] == "void":
            raise HTTPException(status_code=409, detail="Already void")
        await db.referral_orders.update_one({"id": order_id}, {"$set": {"status": "void", "void_reason": body.reason.strip(), "voided_at": _now().isoformat(), "voided_by": user["_id"], "updated_at": _now().isoformat()}})
        if order.get("case_id"):
            from court_workflow import _court_event
            ref = await db.court_referrals.find_one({"id": order["case_id"]}, {"_id": 0, "case_id": 1})
            await db.court_referrals.update_one({"id": order["case_id"]}, {"$set": {"referral_order.voided_at": _now().isoformat(), "referral_order.void_reason": body.reason.strip()}})
            await _court_event(db, (ref or {}).get("case_id"), f"Order of Referral (Document {order_id}) voided by the judge: {body.reason.strip()[:200]}", user)
        await audit(order_id, user, "voided", request, {"reason": body.reason.strip()})
        return {"ok": True}

    @r.get(base + "/{order_id}/audit")
    async def audit_log(order_id: str, user=Depends(bexar_court_user)):
        await load(order_id, user)
        rows = await db.referral_order_audit.find({"order_id": order_id}, {"_id": 0}).sort("at", 1).to_list(500)
        return {"events": rows}

    return r
