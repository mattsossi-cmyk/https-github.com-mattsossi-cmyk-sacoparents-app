"""Court order attachments, judge's instructions, the professional's filed report and the order timeline.

- The judge attaches the signed court-order PDF (chunked upload → private object storage) and edits the instructions to the professional.
- The assigned professional can read both from the moment the order arrives (before accepting). The referring judge can too. Nobody else.
- The professional uploads the final report PDF and files it with the court: the judge gets an in-portal notification, the order moves to Orders Processed.
- One timeline per order: referral → acceptance → links → parents joined → notices signed → assessments → messages → filing.
"""
import hashlib
import logging
import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from pydantic import BaseModel

from core import PRO_ROLES, db
from court_workflow import PROTECTIVE_ORDER_BLOCK, _court_event, _load_judge_referral, file_public

logger = logging.getLogger("court_order_files")
CHUNK_MAX, FILE_MAX = 1_100_000, 15_000_000
STORAGE_DOWN = "File storage is temporarily unavailable — please try again in a moment"


class InstructionsIn(BaseModel):
    note: str = ""


class FileIn(BaseModel):
    note: str = ""
    no_parent_participation: bool = False  # explicit confirmation when filing before any parent has joined


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _require_judge(user: dict) -> None:
    if user.get("role") != "judge":
        raise HTTPException(status_code=403, detail="Court users only")


async def _pro_referral(ref_id: str, user: dict) -> dict:
    if user.get("role") not in PRO_ROLES:
        raise HTTPException(status_code=403, detail="Professionals only")
    ref = await db.court_referrals.find_one({"id": ref_id, "professional_id": user["_id"]}, {"_id": 0})
    if not ref:
        raise HTTPException(status_code=404, detail="Order not found")
    return ref


async def _judge_referral_or_403(ref_id: str, user: dict) -> dict:
    """Like _load_judge_referral but tells a non-referring judge plainly that the case is not theirs."""
    ref = await db.court_referrals.find_one({"id": ref_id}, {"_id": 0})
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found")
    if ref.get("judge_id") != user["_id"]:
        raise HTTPException(status_code=403, detail="Access denied — this case was not referred by you")
    return ref


async def _receive_chunk(ref_id: str, user: dict, upload_id: str, index: int, total: int, chunk: UploadFile) -> bytes | None:
    """Stores one ≤1 MB piece; returns the assembled PDF once the last piece arrives, else None."""
    if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", upload_id) or not (0 <= index < total <= 20):
        raise HTTPException(status_code=400, detail="Bad upload request")
    data = await chunk.read()
    if len(data) > CHUNK_MAX:
        raise HTTPException(status_code=413, detail="Chunk too large")
    await db.upload_chunks.update_one({"upload_id": upload_id, "index": index}, {"$set": {"ref_id": ref_id, "by": user["_id"], "data": data, "at": _now()}}, upsert=True)
    have = await db.upload_chunks.count_documents({"upload_id": upload_id, "ref_id": ref_id, "by": user["_id"]})
    if have < total:
        return None
    parts = await db.upload_chunks.find({"upload_id": upload_id, "ref_id": ref_id}, {"_id": 0, "index": 1, "data": 1}).sort("index", 1).to_list(total)
    blob = b"".join(bytes(p["data"]) for p in parts)
    await db.upload_chunks.delete_many({"upload_id": upload_id, "by": user["_id"]})  # temporary pieces of this one upload only
    if not blob.startswith(b"%PDF") or len(blob) > FILE_MAX:
        raise HTTPException(status_code=400, detail="Please upload a PDF of 15 MB or less")
    return blob


async def _store_pdf(folder: str, ref_id: str, blob: bytes, filename: str, user: dict) -> dict:
    from object_storage import put_object
    try:
        stored = await put_object(f"sa-coparents-align/{folder}/{ref_id}/{uuid.uuid4()}.pdf", blob, "application/pdf")
    except Exception as exc:
        logger.warning("upload to storage failed for %s/%s: %s", folder, ref_id, exc)
        raise HTTPException(status_code=503, detail=STORAGE_DOWN)
    safe_name = re.sub(r"[^A-Za-z0-9._ -]", "", (filename or "document.pdf").strip())[:120] or "document.pdf"
    return {"storage_path": stored["path"], "filename": safe_name, "size": len(blob), "sha256": hashlib.sha256(blob).hexdigest(), "uploaded_at": _now(), "uploaded_by": user["_id"], "uploaded_by_name": user.get("name", "")}


