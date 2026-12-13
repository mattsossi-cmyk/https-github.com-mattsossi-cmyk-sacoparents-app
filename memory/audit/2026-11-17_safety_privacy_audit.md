# SA CoParents Align — Read-Only Safety & Privacy Audit (combined)

**Status: COMPLETE.** Part A (five-item audit) finished; Part B (follow-up questions 1–5) below. No change has been made to the application; every finding below is PROPOSED remediation unless marked COMPLETED.

# Part A — original audit

**Scope:** `/app` codebase (FastAPI backend, React frontend, MongoDB), PREVIEW environment only.  
**Date:** 13 Dec 2026 (combined report: Part A = audit requested 06:33 CST; Part B = follow-up questions) · **Mode:** read-only — nothing was published, deployed, restarted, edited, or deleted. Tests used synthetic accounts only. No secrets or real family data appear in this report.  
**Verdict key:** **Verified** (evidence seen in code/tests) · **Unverified** (cannot be seen from here, e.g. production DB or provider settings) · **Needs remediation** (evidence of a gap).

---

## Summary of findings

| # | Area | Verdict | One-line finding |
|---|------|---------|------------------|
| 1 | Safety answers — cross-parent visibility | **Verified (protected)** | Item-level screening answers are readable only by the assigned professional (`safety_screening.py:609-640`); parents see only their own; pauses/restrictions show a neutral message. |
| 1b | Safety answers in "who has looked" lists | **Verified (protected)** | Parent-facing access log filters to `kind in (view, download)`; safety-screening views are logged as `kind="safety_screening"` and are not shown (`server.py:1497`). Admin/professional audit views do list them. |
| 2 | AI — raw safety answers | **Verified (not sent)** | No AI call reads `safety_screenings` / `safety_flags` answers. |
| 2b | AI — derived safety indicators | **Needs remediation** | Two calls send a derived safety signal: Align Assistant case brief sends `is_safety` + `safety_route` (GPT-5.5, `assistant.py:127-128,208`); Parallel-plan summary sends `safety_flagged` + `reasons` (Claude Sonnet 5.5, `ai_tools.py:76-83`). Legacy Legal Lens (v1) AI draft sends the professional's private `risk_screening` levels/notes and `fv_received` flags (`legal_ai.py:80-92`, `legal_lens.py:413`). |
| 2c | AI — "Safety / Family Violence" joint subject | **Needs remediation (confirm use)** | A joint assessment subject keyed `safety` exists (`joint_data.py:257`, `joint_engine.py:461`). If a case is created on that subject, both parents' *answers to that subject* are sent to Gemini 3.1 Pro by `joint_ai.draft_joint_fields` (`joint_ai.py:68`) and compared in the joint report. A mediator is required (`server.py:411-416,445`). |
| 3 | Reports — current Legal Lens v3 | **Verified (protected)** | Safety block prints only court-record facts + "screening complete/incomplete" with no party attribution (`lens_v3.py:176-192`); every outbound PDF passes `assert_export_clean` wording scan (`safety_review.py:66-77`). |
| 3b | Reports — legacy formats (v1/v2 reports, legacy court summary) | **Needs remediation** | Legacy court summary includes per-parent `fv_received {a,b}` and risk-screening levels (`legal_lens.py:27-30,51`) — judge-facing per-parent safety status. Only applies to legacy-format cases. |
| 4 | Safety pathway | **Verified (no automatic progression)** | Pathway is a suggestion; the professional confirms; nothing is restricted automatically (`safety_pathway.py:1-3,81`). Parents can work individually while joint is paused and never see why (`joint_pause.py:4,12`). |
| 5 | Case isolation / authorization | **Verified** | Every case route goes through `get_joint_report_doc(rid, user)` / `_own_case`; cross-judge and cross-parent negatives pass (28 tests, see Tests run). |
| 5b | Encryption at rest, provider training/retention terms, production DB state | **Unverified** | Not visible from preview. |
| 5c | Retention Engine | **Verified: OFF** | Built but intentionally not scheduled (`cron_jobs.py:135`, `retention.py:7`). |
| 5d | Deploys from chat | **Confirmed** | Deploys were triggered from chat on explicit user instruction (this session: "Publish Update"). |
| 5e | Agreement shows each parent's answers side by side | **Partly confirmed** | Court-facing agreement card is neutral with no per-parent answers (`agreement_model.py:119-123`). The parent-facing agreement view was not fully traced in this pass — **Unverified** for the parent UI. |

