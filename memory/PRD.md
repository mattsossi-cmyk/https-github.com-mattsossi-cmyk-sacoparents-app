# SA CoParents — Product Requirements Document

History of every change: `CHANGELOG.md` (the old long PRD). Open work: `ROADMAP.md`.

## Original Problem Statement
SA CoParents is a private parent-support platform for separated / co-parenting parents preparing for mediation
or court: Self Journey and Court Ordered paths, Self / Co-Parenting / Child Needs assessments, Foundation Statement,
Parallel Parenting Option Builder, BIFF Communication Builder, joint professional reports, HIPAA / Texas HB 300
hardening, secure sharing, and an AI coach.

## Product principles (permanent)
- Safety data: the Family check-in lives only on SACOparentsAlign. SA CoParents never renders, stores, infers or
  sends those answers, and never uses them to pick a parenting path. Align links use the shared `case_id` (SA-...),
  never `align_ref`. Status is "Confirmed by SACOparentsAlign on [date]" or "See SACOparentsAlign".
- The parent picks their own path after the check-in.
- Red "In danger?" crisis strip on every signed-in screen.
- Neutral, non-adjudicative language in reports; explicit consent before sharing.
- SAST / code-review findings list is DO NOT FIX (see CHANGELOG top).
- Old inbound webhooks are OFF in code (`backend/webhook_switch.py`; only `WEBHOOKS_ENABLED=true` turns them on).
  Keep `INTEGRATION_SHARED_SECRET` (Align pull export).

## Personas
Separated parents; mediators, family attorneys and DV practitioners; coordinators / admins; HB 300 reviewers.

## Architecture
React 19 + Tailwind + shadcn/ui · FastAPI + Motor/MongoDB · fpdf2 PDFs · Resend email · Claude via Emergent LLM
key · custom JWT auth (`auth.py`).