async def _serve_pdf(ref: dict, field: str, missing: str) -> Response:
    p = ref.get(field)
    if not p:
        raise HTTPException(status_code=404, detail=missing)
    from object_storage import get_object
    try:
        data, _ct = await get_object(p["storage_path"])
    except Exception as exc:
        logger.warning("download of %s failed for %s: %s", field, ref["id"], exc)
        raise HTTPException(status_code=503, detail=STORAGE_DOWN)
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{p.get("filename") or "document.pdf"}"'})


def _label(role: str) -> str:
    return f"Parent {role.upper()}"


def _receipt_email_html(ref: dict, filed: dict, pro_name: str) -> str:
    from html import escape
    from core import app_url
    from email_utils import EMAIL_FROM_NAME
    return ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1F2A44;font-size:15px;line-height:1.5">'
            f"<p>Hello {escape(pro_name or '')},</p>"
            f"<p>Your final report <strong>{escape(filed.get('filename', ''))}</strong> was filed with the court for <strong>Cause No. {escape(ref.get('cause_number') or '')}</strong>"
            f"{(' (Case ID ' + escape(ref['case_code']) + ')') if ref.get('case_code') else ''} on {escape(filed.get('filed_at', '')[:16].replace('T', ' '))} UTC. "
            f"{escape(ref.get('judge_name') or 'The referring judge')} has been notified in the Judicial Portal and the order has moved to Orders Processed.</p>"
            "<p>Your stamped filing receipt is attached as a PDF for your records. It lists the document name, size and SHA-256 fingerprint so the exact file delivered can always be verified.</p>"
            f'<p><a href="{app_url()}/orders" style="display:inline-block;background:#5B2A86;color:#ffffff;padding:10px 18px;text-decoration:none;border-radius:6px">Open your Orders</a></p>'
            f'<p style="font-size:12px;color:#888">Sent by {escape(EMAIL_FROM_NAME)}. This receipt confirms delivery inside SA CoParents Align; it is not a clerk\'s file stamp. No parent answers or messages are included.</p></td></tr></table>')