---

## 1. Safety answers

**Where stored.** `joint_reports.safety_screenings.{a|b}` (item responses, tier, pathway suggestion, safe-contact), `joint_reports.safety_flags.{a|b}` (derived flags), `joint_reports.safety_declined`, `joint_reports.communication_readiness.{a|b}`, `joint_reports.safety_pathway.{a|b}` (professional decision). Written at `safety_screening.py:597`; purged fields on retention at `retention.py:55-60` (engine OFF).

**Who can read item-level answers.** `GET /joint/reports/{rid}/safety-screening/{role}/responses` — requires the assigned professional (`_is_pro`), completed training (`require_training`), and logs an access event `kind="safety_screening"` (`safety_screening.py:609-621`). Parents receive a 403. Response text: "Never shared with the co-parent, the court, or any report."

**Can a parent learn whether the other disclosed?**
- Joint comparisons: comparison rows come from `responses.{role}` (assessment answers), not `safety_screenings` (`joint_ai._answers`, `lens_v2.topics`). **Verified.**
- Dashboards/notifications: status to parents is computed per role; restrictions surface only as `NEUTRAL_MESSAGE` ("This step isn't available right now. Your professional will follow up.") (`joint_pause.py:12,28`). **Verified.**
- "Who has looked" list (parent-facing): filtered to `view`/`download` kinds (`server.py:1497-1503`); safety-screening views are a different kind. **Verified.** Admin (`admin_routes.py:405`), court packet (`court_packets.py:188`) and training-audit (`pro_training.py:105`) lists do include them — those are professional/admin surfaces.
- Emails: correction digest, release emails and reminders carry case code/labels only; the screening module's notice text states no sharing. No email template reads `safety_screenings`. **Verified by grep** (`safety_screenings` referenced only in: auth, integrations, legal_lens, lens_v2, lens_v3, pdf_individual, retention, safety_* modules).
- Individual report PDF prints a neutral pathway label and a screening *receipt* (date) for that parent (`pdf_individual.py:47-48`). Whether an individual PDF is ever shared with the co-parent: **Unverified** in this pass.
- Agreement: see 5e.

**External webhook.** `safety_status_webhook.py` can POST a neutral `safety_mode` (standard/structured/protected) per case to the companion app; payload has no answers and no parent attribution (`build_payload`, lines 30-33); disabled unless `SAFETY_STATUS_WEBHOOK=true` (line 17); the env key exists in preview `.env` — its value and production value: **Unverified** (not printed).

## 2. AI calls (every provider call found)

All calls go through `emergentintegrations` with the Emergent universal key (proxy). Provider retention/training terms: **Unverified / unknown** — no terms are quoted in the repo.