## Journey pages
- `/journey` Journey Flow (`pages/JourneyFlow.jsx`). Step 1 opens the Self Journey guide. Parallel path = one card: Step 3 Parallel Parenting Builder.
- `/self-journey` + `/self-journey/:stepId` READING Self Journey (`pages/SelfJourney.jsx`, founder's file): public, 7 pages,
  finished-page ticks in localStorage `sacp_self_journey_done` only; Safety First page shows StartWithSafetyBanner; finish links
  comm-builder / guided summary PDF / help / court. Old guided slugs redirect to the guided URL. Home picture + door-self -> here.
  /journey-library(/:id) redirects here (old ticks `sacp_journey_library_done` merged once, then removed; JourneyLibrary.jsx deleted).
  Each page has "Print this page" (sjr-print) -> one-page print-only handout (`pages/SelfJourneyHandout.jsx/.css`, portal to body,
  3 writing lines per reflection question, disclaimer + hotlines + page URL). Browser print / Save as PDF; nothing sent anywhere.
- `/self-journey/guided/:step` guided Self Journey (`pages/selfJourney/SelfJourney.jsx` + `SelfJourneyPage.jsx`,
  API `backend/self_journey_routes.py` → collection `self_journey_progress`):
  Safety (link out to Align + the parent's own clear/concern pick) → Situation (private notes) → existing
  Self-Assessment → existing Co-Parenting Assessment → existing Child Needs forms → Foundation (approve saves into
  `/api/foundation-builder/me` fields.statement) → Mediation (private notes) → Summary (statuses only; print + /summary).
- Private notes and the safety pick appear only on the parent's own screen: never on the Summary, PDF, /summary,
  email, Align export or AI.
- Journey Guide help: `/api/journey-guide/self-journey/chat` (session_id reused), behind the AI notice. Avatar
  `/images/guide-avatar.webp` (user's heart-family logo, purple + dark blue + white) in a circle; turns 360° once per
  question; no spin in Calm Mode.

## Self Journey extras (2026-10-23)
- Awards: 4 milestones only (Self-Assessment, Co-Parenting Assessment, Foundation approved, whole journey) + certificate PDF.
- Monthly check-in: in-app only, every 30 days after the Self-Assessment, never on Safety, private (never printed/shared).
- Server PDF GET /api/self-journey/pdf: 7 sections, notes/check-ins/safety pick left out.
- Journey Guide uses the founder's system prompt and receives the parent's own safety pick.

- No reminder / progress emails to parents for Self-Assessment retakes or the Self Journey (in-app only).
- Co-Parenting report swaps joint suggestions for separate ones when the parent shared concerns (pick or safety flag).

## Privacy & wording (2026-10-24)
- Parent-facing name for the Align check-in is **Safety First** (was "Family check-in"), incl. NOT_AVAILABLE note + court checklist row (user chose).
- `components/PrivacyGuard.jsx` (founder's code) disables GA/fbq/PostHog on /self-journey, /start-with-safety, /safety-first. No trackers exist in the app.
- `components/Disclaimer.jsx` on reading + guided Self Journey, home portal, Start with Safety. ConsentGate leaves public reading/safety pages open.

## PDFs (2026-10-24)
- Every PDF page ends with "© {year} SA CoParents · sacoparentsapp.online · All rights reserved." (link to sacoparentsapp.online).
  `pdf_base.render_pdf_copyright` + a safety net wrapping fpdf2 `FPDF._render_footer` (counted per footer call, not per page:
  dry-run layout passes discard output). Non-fpdf PDFs (image certificate, static downloads) use `pdf_base.stamp_copyright_on_pdf`.
  Static files: `python backend/scripts/stamp_static_pdf_copyright.py` (idempotent). Check: `tests/test_all_pdfs_copyright.py`.

## Reading Self Journey Journey Guide (2026-10-24)
- Floating avatar button "Questions about the paths?" on /self-journey pages (`pages/selfJourneyGuide/`). 8 ready-made
  answers (on-device, nothing sent), page-aware order; signed-in (non-guest) parents can also ask the AI guide
  (topic `self-journey-read`, collection `self_journey_read_guide_chats`, session per open sheet). Header zIndex 30 keeps
  Quick Exit above the sheet. Handout print stays one page (fit-to-page zoom) with a "keep private" line + copyright.

## Guides: notice wording, path questions, read-aloud (2026-10-24)
- AI notice: `AiNoticeModal` copy by feature (`journey_guide` -> "Before you use the AI Journey Guide"; all others ->
  "Before you use the AI tools" / "Continue"). Still one acknowledgment for every tool. `openNotice(el, feature)`.
- Guided Self Journey help chat also has the 8 ready-made path questions (`readyQuestions`, noun "steps", labels
  "Before you begin"/"Step n"); on the safety path the Co-Parenting + choose answers add a safety line.
- `selfJourneyGuide/ListenButton.jsx`: device voice (Web Speech), tap-only, Stop toggle; Quick Exit + closing cancel speech.

## Listen to page, voice speed, question counts (2026-10-24)
- Reading pages: "Listen to this page" (sjr-page-listen; title, summary, sections, prompts; sentence chunks <=220 chars).
- Voice speed Slower 0.75 / Normal 0.95 / Faster 1.2, localStorage `sacp_voice_speed`, shared by all Listen buttons
  (`selfJourneyGuide/voiceSpeed.js`, `VoiceSpeed.jsx`; pickers on reading page, reading guide chat, guided chat).
- Ready-made question taps: POST /api/guide-questions/tap {question_id, where} sent via fetch with credentials omitted
  (no token/cookies); daily counters in `guide_question_tap_counts` (day, question_id, where, count only).
  Admin-only GET /api/admin/guide-questions/stats -> `components/admin/GuideQuestionsTile.jsx` on the admin dashboard,
  incl. `weekly` (8 x 7-day buckets, oldest first) drawn by `components/admin/Sparkline.jsx`.
- Read-along: page Listen reads segments (title, summary, sec-N, prompts); `useReadAlong` highlights the one being read
  (data-reading, yellow bg + purple outline) and scrollIntoView block center (auto when reduced motion).

## Confidentiality & Notice Provisions — Builder fixes (2026-10-24)
- /privacy, /privacy-policy -> /privacy-notice. Privacy Notice: Align privacy terms link (privacy-notice-align-terms),
  no-AI-training line (privacy-notice-no-ai-training); no re-acceptance.
- `AiGuardFrame`/`AiPrivacyBanner` above every AI tool; `compact` prop (smaller type on phones) used in Coach composer.
- `components/privacy/AbuseReportingNote.jsx` before Safety First in 4 places; guided safety step docks the help
  button in `.sj-footer.has-help` so it never floats over the note.

## Voice + pictures + Mental Health rename (2026-10-24)
- Voice typing: POST /api/voice/transcribe (multipart `audio`, whisper-1, language en, require_ai_notice -> 428 if not accepted). Never store audio/transcript.
  `VoiceTypeButton` (guard, onText via ref, top-center toasts, 2-minute cap, hidden without MediaRecorder). Testids: coach-voice, sjr-guide-voice, sj-chat-voice, cb-voice, biff-voice, court-inline-chat-voice / court-chat-voice, cn-chat-voice.
- Read-aloud: `utils/voice.js` voiceFor(); ListenButton sets voice/pitch; speeds Slower .75 / Normal .95 / Faster 1.2.
- Reading Self Journey STEPS have `image` (+ `imagePosition` for tall posters); PathImage falls back to the emoji. Page id `psychological` kept, title "Mental Health".
- Blank fill-in agreement: /downloads/coparent-commitment-agreement-fillable.pdf (17 pages, 223 fields).

## Private on-screen assessments + new Communication Builder (2026-10-26)
- `/assessment/:id` (`pages/Assessment.jsx`, `data/assessmentData.js`): 6 paths (self-assessment, parallel-parenting, coparenting, medical, educational, psychological = "Mental Health"). Answers live only in React state; no API/storage/AI. Only `sacp_self_journey_done` (page ids) is stored. 350ms tap guard. Results: What's going well / On your way / Areas to work on, no scores, each link shown once. Mental Health shows 988 notice. Align sharing needs role + consent; ALIGN.endpoint/uploadPage null -> downloads assessment-results.json locally.
- `/safety-first` (`pages/safetyFirst/SafetyFirstCheckin.jsx`): 28+8 questions, calm guidance + help numbers, nothing saved. `/safety-assessment` redirects there.
- `/communication-builder` (`pages/CommunicationBuilder.jsx`): on-device BIFF Write / Templates / Tone check / Reply, no AI. nav-biff, portal 'communication' key, welcome comm hotspot and `?open=comm-builder` all route there.
- Signed-in Home: welcome picture + `AssessmentsRow` (pd-assessments) in JourneyShell.
- `lib/useEscQuickExit.js`: Escape twice (<800ms) = Quick Exit on Self Journey, Safety First, assessments, builder.
- Privacy Notice v10 (backend/privacy_consent.py) -> everyone re-accepts. Old saved assessment flows left unchanged by user choice.

## Mediation print, completion celebration, favourite templates (2026-10-26)
- Assessment results: `pages/assessment/PrintSummary.jsx` print-only sheet (portal, `#amt-print-sheet`): title, parent name line, date, 3 groups, notes, footer. Opt-in checkbox `assessment-print-include-answers` adds every question + answer. Print = window.print, nothing sent.
- `pages/selfJourney/JourneyCelebration.jsx`: shown on hub (`sjr-celebration`), finish page (`sjr-finish-celebration`) and assessment results (`assessment-celebration`) once all 7 pages are done; single next step Foundation Statement -> /dashboard?open=foundation.
- Communication Builder Templates: star ready-made templates; titles only in localStorage `sacp_cbx_favourites`; '★ Favourites' chip.
- `lib/privateMarks.js` clearPrivateMarks(): Quick Exit clears sacp_self_journey_done, old library key, sacp_cbx_favourites.
- Align direct sending still OFF: user has not supplied the receive address (ALIGN.endpoint null in Assessment.jsx).

## Edition 2 Foundation Statement + Commitment Agreement (2026-10-26)
- New blank PDFs (old ones kept): `/downloads/sacoparents-foundation-statement-v2.pdf` (7 pp, Letter, scripts/build_foundation_statement_v2.py via Chromium), `/downloads/coparent-commitment-agreement-v2.pdf` (print) and `-v2-fillable.pdf` (365 fields: 266 text, 99 checkbox), both from scripts/build_commitment_agreement_v2.py (one content source).
- Agreement: new Child Wellness & Growth Provisions as sections 15-21, signatures now 22; initials not names. Foundation: Emotional wellness after Areas of Concern; Paths to growth, Activities, Smartphones before My Child's Future.
- /samples: new 'edition2' category at top + `components/FillInHelper.jsx` tap-a-question helper (no AI, data in data/fillInHelpData.js).
- User will copy these PDFs into the separate SACOparentsAlign project themselves.
- Fill-in Foundation: `/downloads/sacoparents-foundation-statement-v2-fillable.pdf` (8 pp, 174 fields) = print PDF + fields placed by colour-probe (blanks tagged class 'fx'; pdfplumber locates; reportlab fields merged under pypdf).
- Samples (made-up family E. (9), N. (13), initials): `-v2-sample.pdf` (Parent 1), `-v2-sample-parent2.pdf`, `-v2-merged-sample.pdf` (scripts/build_foundation_merge_sample.py; data in scripts/foundation_v2_sample.py). Foundation now 7 pp (tables flow).
- Align copies (text logo 'SA CoParents Align', sacoparentsalign.com): sacoparentsalign-foundation-statement-v2(.pdf|-fillable.pdf), sacoparentsalign-commitment-agreement-v2(.pdf|-fillable.pdf). Not listed on /samples.
- In-app Foundation builder dialog: 'How do I fill this in?' toggle (foundation-help-toggle) shows FillInHelper with 'This statement' topic. child_info label now initials (both foundation_builder_content.json copies).
- Total Foundation Statement examples (Edition 2 card list on /samples): `sacoparents-foundation-statement-example-father|mother(.pdf|.docx)`, blank `sacoparents-foundation-statement-father-blank(.pdf|.docx)`, Align copies `sacoparentsalign-foundation-statement-example-father|mother(.pdf|.docx)` (not listed on /samples). Built by scripts/build_foundation_examples.py (source: scripts/assets/foundation_examples/father_original.docx; mother text in MOTHER dict). 8 pp each, 117 boxes (blank 129). No real names or case details; private family copies deleted 2026-10-26.
- New Foundation sections everywhere (v2 print/fill/samples/Align, supplement, examples): "Therapy and School Counselor" (after Emotional Wellness) and "Classes, Support Groups and Events for Parents" (after Activities). v2 now 8 pp, 233 fields.
- Commitment Agreement example: `coparent-commitment-agreement-v2-example.pdf` (23 pp) = build_example() in build_commitment_agreement_v2.py with scripts/agreement_v2_example.py (father = Parent 1, mother = Parent 2; overnights, calls, school = To be decided). Print/fill-in agreement unchanged (24 pp, 365 fields).
- Mom & Dad Foundation Statements section (user-supplied design, fs- CSS) inside the in-app Foundation Statement step (FoundationStatementView → components/foundation/MomDadStatements.jsx, ParentStatementCard.jsx, lib/parentStatement.js). Initials, 8 questions (adds wellness/therapy + classes/events), preview, Copy, Print/Save PDF, Clear; nothing saved.
- Card helper built 2026-10-27: ready answers, wording helper chat (saved to own account; topic foundation-card), Listen + Talk (auto-sends when the parent stops talking). Align Downloads section on /samples.

## Own Foundation Statement + finish/share (2026-10-27, PREVIEW ONLY)
- Banners on /self-journey + /self-journey/complete (FoundationBanner, useFoundationStatus; GET /api/foundation-status/me, PUT /api/case-role/me). Labels from own role only; same role as co-parent -> "your".
- Foundation page renders only the parent's own Mom or Dad card (MomDadStatements); no role/duplicate -> pick first, no card. /case-settings = role card only (requireRealUser).
- Finished = marked finished + not empty (statement_status in foundation_builder_routes.py, reused by court_checklist.py). Share with Align (foundation_align_share.py) shown after finished; sending OFF (409) until Align's confirmed body is added. Draft privacy wording: memory/drafts/privacy_notice_foundation_align_share.md (unpublished).
- Blank mother/father PDFs+Word for both brands built (`sacoparents[align]-foundation-statement-mother|father-blank`); Mother's Blank tile on /samples. Align copies still not listed on /samples.
- Tests: backend/tests/test_iter180..183_*.py; state helper backend/tests/iter181_state.py (restore resets roles + un-finishes).

## Test accounts
See `test_credentials.md`.

## Print-friendly blank statements (2026-10-27)
- `sacoparents-foundation-statement-mother|father-print.pdf` (8 pp, black & white, grey hand-writing lines, no typing boxes) from `scripts/build_foundation_print_bw.py` (reuses blank_html + supplement_html). Not yet listed on /samples.
- Combined `sacoparents-foundation-statements-mother-then-father.pdf` (16 pp: mother blank then father blank, 258 typing boxes, fields renamed mother_/father_ so they don't mirror). Built ad hoc with pypdf from the two blank PDFs; rebuild after regenerating the blanks.
- Save and share (2026-10-27, built, backend tests 21 passed; UI not yet browser-tested): `backend/foundation_card_routes.py` (collection
  `foundation_cards`; GET/PUT/DELETE /api/foundation-card/me, GET /me/align-preview, POST /me/share), shared `deliver()` in
  foundation_align_share.py records `shared_from` card|builder (last send replaces the other). Frontend: lib/useSavedCard.js,
  CardSaveShare.jsx, CardSharePreview.jsx (dialog), AlignCodeBox `prefix`. Privacy Notice v13 (re-accept). Samples: combined + 2 print tiles.
- Card titles now "Mother's / Father's Foundation Statement" (lib/parentStatement.js TITLE; testids still mom/dad).
- PENDING (waiting for user's HTML file, not yet attached; user gave a local C:\ path): rebuild the Father's statement from
  father-foundation-statement.html. Decisions: fathers get the new statement, mothers keep today's card; sharing with co-parent
  ALLOWED (parent chooses); keep Save and share with Align; autosave to account; Download my information includes it; 1-5 children;
  Sign statement step (tick + full name + date/time, edit removes signature); Print/Save as PDF 8-page US Letter, no cut-off text;
  page 6 "My Commitment"; keep "not itself a legal agreement or court order" note; remove Fill Sample + Mother/Father tabs.
- Approved next (not built): Save and share button on the in-app own card (save -> preview of what is sent -> one tap confirm -> finished + share; sending still OFF), blank Commitment Agreement (one shared form) tile beside the blank Mother/Father tiles. Align joint test: secure card skipped twice.

## Align case-update (2026-10-27)
- Contract: memory/drafts/align_case_update_contract.md. Parent enters own Align invitation code (encrypted). Sending OFF. Who-sees: private to the parent on Align until they include it.

## Joint Co-Parenting Agreement per handover PDF + Father/Mother statements (2026-10-28, PREVIEW ONLY)
- Source of truth for agreement sections: backend/agreement_sections.py (16 sections incl. schedule, holidays, decisions,
  education, healthcare, communication, expenses, relocation, disputes). Server sends `sections` + `versionHash` with the
  agreement; coparenting-agreement.html renders them (JS buildSections only for ?demo=1).
- agreement_logic: every accept/propose/use_option = new numbered version + approvals cleared; notes and section comments
  (action `comment`) don't. use_option: co-parent's answer = agreed by both; own answer = co-parent must accept.
  Approve = `sign {name, version}` (version required, must match) storing name/at/version/SHA-256 of version_text;
  both same hash -> in_effect (locked) + finalHash. can_withdraw = draft and no history.
- PDFs (backend/foundation_pdf.py, reportlab + pdf_base.stamp_copyright_on_pdf): GET /api/coparenting-agreement/final.pdf
  (locked only), GET /api/foundation-statement/pdf (own). Labels: backend/foundation_statement_layout.json from
  `python scripts/extract_statement_layout.py` (re-run after changing either statement HTML).
- Hold: saved per case in agreement_holds (no user id), log agreement_hold_log; admin list/clear
  /api/coparenting-agreement/holds[/{case_id}/clear]; only a flag newer than the clear re-holds.
- Statements (both HTML files): new proposals sheet (sched_regular, sched_exchanges, holidays_plan, decision_making,
  expenses_plan, relocation_notice_days, relocation_plan; all in SHARED_FIELDS); embedded mode = one section at a time
  (Back/Next + progress). Static PDFs rebuilt (15 pp) + stamped.
- Signed statement card (SignedStatementActions): Print, Download PDF, Share with Align (statement_align_routes.py:
  proposals only, own Align code, OFF while ALIGN_CASE_UPDATE_ENABLED=false), agreement CTA (start / add my answers /
  open / waiting / hold). Agreement page: "Add my answers" banner, watermark "DRAFT – not legally binding", section pills
  and comments, approvals with fingerprint, final PDF bar + court-approval/attorney-or-mediator note.
- Agreement names come from the account name (not the private statement). Privacy Notice v16.
- Tests: test_agreement_logic (26), tests/test_foundation_agreement_iter182.py (20), tests/test_agreement_versioning_iter183.py (14),
  test_privacy_consent (11). Report: test_reports/iteration_183.json (all passed).
- Deviation to confirm with user: Create Our Agreement also needs the creating parent's signed statement (answers come from it).

## Signing, amendments, open-topics note, safe export (2026-10-28, PREVIEW ONLY)
- Topic = one agreement section. Signed agreement = matched topic clauses + count note only (no open topic names).
  Mediator outcome is entered by a parent and signed by both as an amendment; original stays locked; combined PDF.
- Count note also on dashboard home + /self-journey banner (OpenTopicsNote.jsx; signed agreement only, hidden on Hold).
- Download My Information excludes all safety material (account_export.py: clean/_safety_row/drop_safety_turns).
- Five fixed notifications in agreement_logic.py (READY, CO_SIGNED, CHANGED, SIGNED, AMEND_READY).
- Test helper: `python backend/tests/ui_setup_iter187.py ready|open|signed|reset` (SA-AGR-TEST01, parent3=mother, parent4=father).
- Reports: test_reports/iteration_187.json, iteration_188.json, iteration_189.json.

## Statement lock + agreement history (2026-10-28, PREVIEW ONLY)
- Signed Foundation Statement is read-only; "Edit and re-sign" removes the signature right away; server 409 guard on
  changed answers while signed. Agreement history timeline on the agreement page, Hold signed view and final PDF.
- Align preview send: still NOT run. User skipped the secure card on 2026-10-28 (PREVIEW_ENDPOINT still text; MOTHER_TOKEN,
  FATHER_TOKEN missing). scripts/preview_submit_test.py sends made-up TEST proposals only.

## Agreement change note + mediator handout (2026-10-28, PREVIEW ONLY)
- Change note on the Signatures sheet for a parent asked to sign again (since the version they signed; never who changed it).
- Mediator handout PDF (only "needs a mediator" topics, open questions, note lines, Find a Professional, support contacts).
- Align preview send: still NOT run; user skipped the secure card again (2026-10-28).

## Self Journey 4 pages + new Safety First check-in + amendment reminders (2026-10-28, iteration 193)
- /self-journey (pages/SelfJourney.jsx STEPS) = Self Assessment (10) · Safety First (10) · Parallel Parenting (9) · Co-Parenting (10)
  = about 39 min, progress "N of 4". Medical, Educational, Mental Health removed from the Self Journey only (court path keeps
  them via portal/childNeeds). Folded in: "Caring for yourself" + 988 (Self Assessment), "Protecting your child" (Parallel),
  "How children may react" + "Health and school across two homes" (Co-Parenting). Old ticks for medical/educational/
  psychological are ignored (percentage out of 4). /self-journey/{medical,educational,psychological} and
  /assessment/{medical,educational,psychological} redirect to /self-journey. assessmentData.js has 3 assessments.
- Home Assessments row = 4 buttons. Dashboard Self Journey: ring counts 2 assessments, steps list 5 (no Child's Needs),
  JourneyFlow has no Child's Needs card; Journey Summary PDF "of 2 assessments"; certificate 5 steps.
- /safety-first rebuilt (SafetyFirstCheckin + SafetyIntro + SafetyChrome + SafetyResult): same 36 questions/scoring, never saved;
  "Change my answer" on the high-concern overlay clears that Yes. ListenButton now uses icons (no emoji).
- Amendment reminders (amendment_reminders.py, daily inside sa-reassess-reminder cron): once per amendment after 7 days waiting,
  both parents in-app + email, neutral wording, skipped on Hold. coparenting_agreements.amend_ready / amend_reminded.
- ALIGN.endpoint stays null (user: don't ask for Align address/tokens until they say SACOparentsAlign is ready).
- Agreement already covers (no new topics added): Healthcare = emergencies (+ hours to tell), routine care results, doctors +
  records access, counseling; Education = school records/IEPs/portal access, day-to-day homework, deadlines, school counselor.
  Not covered: medicines between homes, scheduling/telling about upcoming appointments, choosing doctors, school message lists,
  conferences, 504 plans / attending IEP-504 meetings.



## From Alignment to Agreement (2026-10-28, iterations 194–195, preview only, not yet published)
- User's package "sacoparents-sharing (5).zip" merged: new parts only; current agreement rules kept (hold, mediator
  topics, locked clauses, amendments, history). Package agreement_logic/routes NOT copied (older version).
- /alignment-to-agreement (CoParentingAgreementRoute stepOnly) + start card on /coparenting-agreement (AgreementStartCard):
  states first / both / add / finish / open; Skip -> /self-journey; Share preview dialog "Share and continue".
- The first parent can create alone; the co-parent adds proposals later. Still required: case safety check + own Self
  Journey + own signed statement; Safety Hold blocks.
- Readiness API: step (finish_statement|create|add_mine|open_agreement), myShared, coParentShared, agreementStatus,
  needsResponse. It never says whether the co-parent started/finished/signed their private statement (coParentSigned and
  coParentSelfJourney removed).
- Statement page after signing: "Next: From Alignment to Agreement (optional)" + Continue. Self Journey card button is
  step-aware (Create / Add My Proposals / Open + note). Finish page banner = "Prepare your Foundation Statement".
- Print: agreement sections run on, one header, signatures on a new page; wet-sign keeps its grid in print (all 3 HTMLs).


## Health & school points + proposal reminder (2026-10-28, iteration 196 / report iteration_195, published)
- New shared statement checkboxes (both statements + agreement): med_doctors, med_medicines (Healthcare); school_messages,
  school_conferences, school_iep504 (Education). Wording in agreement_sections.CHECK_TEXT and the statement HTMLs.
  "Upcoming appointments" not chosen. Signed agreements don't gain them (locked); drafts get them on the next share.
  Layout JSON + blank/sample PDFs regenerated (joint sample now 6 pages).
- Proposal reminder (amendment_reminders.send_proposal_reminders, daily cron): once, 7 days after started_at, to the one
  parent who hasn't shared, in-app + email, link /alignment-to-agreement, skipped on hold. Only agreements created after
  this change have started_at (older drafts are not reminded).

## Shimmer voice + Self Journey video tiles (2026-10-28, report iteration_196, preview only)
- POST /api/read-aloud/speak (read_aloud_routes.py): OpenAI TTS tts-1 "shimmer" via EMERGENT_LLM_KEY; public; ≤1500 chars;
  memory cache only (nothing saved); 60 new texts/visitor/10 min + 600 overall.
- ListenButton `cloud` prop → Shimmer (falls back to device voice for the rest if a part fails). Used for chat box answers
  (GuideSheet, guided SelfJourney chat, portal GuideChat) and "Listen to this page" on the 4 pages. Private texts
  (ParentStatementCard, AbuseReportingNote) stay on the device voice.
- "Watch first" tile above each page title: /videos/self-journey/<id>.mp4 (+ -poster.jpg, .vtt captions), 31–36 s, photo

## Results read aloud + video ticks (2026-10-28, report iteration_197)
- "Listen to my results" on the 3 assessment results pages (Shimmer, highlight follows each row; on-screen note says the
  words go to the reading voice only, never saved). Safety First result: "Listen to my result" on the phone's own voice
  only (never sent). read_aloud _clean speaks 988 / 911 / 1-800-799-7233 / 88788 digit by digit.
- Hub cards show "✓ Video watched" once the page's video plays to the end (or within 2 s); key sacp_self_journey_videos
  (device only), cleared by Clear progress and Quick Exit.

## Agreement notices (2026-10-29, preview only)
- Every Co-Parenting Agreement PDF (foundation_pdf.AGREEMENT_NOTICES + SAFETY_LINE) and the agreement page
  (coparenting-agreement.html NOTICES_HTML, testids agreement-notices / agreement-safety-line) show, under the unchanged
  legal notice: both approve / differences aren't agreements; statements stay private; not legal advice; safety line
  (911, 1-800-799-7233, text START to 88788, 988). Sample PDF rebuilt (6 pages).


  with slow zoom + Shimmer narration. Built by scripts/build_self_journey_videos.py (imageio-ffmpeg; sources in
  scripts/self_journey_video_sources). Old ipv-assessment-intro / comm-style-reflection videos no longer used there.


## How It Works video on the parent dashboard (2026-06)
- Founder's silent slideshow (scripts/video_sources/how-it-works-source.mp4) now has the founder's script read word
  for word in Shimmer (tts-1-hd, 0.95). Each paragraph plays over its matching slide; slides are held on their still
  frame where the voice needs longer (privacy slide ~76s); the unnarrated "Start at the website" slide shortened to 4s.
  Output 3:46: frontend/public/videos/how-it-works.mp4 + .vtt (captions, off until the parent taps CC) + -poster.jpg.
  Rebuild: python scripts/build_how_it_works_video.py (TTS clips cached in /tmp/how_it_works_clips).
- "How it works" card (pages/portal/home/HowItWorksCard.jsx, testid pd-how-it-works) sits at the very top of the
  parent home (JourneyShell door view), signed-in non-guest users only. Never autoplays.
- Self-tested: Whisper transcript matched the script; captions/scene sync checked; 390px + desktop screenshots.


## How It Works v2 + Kindle books (2026-06)
- Video now 3:50: opens on the founder's soccer/San Antonio picture (scripts/video_sources/how-it-works-opening.png,
  gentle zoom) with the welcome line; that picture is also the poster. Title + website slides are silent 3.5s each.
  Two new slides (Foundation Statement, SA CoParents Align) drawn by scripts/build_how_it_works_slides.py on the real
  slide background sit before "Review & share". Rebuild: slides script, then build_how_it_works_video.py.
- Watched tick saved on the account + one-tap sending: backend/how_it_works_routes.py (collection how_it_works,
  unique user_id). GET /api/how-it-works/me, POST /watched, POST /send (in-app notice to the co-parent on the joint
  case, link /how-it-works, once per 24h atomic, 403 neutral during Safety Hold via foundation_hookup.readiness;
  parents with no case are on hold if their own safety check flagged). Share link = phone share menu / copy link.
  Both sending options hidden during a Safety Hold.
- Public watch page /how-it-works (pages/HowItWorksWatch.jsx): video, Get started, books, Quick Exit, crisis strip.
- Kindle links (frontend/.env REACT_APP_AIA_BOOK_URL, REACT_APP_AIA_WORKBOOK_URL) via components/books/AlignmentBooks:
  dashboard (pd-books, below How it works), signed-out home (home-books), agreement start (agreement-books), Court
  Ordered resources (aia-book / aia-workbook), watch page. Workbook URL given by user shares the book's ASIN B0HMZZ687N.
- Tested: /app/test_reports/iteration_198.json (backend 100%, frontend 100%); fixed atomic send + single-column books.


## How It Works v3: link preview, chapters, co-parent watched note (2026-06)
- Shared link is now /how-it-works.html (frontend/public/how-it-works.html): OG/Twitter tags with the soccer picture
  (/images/how-it-works-og.jpg, 1200x630) and a short description, then forwards to /how-it-works. Site index.html
  OG tags unchanged. In-app notice still links /how-it-works.
- Chapters (Privacy, Foundation Statement, Safety) under the player on the card and watch page; times come from
  frontend/src/components/howItWorks/chapters.json, rewritten by scripts/build_how_it_works_video.py on each build.
- GET /api/how-it-works/me adds coparent_watched (I sent it and they finished) and coparent_sent (they sent it to me);
  both off during a Safety Hold. First finish (atomic) notifies the sender in-app: "Your co-parent watched the “How it
  works” video you sent." Card + watch page show the neutral notes (HowItWorksNotes.jsx); the watch page saves a
  signed-in parent's finish too.
- Workbook link now https://www.amazon.com/gp/product/B0HMZZ687N?storeType=ebooks (still the book's ASIN).
- Tested: /app/test_reports/iteration_199.json (backend 13/13, frontend 100%). Not yet published.


## How It Works v4: six chapters + live video fix (2026-06)
- Chapters now: Pick your path, Assessments, Privacy, Calmer messages, Foundation Statement, Safety (chapters.json).
- Live bug: a deploy captured /videos/how-it-works.mp4 mid-encode (5.5 MB, no moov atom -> won't play). The build
  script now encodes to videos/.how-it-works.partial.mp4 and os.replace()s it in when complete. Never deploy while
  the build script runs. Redeploy queued with the complete 12,593,743-byte file.
- Live host serves .vtt as application/octet-stream; HowItWorksVideo now fetches the VTT and uses a text/vtt blob URL
  for the captions track (verified 48 cues load).


## How It Works v5: resume + live loop fix (2026-06)
- Resume: POST /api/how-it-works/position {seconds 0..600} saves where the parent stopped (on pause, every 15s,
  on leaving the page; 0 when finished); GET /me returns position. HowItWorksVideo shows ResumePrompt ("Welcome back.
  You stopped at m:ss" + Resume / Start over) when position > 5s and not in the last 5s. Shared hook
  components/howItWorks/useHowItWorksStatus.js (card + watch page). Signed-out visitors: nothing saved.
- Live loop fix: the live host serves /x from public/x.html, so /how-it-works.html shadowed the /how-it-works route
  and reloaded forever. Share page renamed to public/how-it-works-video.html (shared link); /how-it-works.html now
  redirects in React. See memory/learnings.md. Pre-existing: public/foundation-statement.html shadows the
  /foundation-statement route on full page loads live (not changed; user to decide).
- Live video check: live mp4 byte-identical to preview (12,593,743 bytes, 3:50, decodes cleanly), VTT identical,
  OG image + poster 200. Tested: /app/test_reports/iteration_200.json (backend 21/21) + near-end fix self-tested.

## Court Ordered button picture (2026-06)
- Home "Pick your path" Court Ordered button art (frontend/public/images/path-art-court.webp, 216x162) is now a crop of
  the founder's Bexar County Courthouse courtroom photo (original kept at scripts/video_sources/bexar-county-courthouse.webp).
  The Court-Ordered Path page artwork is unchanged (user chose the button only). Not yet published.

## How it works card for everyone (2026-06)
- JourneyShell door view renders <HowItWorksCard guest={!user || user.is_guest}/> for all visitors: signed-in parents,
  demo-mode guests and signed-out visitors. guest=true hides sending (Send to co-parent / Share link) and the
  co-parent notes; signed-out visitors save nothing (GET /me 401). Verified in preview (signed-out + demo). Publish queued.


## 30-minute Self Journey (2026-11-01, publish queued)
- /self-journey = founder's 8-step journey (pages/selfJourney30/). Old /self-journey/:step, /self-journey/guided[/:step],
  /journey-library all redirect there. Signed-in (or auto guest) only; consent screen applies.
- Safety step embeds today's 36-question Safety First (answers never saved); concern = any "yes" in part 1. Co-parenting
  step opens today's 9-question assessment. Shows ~40 min until the founder sends the shorter checks (then set STEPS min).
- Child needs: short forms (pages/selfJourney30/childNeedsShort.js); full Medical/Educational/Mental Health stay in Court path.
- Backend backend/self_journey.py: GET/PUT/DELETE /api/self-journey/{user_id}, owner only, collection self_journeys.
  First concern stamps concern_at (a retake never removes it) and latches Safety Hold on the parent's cases;
  locked=true -> safety pathway (own flag or case hold), neutral wording. Export strips safety, concern_at, "Safety" tag.
- Pending from founder: shorter safety check + shorter co-parenting assessment.

## Sign-in gate, demo preview, admin Safety screen (2026-11-01, publish queued)
- /self-journey: ProtectedRoute requireRealUser (signed-out -> /login?redirect=, login shows "Sign in to continue").
  Guest/demo = read-only preview (fieldset disabled, no saves, safety step says sign in); API 403 for guests.
- /admin/safety (admin email allowlist): active holds (clear, reason required -> agreement_hold_log), flagged parents
  (lift, reason required -> safety_flag_lifts; resets Self Journey safety to "none"), action log. Guests left out.
  Admin lift counts only for flags raised before it (safety_gate.lifted_by_admin; hold latch honours it too).
- Old guided Self Journey progress NOT carried over (user chose "Everyone starts fresh"); count on /admin/accounts.
- Branching safety check: founder's draft PDF under review by safety advisor; NOT built. Safety step still 36 questions.

## Branching safety check, reviews, short co-parenting, neutral wording (2026-11-01, publish queued)
- Branching check (backend/safety_branching.py = single source of questions, branching and tiers; UI in
  pages/selfJourney30/branching/). Admin switch branching_safety, default ON (founder: approved as written).
  Green -> clear (answers not stored); amber -> state "review" (safety pathway in UI, no hold) + safety_reviews pending;
  red -> concern + concern_at + Safety Hold + review "open". Retake never clears a pending review or a concern.
- /admin/safety: reviews card (answers, note, safe contact; Move / Keep / Mark reviewed, note required, logged),
  settings card (branching_safety, short_coparenting), action log includes reviews + setting changes.
- Short co-parenting check: 10 verbatim questions from the 67-question assessment (one per section), saved into
  cp_assessments + report; min 8 of 10 answers (user's choice 2026-11-02). Admin switch short_coparenting default OFF until the founder approves.
- Neutral wording: every parent sees "Your path: structured co-parenting"; same close screen + help numbers for all.
- /me/export now skips safety_assessments; account deletion removes safety_reviews.

## Safety follow-ups (2026-11-02, publish queued)
- C6 combo (superseded 2026-11-02 below): C6 "Yes" counted as one of the three recent ambers.
- Gate "Not now, I'll come back later": nothing saved, nothing sent; next screen says how to return (dashboard ->
  Self Journey under "Pick your path"). No reminders.
- Amber == green on every parent screen after the check (coop offered, same notes); only reviewers see amber.
  In-check differences are answer-driven: follow-ups, Context X1-X3, and E2 (amber/red only, founder's choice).
- /admin/safety + hold list/clear now NAMED SAFETY REVIEWERS only (backend/safety_reviewers.py; admins manage at
  /admin/safety-reviewers). Production starts with NO reviewers: the owner must add themselves first.
- Support export: POST /api/admin/safety/export (identity tick + how, logged) -> PDF (backend/safety_export_pdf.py).
  Privacy note tells parents to ask support (mattsossi@bsossi.com).
- Account deletion de-identifies safety_reviews / flag lifts / export log (decisions kept, answers removed).
- Short co-parenting check remains OFF.

## Owner-only reviewers, waiting count, C6 confirmed, short check ready (2026-11-02, iteration_206, preview only)
- C6 combo (PDF author confirmed): Red = 3+ recent amber answers NOT counting C6, together with C6 "Yes" or C10
  "In the last 12 months". C6 + 2 others = amber; C6 + 3 others = red (safety_branching.score).
- Reviewer list: admins can view; only SAFETY_REVIEWER_OWNER (backend/.env, mattsossi@bsossi.com, recommended by
  agent because user asked "what do you recommend?") can add/remove (403 otherwise; unset = nobody). GET returns can_manage.
  /admin/safety-reviewers hides the form + Remove buttons for non-owners; Changes log shows last 10 + "Show all".
- GET /api/admin/safety/waiting (named reviewers only) -> {amber_waiting} = pending reviews; /admin pill
  "Amber reviews waiting: N" (SafetyWaitingPill, count only, hidden for non-reviewers). Admin header pills now flex-wrap.
- Short check: MIN_ANSWERS 8 of 10; /admin/safety settings card has "Review the 10 questions" (ShortCheckPreview,
  by section). Switch still OFF; founder to approve before turning on.
- Tests: backend/tests/test_iter210_reviewers_export_c6.py (updated), test_iter211_owner_waiting.py; 63+ passed.

## Reviewer alerts, follow-up notes, 24h waiting, backup reviewer, C6 back to strict (2026-11-02, iteration_207, preview only)
- C6 combo is the STRICTER reading again (founder's final choice): C6 "Yes" counts as one of the three recent ambers,
  so C6 Yes + 2 other recent ambers = red. Supersedes the "C6 doesn't count" entry above.
- Reviewer email alerts: every new amber OR red review (not green) -> BackgroundTask notify_reviewers
  (backend/safety_review_alerts.py) emails each named reviewer "A safety review is waiting." (send_safety_review_waiting;
  no names/answers/tier; link PUBLIC_APP_URL/admin/safety). Counts-only log safety_review_alerts. Switch review_emails
  (journey settings, default ON; parents never get it: parent_config returns only branching_safety + short_coparenting).
  PREVIEW review_emails is OFF so tests don't email the owner. BLOCKER: RESEND_API_KEY (shared live slot) is rejected
  by Resend ("API key is invalid") -> no app email is delivered anywhere until the key is replaced.
- /admin/safety: each waiting/open review shows "Waiting X" and rows past 24h get an orange border + cream background +
  "over 24 hours". GET /admin/safety/waiting -> {amber_waiting, over_24h}; dashboard pill shows "N over 24 hours".
- Follow-up notes: POST /admin/safety/reviews/{id}/notes (reviewers, 5-500 chars, any status; no edit/delete) ->
  safety_review_notes {note_id, review_id, at, by, text}; shown on waiting reviews and the new "Decided reviews" card
  (last 30); action log "Follow-up note added". Not in Download my data (SAFETY_COLLECTIONS) or the parent's safety PDF.
- Backup reviewer: owner adds more reviewers; list shows Owner / Backup reviewer badges + "no backup yet" hint.
- Short check (still OFF): Therapy s7q6 offers "Not applicable" = counts as answered toward 8 of 10, not saved as a score.
- Preview data never reaches live: preview uses its own local MongoDB; startup only seeds help services + 2 demo court
  keys (no users). Admin-only manual "seed demo case" endpoint exists but runs only if clicked.
- Tests: test_iter212_alerts_notes.py, test_iter213_confirm.py + iter202/203/209/210/211 -> 73 passed, 1 skipped.

## Managed email, test alert, red 24h escalation, alerts first (2026-11-02, publish queued)
- All app email now goes through Emergent-managed email (email_service._send -> integrations proxy, EMERGENT_EMAIL_KEY,
  guardrail email_guard.assert_safe_email). Old Resend key no longer used.
- /admin/safety "Send me a test alert" (TestAlertButton, POST /api/admin/safety/test-alert): signed-in reviewer's own
  email only, once a minute. Owner's real test alert confirmed received by the user (2026-11-02).
- Red review open > 24h: one second alert per case (escalated_at claim) to backup reviewers, or the owner if none.
  Runs hourly inside the align-live-check cron (5-cron limit). Preview cron fire seen at 13:00 (skipped: preview review_emails OFF).
- Safety alerts go first (user's choice): safety sends pass priority=True (pause low-priority mail 120s, retry 429 after
  2/5/10/20s). Any 429 -> EmailRateLimited + low-priority pause 300s. Survey sweeps send in a worker thread, 3s apart,
  wait while paused, stop the batch on a rate limit (next sweep retries).
- Live note: the owner must add themselves (and a backup) at /admin/safety-reviewers on the live site; with no named
  reviewers, new-review alerts go to nobody (escalation still falls back to the owner).
- Tests: test_iter214_escalation_test_alert.py, test_iter215_alerts_first.py; iter202-215 -> 122 passed, 1 skipped.

## Policy pages update (2026-11-28, publish queued)
- User's file "emergent-instructions-policy-pages.md". Step 0 answers: typed text only (wording A); passwords bcrypt
  "stored hashed"; Align can get the step-by-step statement, the Mother's/Father's card, and signed-statement proposals,
  only on "Share with Align" (sending OFF today); AI = OpenAI + Anthropic (list in Terms §6 matches code); Mediation
  Summary / Agreement Draft / Improvement plan still exist; backups (Emergent support): hourly+daily 7 days, weekly 4 weeks,
  monthly/yearly up to 12 months (lib/proVisibility BACKUP_PERIODS).
- User choices: their wording with SAFETY lines corrected (Self Journey safety answers needing review kept in SA CoParents
  for named reviewers only; SAFETY_REVIEW_LINE), backups explained per period, everyone re-accepts (v17), publish.
- /terms v2.0 (pages/legal/LegalLayout.jsx shared frame, POLICY_DATE), /legal-requests (pages/LegalRequests.jsx, open path
  in ConsentGate), /what-professionals-see v2.0 (Align section, court link, ASSESSMENT_TABLE stacked on mobile; row ids kept
  for in-app #links), Privacy Notice: date, hashed, child info A, safety-review sentence, Mother's/Father's card share
  corrected, backup periods, new §6 legal requests, §7 contact, id="your-rights" on §5 heading.
- Footers: AppFooter, GlobalCopyright, portal footer and /legacy Landing have Terms of Service, What professionals can see,
  Legal requests. /delete-account Align note. "Terms of Use" labels -> "Terms of Service".
- "SACOparentsAlign" -> "SA CoParents Align" everywhere (frontend, backend strings/PDF text, tests).
- Left as is (user said leave the rest; flagged): Privacy §3 says Self Journey assessments work only on screen, §5 says the
  Mom or Dad card is never saved (the card autosaves).
- Pre-existing failing tests (stale pins): test_align_safety_step.py x2, test_align_share.py::test_privacy_notice_describes_the_sharing.
- Report: test_reports/iteration_208.json (frontend 100%).

## 20-Second Challenge preview file (2026-11-28) — preview only, NOT in the app yet
- User pasted their Playwright script (tests/test_flow.py) and chose "Just the preview file".
- /app/previews/20-second-challenge/: 20-second-challenge-preview.html (self-contained, no external assets, no storage,
  no network), tests/test_flow.py (user's script, unchanged), screenshots/. Result: 65/65 passed.
- Copy for phone review: frontend/public/previews/20-second-challenge-preview.html (keep both copies in sync).
- Pod note: script launches channel="chrome"; pod has Debian chromium, so /opt/google/chrome/chrome symlinks to
  /usr/lib/chromium/chromium (pod-only, not part of the app).
- User also chose: "Count how often it's used" (anonymous open count) and "Everyone, including guests" — these apply
  when the challenge is built into the app; the preview file cannot count because the script forbids any network call.
- Real-app placement: JourneyShell doorButtons (Self Journey, Court Ordered Path, Communication Builder) -> add tile after
  Communication Builder; final button should open the real Communication Builder (onOpenCommBuilder).
- 2026-11-28 update: the challenge is for sacoparents.com (Wix Studio), NOT the app. Public app copy removed
  (frontend/public/previews deleted) so the app is unchanged since the policy-pages publish; no republish needed.
  The file now runs in two modes: standalone (local views, user's 65 checks pass) and inside a Wix "Embed code" box
  (window.parent !== window): tiles/final buttons open sacoparents.com /self-journey, /court-ordered-path,
  /communication-builder and home in a new tab; Quick Exit opens a neutral tab and empties the box; help-line links
  target _blank. User chose embed code only, with no page code. tests/test_wix_embed.py (Wix sandbox flags) 14/14.
  Box heights needed: about 930px at 360 wide, 871px at 390, 821px at 430, 806px at 560 or wider.
- 2026-12-04: full Wix code block given to the user in chat; both test sets re-run (65/65, 14/14); the three
  sacoparents.com link pages confirmed to exist. User then asked for a download link, so TEMPORARY files were added to the
  app's preview only: frontend/public/previews/20-second-challenge.txt (byte-identical copy) and get-challenge.html
  (Download / Copy the code / Open, all built from the .txt). It must stay .txt: the preview CDN appends a bot-check
  script to every text/html response, which would end up in the user's Wix code. Checked: download and clipboard are
  byte-identical to the tested file. REMOVE frontend/public/previews before any app publish, or once the user has the file.
- 2026-12-04 (later): challenge REBUILT as an interactive version (same file, v1 is in git history). Still Wix-only, app untouched.
  User choices: one box under "What brings you here today?"; the user's OWN photos (links to come); one scenario (late-pickup
  text); pause first then choose; reply 2 = Neutral on the meter.
  Flow: banner -> 1 text + 20s pause (auto-starts, "Skip the pause") then 3 replies -> 2 two futures -> 3 Conflict Impact Meter
  -> 4 What's next (Communication Builder /communication-builder, Self Journey /self-journey, Mediation /mediation) + Safety
  First (/safety-first) on banner, screen 4 and footer. All four pages confirmed to exist. Links are real <a target=_blank>.
  Photos: PHOTOS object at the top of the script (banner, reactive, proactive, communication, strengths, agreement). Empty =
  marked space in the standalone preview, left out entirely inside Wix. SCENARIOS array picks by local day number, so adding
  entries starts the daily rotation. Nothing saved, no network calls (photo links, once added, load from Wix).
  Wording I added (user to approve): "Skip the pause", "Your reply", the three lean lines, "Your reply leans here", "Possible
  outcomes, not guaranteed results.", Lower/Medium/Higher, "Try another reply", "Try the challenge again", "Chosen", and the
  safety note "Experiencing threats, coercive control or family violence? You do not need to engage with the other parent. /
  Start with Safety First". Reused from v1: "Pause. Reflect. Think about your child."
  Tests: tests/test_flow.py 101/101, tests/test_wix_embed.py 21/21 (simulated Wix sandbox, NOT live Wix).
  Box heights with photos: phones ~1080, tablet ~950, desktop ~850. Without photos: ~990 / ~860 / ~740.
  NOT done: other 29 scenarios, usage counting, marketing campaign items. Temp download copy (.txt) updated to this version.
- 2026-12-04 (later still): "Write Your Own" added to the Wix challenge (user confirmed after I checked, because they had
  said not to act on suggestion chips). User ticked ALL placements and BOTH result options, so I combined them:
  challenge is now 5 steps (1 text+pause+choices, 2 futures, 3 meter, 4 write your own, 5 what's next).
  Step 4: text box (240 chars, autocomplete off, spellcheck off) -> "See it beside the example" shows the reply beside the
  scenario's proactive reply + a 4-question self-check (tick boxes, no score) + "Edit my reply". Step can be skipped.
  Step 1 has a fourth choice "Write my own reply" that jumps to step 4 (typed replies are never put on the paths/meter;
  Back from 4 returns to 1 on that route). Step 5 has a row above the cards: invitation + "Write my own reply", or the
  parent's reply + "See it beside the example". Typed text lives in memory only; wiped on Back-to-banner, Escape, "Try the
  challenge again" and Quick Exit. Escape is ignored while the cursor is in the text box. Each scenario now NEEDS one
  "proactive" reply (it is the example).
  Wording I added (user to approve): "Write my own reply", "Now try it in your own words.", "Your reply", "Practice only.
  Nothing you type is saved or sent to anyone.", "N characters left", "See it beside the example", "Type your reply first.",
  "The proactive example", "A quick self-check", "Tick each one you can say yes to.", the four questions (information the
  other parent needs / leaves out blame and name-calling / keeps the focus on your child / short enough to read in a few
  seconds), "For your own reflection. Nothing is scored or saved.", "Edit my reply", "Want to say it in your own words?".
  Tests: test_flow.py 149/149, test_wix_embed.py 24/24 (simulated Wix sandbox, NOT live Wix). Download copy (.txt) updated.
  Box heights now (longest reply): phones ~1210, tablet ~950, desktop ~950 with photos; ~1210 / ~900 / ~850 without.
- 2026-12-04: user asked "what are the pop ups we created for sadivorcenow.com". Searched files, memory, git history and the
  102 uploads: NOTHING for sadivorcenow.com exists in this project (only the user's own campaign note mentions the site).
- 2026-12-04 (four-feature batch, PREVIEW ONLY, nothing deployed). User choices: level = Co-Parenting Assessment rating;
  journey steps = seven Self Journey steps + the parent's own path + five-tool list (all three ticked, so all three shown);
  share = Facebook button only, card picture only, text = slogan + site name + "I took the challenge"; scenarios = six
  everyday topics.
  1. APP "My Co-Parenting Level" DONE + TESTED (iteration_209: backend 7/7, frontend 100%).
     - GET /api/coparenting-level/me (backend/coparenting_level_routes.py): owner-only, no user id in the address; 401 signed
       out, 403 guest. Returns levels (Early / Building / Excellent Progress), history [{date, level}] newest first,
       self_journey_reached, court (only for a court-path parent, safety step left out), tools (5).
     - History = cp_report_history snapshots whose overall_rating is one of the three levels. The 40-question "Preview
       Profile" also writes into that collection on another scale (Excellent/Good/Fair/Needs Improvement): LEFT OUT.
     - Page /my-coparenting-level (frontend/src/pages/coparentingLevel/: index.jsx, LevelCard.jsx, StepList.jsx), inside
       ProtectedRoute requireRealUser. Fourth tile door-level on "Pick your path" (JourneyShell.jsx; PathButton got an
       `icon` option). SelfJourney30 STEPS is now a named export. Quick Exit + hotline strip + Escape reuse existing parts.
     - No visibility change: nothing new for professionals / co-parents / admins; "Who can see my information" untouched.
     - The app has NO dark mode (tailwind darkMode class is never switched on), so none was added.
     - Tests: backend/tests/test_coparenting_level.py.
     - 2026-12-13 LEVEL CHANGE NOTE (frontend only, LevelCard.jsx, data-testid cpl-level-up): shown in the current-level
       card only when the newest assessment is a higher level than the one right before it. Wording (mine, user to OK):
       "You moved up from {old} to {new} since your assessment on {date}. Small steps add up." Nothing is shown when the
       level is the same, lower, or there is only one assessment. Self-tested in the browser with stand-in results (7
       cases, 360/390/desktop); parent1's real data (Early -> Early) correctly shows no note. NOT run through the testing
       agent. Browser-test tip: the app registers a service worker, so page.route mocks are skipped unless the test first
       unregisters it and adds init script `delete Navigator.prototype.serviceWorker`.
  2. WIX challenge: DAILY SCENARIOS APPROVED by the user 2026-12-04 and switched on in the file (the `draft` marker and
     filter are gone). SCENARIOS has 7, Mon-Sun: 1 Late pickup, 2 Schedule change, 3 Forgotten item, 4 Homework, 5 Sick
     day, 6 Bedtime, 7 Activity costs. Rotation: SCENARIOS[(localDay + 3) % 7], changes at the visitor's local midnight.
     Reply order varies per scenario so the proactive reply is not always last. The standalone preview keeps a list of
     seven buttons to open any day's scenario; it is hidden inside Wix. Box heights unchanged (no day is taller than
     Monday's). NOT LIVE until the user replaces the code in the Wix embed box with the new file.
  3. WIX challenge: SHARE CARD added to step 5 in place of the tagline line: card ("I took the challenge" / "Small
     Decisions. Big Differences." / "sacoparents.com") + "Share on Facebook" (plain link to facebook.com/sharer for
     https://www.sacoparents.com/, new tab, no Facebook script) + note "Shares a link to sacoparents.com only, never your
     replies. Others can see your post, so share only if it is safe for you." (my wording, user to approve).
     LIMIT: Facebook takes the picture from the shared Wix page's "social share image", not from the embed. The user must
     upload previews/20-second-challenge/share-card.png (1200x630, also at /previews/share-card.png + a button on the temp
     get-challenge.html page) in Wix for that page. Sharing the homepage means every homepage share shows this card; a
     dedicated challenge page would avoid that (then change the link in the file).
  4. WIX challenge: MY PHOTOS still WAITING for the six links (PHOTOS map: banner, reactive, proactive, communication,
     strengths, agreement).
  Tests: test_flow.py 203/203, test_wix_embed.py 31/31, every run pinned to a fixed day (simulated Wix sandbox, NOT live Wix,
  NOT real Facebook).
  Download copy (.txt) updated. Box heights now: with photos 320px 1523, 360 1427, 390 1380, 430 1312, 560 1276, 768 1043,
  1024 1097, 1280 1054; without photos 1378 / 1324 / 1339 / 1312 / 1276 / 1043 / 967 / 924 (step 5 is the tallest).
  Still open: user never confirmed the temp page frontend/public/previews/get-challenge.html can be removed.
