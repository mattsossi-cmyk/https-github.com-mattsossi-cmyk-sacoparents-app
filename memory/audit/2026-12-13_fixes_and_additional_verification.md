# SA CoParents Align — Remediation Report (fixes 1, 2, 3, 4, 9) + Additional Verification

**Date:** 13 Dec 2026 · **Environment:** PREVIEW only. Nothing deployed. No production change. Synthetic accounts only. No secrets, no real family data.
Refers to the combined audit of 13 Dec 2026 (Part A pp. 1–8, Part B pp. 9–15) for items already answered.

---

# Part C — Approved fixes 1, 2, 3, 4 and 9 (built in preview)

## Fix 1 — Legal Lens v3 safety sentence is now a constant
**Before** (parent-downloaded synthetic PDF, audit T4): "…Safety screening was not completed (not completed); until it is, this case is treated as a safety case and sessions are held separately." Variants existed for "identified safety factors" and "identified no family violence or IPV factors", each with completion dates.

**After** (two synthetic cases — one with Parent A flagged + tier-3 screening containing a marker string, one with nothing — Parent B's released PDF):
> "The Order of Referral records no selection regarding family violence or IPV. No protective order has been reported. The parties have not entered a stipulation regarding family violence or IPV factors. **Safety review is conducted separately by the professional and is not summarized in this report.**"

Byte-identical across both cases (`IDENTICAL across cases: True`); marker string absent; none of "identified safety factors", "no family violence or IPV factors", "was not completed", "June 1, 2026", "Raised by", "Received", "Moderate" present.

Changes: `lens_v3.py` safety block no longer reads `safety_screenings`/`safety_flags`; `screening` is the constant `"separate"`, `screenDates` is `""`; `lens_v3_html.py` prints `SAFETY_FIXED_SENTENCE`; `flagged()` and `safety_conflicts()` no longer use screening (only Order-of-Referral / protective-order facts, which are court-record facts); the finalize gate "screening not completed → override required" is preserved via a professional-only lock (`locks.screening_done`), not via report content. Other v3 fields checked: Exhibit A "safety statement" is professional-authored text (kept; it is the professional's own words, required by the template); court_summary_v3 carries the same professional statement; no other v3 field derives from screening data.

## Fix 2 — No derived safety indicator reaches an AI provider
- `assistant.py` case brief: removed `is_safety` and `safety_route`. After: brief keys = agreed_pct, buckets, case_code, case_id, case_status, child_name, joint_rating, participants, pathways, report_status, steps, subject_label, suggested_pathway — **no safety key**.
- `ai_tools.py` parallel-plan summary: removed `safety_flagged` and `reasons`; payload = case_code, child_initial, structure.
- `joint_ai.py`: removed `is_safety` from the Gemini payload (and see fix 4).
- `legal_ai.py` legacy `draft_lens`: `safety_notice` removed from its payload (function is now unused — see fix 3).
- Static confirmation: `grep` of every payload construction in `joint_ai.py, legal_ai.py, agreement_ai.py, ai_tools.py, assistant.py, court_messages.py` for safety/risk/flag/screen → no matches.

## Fix 3 — Legacy v1 AI draft, legacy court summary and per-parent rows retired from outputs
- `legal_lens.py` `/cases/{rid}/professional-report/ai-draft` now uses `rule_based_lens_report` only (label "Rule-based (AI drafting retired)"); `legal_report.py` `/professional-legal-report/generate` uses `rule_based_lens` only. **No AI call remains on any legacy report path.**
- `legal_lens._summary_safety` (Concise Court Summary for legacy cases) now returns only the fixed sentence + `joint_process_appropriate`; `risk_screening` levels, `fv_received {a,b}` and `safety_takeaway` are no longer in anything court-visible.
- `pdf_lens.py` (legacy v1 PDF, exportable/court packet): the per-parent screening receipt lines, "Parent A/B FV assessment: Received/Not Received", and the "Risk Screening Summary" Low/Moderate-to-High card are replaced by the fixed sentence.
- `lens_v2.py` (archived v2 report sources table): the per-parent "Safety First screening — Received / Not received + date" row is removed.
- **Kept (professional's private screen only):** v1 editor fields `risk_screening`, `fv_a/b_received`, `safety_takeaway` (editable by the assigned professional in `LegalLensReport.jsx`); v1 web view receipt metadata (`_lens_view.safety_screening` / `safety_declined`); v2 professional-only `safety_items` list (never rendered to PDF). These are not in any parent-visible, court-visible or exportable output.

## Fix 4 — "Safety / Family Violence" joint subject can never reach an AI provider
`joint_ai.draft_joint_fields` refuses (HTTP 400) any case with `is_safety` or any subject in `SAFETY_SUBJECT_KEYS` (safety, risk, safety_communication, safeguards) before building a payload. Unit test with three synthetic docs passes. **Not done (scope):** blocking creation of such cases — the court referral type "Family Violence / Safety Assessment" (`court_workflow.py:136`) legitimately creates them; I tried the block, it broke referral acceptance tests, and reverted it. Those cases stay rule-based only.

## Fix 9 — Deploy confirmation policy
Recorded in `/app/memory/DEPLOY_POLICY.md`: a deploy is only initiated after a **separate** user message containing the typed phrase **PUBLISH TO PRODUCTION**; numbered answers, "check", "yes", "ok", "keep it", chip taps are never approval; the agent restates the change set first. **Limitation:** I cannot alter the platform's own Deploy/Redeploy button or its dialog; the policy governs chat-initiated deploys.

## Audit files removed from the public preview site
`/app/frontend/public/audit/` deleted (6 files). `GET /audit/…pdf` on the preview now returns the SPA shell (`text/html`), not a PDF. Permanent copies remain in `/app/memory/audit/`.

## Tests run (preview, synthetic)
`test_iter153_legal_report_v3.py` (incl. new `test_audit_fix1_safety_sentence_identical_regardless_of_disclosure`, `test_audit_fix4_safety_subject_never_reaches_ai`), `test_court_workflow.py`, `test_judicial_portal.py`, `test_iter60_samples_and_pdfs.py`, `test_iter100_ai_privacy_warning.py`, `test_iter155_share_card.py`: **44 passed**. Pre-existing stale assertion in `test_legal_report.py::test_legal_report_attached_to_court_submission` (expects an old error message) — unrelated, not touched.

## Files changed
`backend/lens_v3.py`, `backend/lens_v3_html.py`, `backend/assistant.py`, `backend/ai_tools.py`, `backend/joint_ai.py`, `backend/legal_ai.py`, `backend/legal_lens.py`, `backend/legal_report.py`, `backend/pdf_lens.py`, `backend/lens_v2.py`, `backend/tests/casekit.py`, `backend/tests/test_iter153_legal_report_v3.py`, `memory/DEPLOY_POLICY.md` (new); deleted `frontend/public/audit/*`.

## Could not do
Change the platform deploy button (fix 9); block safety-subject case creation without breaking court referrals (fix 4, AI-level block done instead). Fixes 5–8 on HOLD as instructed.

---

# Part D — Additional verification (new items only)

| Requirement | Actual behavior | Evidence | Status | Correction needed |
|---|---|---|---|---|
| **D1 Parent → other parent's individual responses** (assessments, reflections, Foundation Statement, agreement answers) | A parent's case payload contains only `my_answers`, `my_role`, `my_foundation_shared`; the other parent appears as `participants.b = {accepted, completed, imported, name}` — no answers, no email. A marker planted in Parent B's raw answers/reflection never appears in Parent A's case or report payloads. No per-role response route exists for parents (404). | Synthetic P1–P4 (`GET /joint/reports/{rid}`, `/report`); `server.py:648` builds `my_answers` from the caller's role only; Foundation Statements are stored in `foundation_statements` by `user_id` and merged into `responses.{side}` only when the owner shares (`foundation.py:179-191`). | **Verified** | None |
| **D1b Storage separation** | Individual answers live under `joint_reports.responses.{a|b}`; screenings under `safety_screenings.{a|b}`; Foundation Statements in their own collection; agreement answers under `responses.{role}` of the agreement case. Same document, role-keyed; access is enforced in code, not by collection boundary. | `foundation.py:191`, `auth.py:281` (deletion unsets role-keyed paths) | **Verified (logical separation, same document)** | Optional hardening: move per-parent answers to a per-participant collection so a single query cannot return both sides. |
| **D1c What both parents see once linked** | Case metadata, each other's display name, completion/acceptance status, the Joint Alignment Report (alignment statements, not raw answers), the released Legal Lens Report incl. Part 2 "A: … / B: …" plain-language summaries written/confirmed by the professional, and the agreement document. | Audit Part B5; `lens_v3.rows`; synthetic P4 | **Verified** | Part 2 summaries intentionally restate each parent's position — by design, professional-confirmed. |
| **D2 Professional — what the assigned professional sees** | Both parents' assessment answers and reflections; both Foundation Statements once shared; both safety screenings item-level (tier, answers) with access logged; agreement answers; court order/referral; messages; report drafts/versions; access log for the case. | `safety_screening.py:609-621`; `legal_lens._lens_view`; `court_packets.py:188` | **Verified** | None |
| **D2b Unassigned professional opens a case** | 404 on case, report, legal report and screening routes; case absent from the stranger's list. | Synthetic S1/S2; `joint_helpers.get_joint_report_doc:296-300` | **Verified** | None |
| **D2c Revocation** | Admin revoke sets `approved=False, declined=True, revoked_at` and logs. **But**: the revoked professional's existing session kept working — case 200, screening responses 200; only Legal Lens (`require_approved_professional`) refused (403). `session_version` is not bumped on revoke, so access tokens (30 min) and refresh tokens (7 days) stay valid; `_is_pro` checks only assignment, not approval. Cached data in the browser and exports already downloaded are outside app control. | Synthetic R1/R2; `admin_routes.py:340-358`; `auth_utils.py:28,38`; `auth.py:86`; `safety_screening.py:410` | **Partially implemented — Needs remediation (high)** | On revoke: bump `session_version` (kills all tokens), and require `approved` in `_is_pro`/case access; log a `revocation` access event per case; optionally notify parents' cases of reassignment. |
| **D2d Admin access to screening items** | `_is_pro` also admits `role == "admin"` to item-level screening responses (corrects Part A §5, which said admins had no such route). | `safety_screening.py:410` | **Needs remediation (medium)** | Restrict item-level answers to the assigned professional; admins see receipts only. |
| **D3 Judge access** | Judges see referral status, parents' progress, frozen submitted packets and the Concise Court Summary; no route returns assessments or screenings. Release requires the assigned professional's signed attestation (`finalize`), then an explicit `submit-to-court`; court-packet preview records nothing. | Audit Part A §3/§5, Part B3; `court_workflow.py:772-800`; `lens_v3._finalize` | **Verified** | None |
| **D3b Automatic generation/transmission** | No cron or background job generates or transmits reports; emails on release/submission are triggered only by the professional's action. Digests (judge, corrections) send status/case codes only. | `cron_jobs.py` (no report code), `correction_digest.py`, `judge_digest.py` | **Verified** | None |
| **D4 Encryption in transit** | HTTPS at the app edge (preview and production domains). Mongo connection string scheme/TLS not inspectable here. | Preview URL scheme; `.env` key names only | **Verified (edge) / Unable to verify (DB link)** | Confirm TLS on the production Mongo URI. |
| **D4b Encryption at rest** | No application-level field encryption; platform-managed database. | `grep fernet/encrypt` → none | **Unable to verify** | Obtain platform statement; consider field-level encryption for `safety_screenings`. |
| **D4c Authentication & RBAC** | bcrypt + JWT (access 30 min, refresh 7 d, cookie), `session_version` invalidation on reset; roles parent/professional/judge/admin; invitation-only parents; court one-time codes; per-route role checks. Old token after `session_version` bump → 401 (R2). | `auth_utils.py`, `auth.py:86`, synthetic R2 | **Verified** | See D2c for revoke gap. |
| **D4d Access & disclosure logs** | `access_events` records views/downloads, court access, screening views (kind `safety_screening`), lifecycle events, account deletion; readable by admins (all), assigned professional (own case), court (own packets); parents see only view/download kinds. Revocations go to the application log only (not `access_events`). | `access_events` 37 call sites; `admin_routes.py:405`; `server.py:1497`; `admin_routes.py:357` | **Partially implemented** | Write revoke/role changes to `access_events`; add retention for the log itself. |
| **D4e Retention, deletion, backups** | Retention Engine built, OFF (audit Part A). Parent self-deletion: anonymizes the participant record, unsets `responses/safety_screenings/safety_flags/safety_pathway/communication_readiness.{role}`, deletes Foundation Statements and password resets, anonymizes invitation emails/communications, deletes the user, logs `account_deleted`. Does **not** rewrite finalized Legal Lens snapshots/PDFs or frozen court packets (court records, intentionally immutable) nor `access_events` already written. Backups: platform-managed. | `auth.py:274-296`; `lens_v3` snapshots immutable | **Partially implemented** (by design for court records) / **Unable to verify** (backups) | Document the carve-out in the privacy notice; obtain platform backup/retention statement. |
| **D4f Consent / acknowledgment versioning** | Privacy notice: `users.privacy_notice = {version, accepted_at}` with `PRIVACY_NOTICE_VERSION="2026-10-27.1"`; re-acceptance forced on version change (409 on stale version). Professional notice: `users.professional_notice` same shape. Court notices: sign-offs in `court_notices`. Only the latest acceptance is stored (no history array). | `privacy_notice.py:7,42,62-64`; `professional_notice.py:43-57` | **Partially implemented** | Append-only acceptance history (`consent_events`) with version, text hash, IP/user-agent. |
| **D5 AI provider retention/training** | Calls go through the Emergent universal key proxy to OpenAI, Gemini and Anthropic; no provider terms are recorded in the codebase or memory; no zero-data-retention flag is set in code. | repo grep (no terms) | **Unable to verify** | Obtain written terms from Emergent/providers and record in `/app/memory`; reflect in privacy notice. |

## Proposed remediation plan (ordered by risk) — nothing changed, awaiting approval
1. **Revocation hard-stop (D2c, high):** bump `session_version` on revoke; require `approved` in `_is_pro` and case access; log revocation to `access_events`.
2. **Admin item-level screening access (D2d, medium):** restrict to assigned professional.
3. **Consent history (D4f, medium):** append-only acceptance records with version + text hash.
4. **Log completeness (D4d, medium):** record role/approval changes; parent-facing "who has looked" unchanged.
5. **Provider terms (D5) and platform statements for at-rest encryption, backups, DB TLS (D4a/b/e):** obtain and record.
6. **Optional storage hardening (D1b):** per-participant answer collection.
7. HOLD items 5–8 from the combined audit remain on hold.