| Call | File:line | Provider · model | What is sent | Safety content? |
|---|---|---|---|---|
| Joint report AI draft | `joint_ai.py:63-72` | Gemini · `gemini-3.1-pro-preview` | subject, child name, both parents' names, `is_safety`, **both parents' assessment answers**, rule-based alignment map, child-needs reference | Raw screening: no. If subject is `safety`: **yes — both parents' safety-subject answers** (2c). |
| Legal Lens narrative (legacy v1) | `legal_ai.py:80-92` via `legal_lens.py:413` | Gemini or GPT-5.4-mini (pro's choice) | whole legacy report dict minus ids/signature, incl. `risk_screening` levels+notes, `fv_a/b_received`, `joint_process_appropriate` + classification | **Yes — professional's private safety review fields** (not parent answers). Legacy route still mounted (`server.py:2005`). |
| Legal Lens quick draft (legacy) | `legal_ai.py:106-116` via `legal_report.py:281` | OpenAI · `gpt-5.4-mini` | legacy draft fields | Same class as above; **Needs review**. |
| Agreement clause drafting | `agreement_ai.py:43-51`, `server.py:705` | OpenAI · `gpt-5.4-mini` | both parents' agreement follow-up answers per section | No safety fields; agreement text (confirms known finding). |
| Parallel-plan summary | `ai_tools.py:73-83` | Anthropic · `claude-sonnet-5-5` | case code, child initial, **`safety_flagged`, `reasons`** (neutral sentences, e.g. "Professional risk screening recorded moderate-to-high…"), structure | **Derived safety indicator — yes.** |
| Court ⇄ professional thread summary | `court_messages.py:43-53` | OpenAI · `gpt-5.4-mini` | thread messages | Not safety-specific (free text could contain anything written). |
| Align Assistant (chat) | `assistant.py:16,196-225` | OpenAI · `gpt-5.5` (default) | professional's prompt + system "CASE BRIEF" incl. `is_safety`, **`safety_route`** (any parent flagged), participants, buckets | **Derived safety indicator — yes** (not per-parent). |
| Jev TypeSafe classifiers | `jev.py:21` | Emergent TypeSafe | Joint report text for child-focus tags | No safety fields. |
| TTS | `tts.py:46` | OpenAI TTS | report text read aloud | Whatever text is passed; report text is export-scanned. |

Background jobs: none of the cron jobs (`cron_jobs.py`, `correction_digest.py`, `judge_digest.py`, `link_nudges.py`) call an AI provider. **Verified.**

## 3. Reports and exports

Report types that exist: Joint Alignment Report (web + PDF), Individual report PDF, Agreement (web + PDF), Foundation Statement, Parallel plan PDF, **Legal Lens Report v3** (current; HTML→PDF, 6 pages + Exhibit A), legacy Legal Lens v1/v2 (archived versions), Court packet (merged PDF), Judicial Portal (judge view + downloads), Referral Order PDF, Notice/Filing receipts.

- **Legal Lens v3**: safety block built from court-record facts (order flags, protective order) plus `screening: incomplete | factors | no_factors` and screening *dates*; no answers, no per-parent attribution (`lens_v3.py:176-192`). Part 1 statements use assessment answers only; withheld answers show "Not included". **Verified.** Note: `factors` is a derived indicator visible to the court as a whole-case fact (does not say which parent).
- **Export scan**: `assert_export_clean` blocks any PDF containing screening wording (`safety_review.py:66-77`), applied to legal PDFs and packets (`legal_lens.py:448,468`, `court_workflow.py`).
- **Legacy court summary** (`legal_lens.py:27-30,51`): includes `risk_screening` levels and `fv_received {a,b}` → per-parent "FV assessment received" visible to the judge for legacy-format submissions. **Needs remediation** (or confirm no legacy cases remain in production — **Unverified**).
- Professional's private review (risk screening, screening responses) lives in `professional_reports` / `joint_reports.safety_screenings` and is distinct from generated documents; only the legacy AI draft and legacy court summary carry it outward.

## 4. Safety pathway — current behaviour

1. Each parent completes a private Family check-in (`safety_screening.py`); the other parent is never told whether it was completed or what it said.
2. The engine *suggests* a pathway (standard / structured / protected review) with neutral labels; **nothing is restricted automatically**; the professional confirms, changes or dismisses (`safety_pathway.py:1-3,81`, responses note "Suggested flag only").
3. If the professional pauses joint features, both parents see the same neutral message and can continue individually (own assessment, private screening, safety hub) (`joint_pause.py:3-12`).
4. Nothing progresses automatically toward an agreement; agreement drafting is professional-initiated (`server.py:705`).
5. Can a parent tell which parent triggered a restriction? **No by design** — labels and messages are symmetric (`joint_pause.py:12`, `safety_pathway.py:122`). Residual risk: an identical neutral block shown only to one parent could be inferred; not observed in code.

## 5. General protection

| Control | Verdict | Evidence |
|---|---|---|
| Authorization / case isolation | **Verified** | `get_joint_report_doc(rid, user)`, `_own_case`, `report_role` gate every case route; judge routes scoped to referral; negatives pass (Tests run). |
| Sign-in | **Verified** | bcrypt password hashing, JWT (`auth_utils.py:16-31`); login attempts tracked (`login_attempts`); parents invitation-only (`auth.py` 403 on open registration); court one-time codes (`court_login_codes`). |
| Transit encryption | **Verified (app edge)** | Preview/production served over HTTPS. Internal Mongo TLS: **Unverified**. |
| Encryption at rest | **Unverified** | Platform-managed MongoDB; no field-level encryption in code (`grep fernet/encrypt` → none). |
| Provider retention / training terms | **Unverified** | No terms quoted in repo; calls proxied via Emergent key. |
| Retention & deletion | **Verified: engine OFF** | `retention.run_retention` exists, not scheduled (`cron_jobs.py:135`). Account deletion for parents exists (`auth.py:281` unsets responses + screenings). |
| Administrator access | **Verified** | `role == "admin"` gates (`admin_routes.py`, `report_menus.py`, `safety_status_webhook.py:95-97`); admins can read full access-event logs per case (`admin_routes.py:405`). Admins do **not** have a route to item-level screening answers (`_is_pro` only). |
| Consent / acknowledgment | **Verified** | Privacy notice acceptance required (`privacy_notice.py:47-60`), professional notice acknowledgment (`professional_notice.py:43-57`), court notices sign-offs (`court_notices.py`). |
| Audit logs | **Verified** | `access_events` (37 call sites) incl. professional safety-screening views; `_log_lifecycle` for report lifecycle; `report_menus_history`, `referral_order_audit`. |
| Third-party sharing | **Verified (list)** | Emergent LLM proxy (OpenAI, Gemini, Anthropic, TypeSafe), Emergent email (Resend) for notifications, Emergent object storage for uploads, optional safety-mode webhook to the companion app (OFF unless enabled), Google Drive connector connected to the builder account but **not used by app code**. |

## Known findings — confirmed / corrected

- "Agreement shows each parent's answers side by side" — **Partly confirmed**: the court card is neutral (`agreement_model.py:119-123`); the parent-facing agreement UI was not fully traced here → **Unverified**.
- "OpenAI and Gemini receive agreement and joint-report text" — **Confirmed** (`agreement_ai.py`, `joint_ai.py`). Also Anthropic (parallel summary) and the Assistant (GPT-5.5).
- "Several deploys went live from chat replies" — **Confirmed**; each followed an explicit user instruction in chat.

## Tests run (PREVIEW, synthetic accounts, no production access)

- `tests/test_judicial_portal.py`, `tests/test_iter153_legal_report_v3.py`, `tests/test_iter157_review_history_qr_licence.py`: **28 passed, 1 skipped** — includes cross-judge denial, parent-only statement access (other parent 403/empty), professional-only correction handling, no-leak PDF checks.
- `tests/test_iter87_safety_screening.py` + `tests/test_iter65_safety_gate.py`: **8 passed, 3 failed, 2 skipped** — the 3 failures are stale fixtures (newer gates return 403/409 before the step under test), not leakage evidence. **Needs test maintenance.**
- Static greps: every reader of `safety_screenings` / `safety_flags` enumerated (see §1); every `LlmChat` call enumerated (§2).

## Recommended corrections (no changes made — awaiting approval)

1. **Strip derived safety indicators from AI payloads**: remove `safety_route`/`is_safety` from the Assistant case brief (`assistant.py:127-128`), and `safety_flagged`/`reasons` from the parallel-summary payload (`ai_tools.py:76`); pass only the neutral structure.
2. **Retire or sanitize legacy Legal Lens AI drafting**: exclude `risk_screening`, `fv_*`, `joint_process_appropriate` from `legal_ai.draft_lens_report` payload, or unmount the legacy drafting routes if v1 is no longer used.
3. **Legacy court summary**: drop per-parent `fv_received {a,b}` and risk levels from `legal_lens._summary_safety` for anything judge-facing; replace with the v3-style whole-case statement.
4. **Safety-subject joint cases**: either disable `safety` as a joint subject for new cases or exclude safety-subject cases from `draft_joint_fields` (no AI) and from parent-visible comparison.
5. **Confirm parent-facing agreement view** does not show the co-parent's raw answers; if it does, replace with alignment-level summaries.
6. **Document provider terms** (OpenAI/Gemini/Anthropic via Emergent proxy): record retention and training commitments in `/app/memory` and in the privacy notice; today they are unknown.
7. **Decide on the Retention Engine**: it is built and OFF; switch on with a reviewed schedule or document the hold.
8. **Repair stale safety tests** (`test_iter65_safety_gate.py`) so the safety gate is continuously verified.
9. **Deployment hygiene**: require an explicit "publish" confirmation step before any deploy, independent of suggestion chips.


---

# Part B — Follow-up questions (13 Dec 2026)

## B1. Can either parent discover the other parent's IPV disclosure (including indirect signals)?

| Channel | Verdict | Evidence |
|---|---|---|
| Direct read of the other parent's screening | **Verified: blocked** | Synthetic test T1: Parent B → `GET /joint/reports/{rid}/safety-screening/a/responses` = **403**; T2: a parent cannot read even their own item answers (403, professional-only); T3: assigned professional = 200 with access event logged (`safety_screening.py:609-621`). |
| Status change visible to the other parent | **Verified: symmetric** | Pause/pathway shows the same `NEUTRAL_MESSAGE` to both parents (`joint_pause.py:12,28`); `parent_view` gives parents only a neutral flag (`joint_pause.py:31-33`). |
| Notification to the other parent | **Verified: none** | Screening completion emails go to the professional only (`safety_screening.py:393-407`, Tier-3 alert); reminder emails go to the parent who has not completed, with a neutral subject (`safety_screening.py:647-672`); no email reads the co-parent's screening. |
| Missing field / different report | **Needs remediation (indirect signal)** | The released **Legal Lens v3 PDF, delivered to both parents and the court**, prints a whole-case screening outcome: "…screened each parent separately (dates) and identified **safety factors**" vs "…identified **no** family violence or IPV factors" vs "Safety screening was not completed" (`lens_v3_html.py:118-121`; built from `any(safety_flags[a|b])` at `lens_v3.py:187`). A parent who knows their own answers can infer the co-parent's flag state, and the completion dates (`screenDates`) reveal whether/when the other parent completed. Synthetic test T4 on the parent-downloaded PDF shows the sentence present ("Safety screening was not completed (not completed); … treated as a safety case"). The paragraph correctly states no party is identified, but the inference remains. |
| Legacy v2 report sources table | **Needs remediation (legacy)** | Per-parent "Safety First screening — Received / Not received + date" rows (`lens_v2.py:161-163`) in archived v2 reports. |
| Individual report PDF | **Verified: own data only** | Prints the *requesting* parent's own screening receipt and the confirmed pathway label (`pdf_individual.py:46-49`); pathway label is case-wide and neutral. |
| Statement review / corrections | **Verified** | Synthetic T5: Parent B sees `[]` for Parent A's correction requests. |

## B2. Are IPV responses or derived safety indicators transmitted to AI? `legal_lens.py` ~line 317

- `legal_lens.py:317` is `_lens_view` — the **legacy Legal Lens v1 professional web view**. It includes `safety_screening: {a,b: public_record(...)}` (receipt metadata only: source, version, completed_at, **tier**, counts — never items; `safety_screening.py:249-253`) and `safety_declined: {a,b}`.
  - **Reaches an AI provider?** **Verified: No.** The v1 AI draft sends `rep` (the professional's report document), not the view (`legal_ai.py:80-92`, called at `legal_lens.py:413`). However `rep` contains the professional's own `risk_screening` per-category levels/notes, `fv_a_received`/`fv_b_received` and `joint_process_appropriate` → **derived safety indicators do reach Gemini / GPT-5.4-mini for legacy v1 drafting — Needs remediation.**
  - **Reaches a report?** **Yes (legacy v1 PDF):** `pdf_lens.py:467-471` prints `screening_summary()` per parent (receipt + declined state) and the `risk_screening` table. Shown to the professional and included in the legacy legal PDF/court packet for v1-format cases.
- Raw IPV item responses: **Verified: never sent to any AI** (no `LlmChat` call reads `safety_screenings` items — full enumeration in Part A §2).
- Derived indicators sent to AI today (current features): Align Assistant case brief `is_safety` + `safety_route` → GPT-5.5 (`assistant.py:127-128,208`); Parallel-plan summary `safety_flagged` + `reasons` → Claude Sonnet 5.5 (`ai_tools.py:76-83`). **Needs remediation.**
- Joint "Safety / Family Violence" subject: both parents' answers on that subject → Gemini (`joint_ai.py:68`) if such a case exists (mediator required, `server.py:411-445`). **Needs remediation / confirm unused in production (Unverified).**

## B3. Can IPV disclosures appear in professional or judicial reports?

Which exist: **Legal Lens Report v3** (current; PDF + Exhibit A; web record), **legacy Legal Lens v1 / v2** (archived versions only), **Court packet / Combined report** (merged PDF of Legal Lens + perspective reports, `court_workflow._build_bundle`), **Concise Court Summary** = `legal_summary` snapshot shown in the Judicial Portal (`court_summary_v3` for v3; legacy `court_summary` for v1/v2), **Professional Statement** (Section 12 of the merged report, `court_workflow.statement_view`), Joint Alignment Report, Individual report, Agreement, Parallel plan. "Professional Report" as a separate product does **not** exist — it is the Legal Lens Report.

| Element asked about | v3 (current) | Legacy v1/v2 | Concise Court Summary |
|---|---|---|---|
| Per-parent "Received / Not started" screening lines | **Not present** (sources table lists *assessments* only; screening is one case-wide sentence) — Verified by T4 | **Present** — v1 header `fv_a_received/fv_b_received` "Received / Not Received / Not Required" (`legal_lens.py:84-92`); v2 sources table (`lens_v2.py:163`) | **Present for legacy** (`_summary_safety.fv_received {a,b}`, `legal_lens.py:27-30`); **absent for v3** |
| Per-category risk levels (Low / Moderate-to-High) | **Not present** | **Present** — v1 `risk_screening` table (`pdf_lens.py:467`) | **Present for legacy** (`risk_screening` levels, `legal_lens.py:28`) |
| "No family-violence concern was reported" | **Variant present**: "…identified no family violence or IPV factors" / "identified safety factors" (whole-case) | v1 `safety_takeaway` free text | v3 `safety_statement` neutral; legacy `safety_takeaway` |
| Safety checkboxes | v3 prints Order-of-Referral facts (alleged / no evidence / not determined / PO status) — court-record facts, not disclosures | v1 checkboxes `fv_*` | as left |
| "Raised by" column | **Not present anywhere** (grep across all PDF/HTML builders: no match) | Not present | Not present |
| Raw IPV item answers | **Never** — `assert_export_clean` scan on every legal PDF/packet (`safety_review.py:66-77`) | Never | Never |

Professional's private review (screening items, tier, risk notes) is held in `joint_reports.safety_screenings` and `professional_reports.risk_screening`; only the legacy generators and legacy court summary carry derived parts outward.

## B4. Does the safety pathway prevent automatic progression toward agreement generation?

**Verified.** Agreement/completion routes call `_assert_joint_open(doc)` (`server.py:736,796,834`) which raises the neutral block when joint features are paused (`joint_pause.py:25-28`). Agreement drafting is professional-initiated (`server.py:705`), never triggered by a background job (no cron calls agreement code). The pathway engine only *suggests*; the professional decides whether to pause (`safety_pathway.py:1-3`). Nothing advances a case toward an agreement automatically.

## B5. Can professionals identify alignment without direct parent communication?

**Verified.** Each parent completes assessments separately; the rule-based alignment map (`joint_engine.generate_joint_report`) and Legal Lens v3 Part 2 (`lens_v3.rows`, categories aligned / partly aligned / different, confirmed by the professional) are produced from the two separate answer sets — no parent-to-parent channel is required. `parent_messages` is professional→parent only (`server.py:614`). The Communication Builder drafts messages but sending is optional and parent-controlled.

## Remediation status

**COMPLETED (earlier in this engagement, before the audit):** v3 Part 1 hides withheld answers; parents see only their own statement/corrections; judge views scoped to the referral; export wording scan on every PDF; legacy JudgeReportGuide/statement fields hidden on v3 court view.

**PROPOSED (nothing changed; awaiting approval):**
1. v3 Safety First paragraph: replace the whole-case "identified safety factors / no factors" outcome and the completion dates with a fixed neutral sentence (e.g. "Safety screening is part of this process; its content is never included.") for the parent copy, or for all copies.
2. Strip `safety_route`/`is_safety` from the Assistant brief and `safety_flagged`/`reasons` from the parallel-summary payload.
3. Sanitize or retire legacy v1 AI drafting (`risk_screening`, `fv_*`, `joint_process_appropriate`) and the legacy `court_summary` (`fv_received {a,b}`, risk levels); remove per-parent screening rows from archived v2 rendering.
4. Disable the `safety` joint subject for new cases or exclude it from AI and parent-visible comparison.
5. Confirm parent-facing agreement view (not fully traced).
6. Document provider terms; decide on Retention Engine; repair stale safety tests; require explicit publish confirmation.

## Synthetic tests run for Part B (PREVIEW, synthetic accounts, no production access)

T1 Parent B → other parent's screening responses: 403 ✔ · T2 Parent A → own item answers: 403 (professional-only) ✔ · T3 Professional → responses: 200 + access event ✔ · T4 Parent A downloads released v3 PDF: 200; contains the case-wide screening sentence (indirect signal) and "Screening answers are never included"; contains none of: "Raised by", "Family Violence Assessment Received", "Moderate-to-High", "No family-violence concern" ✔ · T5 Parent B sees no Parent A corrections ✔ · T6 Parent B can open the legal record (own party, released) ✔. Automated suites: 28 passed / 1 skipped (judicial portal, Legal Lens v3, admin menus).