async def build_timeline(ref: dict) -> list[dict]:
    """Neutral, dated history of the order. Message entries carry who/when only — never the text."""
    case = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref.get("case_id") else None
    items = [{"at": ref.get("created_at"), "kind": "court", "label": f"Court order received — referred by {ref.get('judge_name') or 'the court'}" + (f" ({ref['court_name']})" if ref.get("court_name") else "")}]
    if ref.get("protective_order"):
        items.append({"at": ref.get("created_at"), "kind": "court", "label": "Protective order flagged by the court — parents must never be contacted or scheduled together"})
    if ref.get("court_order_pdf"):
        items.append({"at": ref["court_order_pdf"].get("uploaded_at"), "kind": "court", "label": f"Signed court order attached by the court ({ref['court_order_pdf'].get('filename', 'PDF')})"})
    if ref.get("instructions_updated_at"):
        items.append({"at": ref["instructions_updated_at"], "kind": "court", "label": "Judge's instructions to the professional updated"})
    if ref.get("responded_at"):
        who = ref.get("professional_name") or "the professional"
        items.append({"at": ref["responded_at"], "kind": "order", "label": f"Order declined by {who}" + (f" — {ref['decline_reason']}" if ref.get("decline_reason") else "") if ref.get("status") == "declined" else f"Order accepted by {who}"})
    if ref.get("invites_emailed_at"):
        items.append({"at": ref["invites_emailed_at"], "kind": "order", "label": f"Private links sent to both parents by {'the court' if ref.get('invites_emailed_by') == 'court' else 'the professional'}"})
    if ref.get("texts_sent_at"):
        items.append({"at": ref["texts_sent_at"], "kind": "order", "label": "Text messages sent to the parents"})
    if case:
        for r in ("a", "b"):
            p = (case.get("participants") or {}).get(r) or {}
            if p.get("joined_at"):
                items.append({"at": p["joined_at"], "kind": "parent", "label": f"{_label(r)} joined the case"})
            ack = (case.get("court_notice_ack") or {}).get(r)
            if ack:
                items.append({"at": ack.get("at"), "kind": "signature", "label": f"{_label(r)} signed the three Important Notices (via {ack.get('via', 'case page')})"})
                for s in ack.get("attorney_sends") or []:
                    items.append({"at": s.get("at"), "kind": "signature", "label": f"{_label(r)}'s signed acknowledgment sent to their attorney"})
            for n in ((case.get("notice_nudges") or {}).get(r) or {}).get("history") or []:
                items.append({"at": n.get("at") if isinstance(n, dict) else n, "kind": "order", "label": f"{_label(r)} reminded to sign the Important Notices"})
            resp = (case.get("responses") or {}).get(r)
            if resp:
                items.append({"at": resp.get("completed_at") or resp.get("submitted_at"), "kind": "parent", "label": f"{_label(r)} completed their assessment"})
        if case.get("report_generated_at"):
            items.append({"at": case["report_generated_at"], "kind": "order", "label": "Joint Assessment Report generated for the professional's review"})
        for i, s in enumerate(case.get("court_submissions") or [], 1):
            items.append({"at": s.get("at"), "kind": "filing", "label": f"Report packet submitted to the court (version {s.get('version', i)})"})
        async for m in db.parent_messages.find({"case_id": case["id"]}, {"_id": 0, "at": 1, "from": 1, "thread": 1}):
            pro_sent = m.get("from") == "professional"
            items.append({"at": m.get("at"), "kind": "message", "label": f"Message from the professional to {_label(m.get('thread', 'a'))}" if pro_sent else f"Message from {_label(m.get('thread', 'a'))} to the professional"})
        async for e in db.access_events.find({"report_id": case["id"], "by_role": "Court", "kind": "download"}, {"_id": 0, "at": 1, "action": 1}):
            items.append({"at": e.get("at"), "kind": "court", "label": e.get("action", "Court download")})
    async for m in db.court_messages.find({"referral_id": ref["id"]}, {"_id": 0, "at": 1, "from_role": 1}):
        items.append({"at": m.get("at"), "kind": "message", "label": "Message from the court to the professional" if m.get("from_role") == "court" else "Question / message from the professional to the court"})
    if ref.get("filed_report"):
        items.append({"at": ref["filed_report"].get("filed_at"), "kind": "filing", "label": f"Final report filed with the court by the professional ({ref['filed_report'].get('filename', 'PDF')})"})
    if ref.get("closed_at"):
        items.append({"at": ref["closed_at"], "kind": "filing", "label": "Order finished — closing note sent to the court"})
    items = [i for i in items if i.get("at")]
    items.sort(key=lambda i: i["at"])
    return items


def build_router(get_current_user) -> APIRouter:
    r = APIRouter()

    # ── Judge: signed court order + instructions ─────────────────────────────────────────
    @r.post("/court-dashboard/referrals/{ref_id}/order-pdf/chunk")
    async def upload_order_chunk(ref_id: str, upload_id: str = Form(...), index: int = Form(...), total: int = Form(...), filename: str = Form(""),
                                 chunk: UploadFile = File(...), user=Depends(get_current_user)):
        _require_judge(user)
        ref = await _load_judge_referral(db, ref_id, user)
        blob = await _receive_chunk(ref_id, user, upload_id, index, total, chunk)
        if blob is None:
            return {"done": False}
        rec = await _store_pdf("court-orders", ref_id, blob, filename, user)
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"court_order_pdf": rec}})
        await _court_event(db, ref.get("case_id"), f"Signed court order PDF attached to the referral by the court ({rec['filename']})", user, rec["uploaded_at"])
        return {"done": True, "court_order_pdf": file_public(rec)}

    @r.get("/court-dashboard/referrals/{ref_id}/order-pdf")
    async def judge_order_pdf(ref_id: str, user=Depends(get_current_user)):
        _require_judge(user)
        return await _serve_pdf(await _judge_referral_or_403(ref_id, user), "court_order_pdf", "No court order has been attached")

    @r.get("/professional/court-referrals/{ref_id}/order-pdf")
    async def pro_order_pdf(ref_id: str, user=Depends(get_current_user)):
        """The assigned professional may read the order at any stage — including before deciding to accept."""
        ref = await _pro_referral(ref_id, user)
        resp = await _serve_pdf(ref, "court_order_pdf", "No court order has been attached")
        await _court_event(db, ref.get("case_id"), "Assigned professional opened the signed court order PDF", user)
        return resp

    @r.patch("/court-dashboard/referrals/{ref_id}/instructions")
    async def set_instructions(ref_id: str, body: InstructionsIn, user=Depends(get_current_user)):
        _require_judge(user)
        ref = await _load_judge_referral(db, ref_id, user)
        note, now = body.note.strip()[:4000], _now()
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"note": note, "instructions_updated_at": now}})
        await _court_event(db, ref.get("case_id"), "Judge's instructions to the professional updated", user, now)
        return {"note": note, "instructions_updated_at": now}

    # ── Professional: upload the final report and file it with the court ─────────────────
    @r.post("/professional/orders/{ref_id}/report/chunk")
    async def upload_report_chunk(ref_id: str, upload_id: str = Form(...), index: int = Form(...), total: int = Form(...), filename: str = Form(""),
                                  chunk: UploadFile = File(...), user=Depends(get_current_user)):
        ref = await _pro_referral(ref_id, user)
        if ref.get("status") != "accepted":
            raise HTTPException(status_code=400, detail="Only an accepted order that is still open can receive a report")
        blob = await _receive_chunk(ref_id, user, upload_id, index, total, chunk)
        if blob is None:
            return {"done": False}
        rec = await _store_pdf("filed-reports", ref_id, blob, filename, user)
        await db.court_referrals.update_one({"id": ref_id}, {"$set": {"report_draft": rec}})
        return {"done": True, "report_draft": file_public(rec)}

    @r.post("/professional/orders/{ref_id}/file-with-court")
    async def file_with_court(ref_id: str, body: FileIn, user=Depends(get_current_user)):
        """Files the uploaded report: order → Orders Processed, judge notified in the portal, filing recorded in the case history."""
        ref = await _pro_referral(ref_id, user)
        if ref.get("status") != "accepted":
            raise HTTPException(status_code=400, detail={"pending": "Accept the order first", "submitted": "This order was already filed with the court", "closed": "This order is already finished"}.get(ref.get("status"), "This order cannot be filed"))
        draft = ref.get("report_draft")
        if not draft:
            raise HTTPException(status_code=400, detail="Upload the final report PDF first")
        case = await db.joint_reports.find_one({"id": ref["case_id"]}, {"_id": 0}) if ref.get("case_id") else None
        if case:
            from court_notices import current_ack
            joined = [r for r in ("a", "b") if ((case.get("participants") or {}).get(r) or {}).get("user_id")]
            if not joined and not body.no_parent_participation:
                raise HTTPException(status_code=409, detail="Neither parent has joined this case yet. Confirm you are filing a report of non-participation, or wait for the parents.")
            missing = [r for r in joined if not current_ack(case, r)]
            if missing:
                raise HTTPException(status_code=400, detail=f"Parent {' and Parent '.join(m.upper() for m in missing)} must sign the Important Notices before anything can be filed with the court")
        now = _now()
        filed = {**draft, "filed_at": now, "filed_by": user["_id"], "note": body.note.strip()[:1000], "no_parent_participation": bool(case) and not any(((case.get("participants") or {}).get(r) or {}).get("user_id") for r in ("a", "b"))}
        # Stamped receipt for the professional's records — generated now, stored privately, served through our backend only.
        try:
            from filing_receipt_pdf import build_filing_receipt_pdf
            from object_storage import put_object
            rblob = build_filing_receipt_pdf(ref, filed, case, user.get("name", ""))
            stored = await put_object(f"sa-coparents-align/filed-reports/{ref_id}/receipt-{uuid.uuid4()}.pdf", rblob, "application/pdf")
            filed["receipt"] = {"storage_path": stored["path"], "filename": f"Filing receipt - Cause {re.sub(r'[^A-Za-z0-9-]', '', ref.get('cause_number') or '')}.pdf", "size": len(rblob)}
            # Email the stamped receipt to the professional right away (attachment; no links to private material).
            if user.get("email"):
                from email_utils import send_email_detailed
                try:
                    await send_email_detailed(to=user["email"], case_id=ref.get("case_id") or ref_id, kind="filing_receipt", to_role="Professional", attachments=[{"filename": filed["receipt"]["filename"], "content": rblob}],
                                              subject=f"Filed with the court - receipt for Cause No. {ref.get('cause_number') or ''}", html=_receipt_email_html(ref, filed, user.get("name", "")))
                    filed["receipt"]["emailed_at"] = _now()
                except Exception as exc:
                    logger.warning("filing receipt email failed for %s: %s", ref_id, exc)
        except Exception as exc:
            logger.warning("filing receipt not generated for %s: %s", ref_id, exc)
        await db.court_referrals.update_one({"id": ref_id, "status": "accepted"}, {"$set": {"filed_report": filed, "status": "submitted", "submitted_at": now}, "$unset": {"report_draft": ""}})
        if case:
            await db.joint_reports.update_one({"id": case["id"]}, {"$push": {"filed_reports": {"filename": filed["filename"], "size": filed["size"], "at": now, "by": user["_id"], "by_name": user.get("name", "")}}})
            await db.access_events.insert_one({"report_id": case["id"], "kind": "lifecycle", "action": f"Final report filed with the court by the professional ({filed['filename']})", "note": filed["note"], "at": now,
                                               "by": user["_id"], "by_name": user.get("name", ""), "by_role": "Professional"})
        await db.court_notifications.insert_one({"id": str(uuid.uuid4()), "judge_id": ref["judge_id"], "ref_id": ref_id, "case_id": ref.get("case_id"), "kind": "report_filed", "at": now, "read_at": None,
                                                 "text": f"{user.get('name', 'The professional')} filed the final report for Cause No. {ref.get('cause_number') or ''} ({filed['filename']})."})
        fresh = await db.court_referrals.find_one({"id": ref_id}, {"_id": 0})
        return {"status": fresh.get("status"), "filed_report": file_public(fresh.get("filed_report"))}

    @r.get("/professional/orders/{ref_id}/filed-report")
    async def pro_filed_report(ref_id: str, user=Depends(get_current_user)):
        ref = await _pro_referral(ref_id, user)
        return await _serve_pdf(ref, "filed_report" if ref.get("filed_report") else "report_draft", "No report has been uploaded")

    async def _serve_receipt(ref: dict) -> Response:
        rec = (ref.get("filed_report") or {}).get("receipt")
        if not rec:
            raise HTTPException(status_code=404, detail="No filing receipt is available for this order")
        return await _serve_pdf({"id": ref["id"], "receipt": rec}, "receipt", "No filing receipt is available for this order")

    @r.get("/professional/orders/{ref_id}/filing-receipt")
    async def pro_filing_receipt(ref_id: str, user=Depends(get_current_user)):
        return await _serve_receipt(await _pro_referral(ref_id, user))

    @r.get("/court-dashboard/referrals/{ref_id}/filing-receipt")
    async def judge_filing_receipt(ref_id: str, user=Depends(get_current_user)):
        _require_judge(user)
        return await _serve_receipt(await _judge_referral_or_403(ref_id, user))

    @r.get("/court-dashboard/referrals/{ref_id}/filed-report")
    async def judge_filed_report(ref_id: str, user=Depends(get_current_user)):
        _require_judge(user)
        ref = await _judge_referral_or_403(ref_id, user)
        resp = await _serve_pdf(ref, "filed_report", "No report has been filed yet")
        await _court_event(db, ref.get("case_id"), "Court downloaded the filed report", user)
        return resp

    # ── Judge: in-portal notifications ───────────────────────────────────────────────────
    @r.get("/court-dashboard/notifications")
    async def judge_notifications(user=Depends(get_current_user)):
        _require_judge(user)
        items = await db.court_notifications.find({"judge_id": user["_id"]}, {"_id": 0}).sort("at", -1).to_list(50)
        return {"items": items, "unread": sum(1 for i in items if not i.get("read_at"))}

    @r.post("/court-dashboard/notifications/{nid}/read")
    async def judge_notification_read(nid: str, user=Depends(get_current_user)):
        _require_judge(user)
        await db.court_notifications.update_one({"id": nid, "judge_id": user["_id"], "read_at": None}, {"$set": {"read_at": _now()}})
        return {"ok": True}

    # ── Timeline ─────────────────────────────────────────────────────────────────────────
    @r.get("/professional/orders/{ref_id}/timeline")
    async def pro_timeline(ref_id: str, user=Depends(get_current_user)):
        return {"items": await build_timeline(await _pro_referral(ref_id, user))}

    @r.get("/court-dashboard/cases/{ref_id}/timeline")
    async def judge_timeline(ref_id: str, user=Depends(get_current_user)):
        _require_judge(user)
        return {"items": await build_timeline(await _judge_referral_or_403(ref_id, user))}

    return r


__all__ = ["build_router", "build_timeline", "PROTECTIVE_ORDER_BLOCK"]
