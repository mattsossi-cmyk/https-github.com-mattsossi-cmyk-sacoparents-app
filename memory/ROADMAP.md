# SA CoParents — Roadmap

## P0
- Self Journey guide: user to review in preview / live.
- Journey photos: user to attach the five photos (self, safety, coparent, parallel, needs) as one .zip to
  replace the stand-ins in `frontend/public/images/journey/` ("next" no longer used).

## P0 (pending publish)
- 2026-10-26 assessments / Safety First / Communication Builder / Privacy v10 deploy queued — confirm live.
- Align assessment-sharing endpoint + upload page: null until user supplies the address (today sharing downloads a file).
- Foundation "Share with Align" (case-update): body built to Align's contract; OFF. For the coordinated test (URL = production in both slots per user; production 503 as of 2026-10-27): set ALIGN_CASE_UPDATE_ENABLED preview value to "test" (secure card) once production is back, enter Align's Mother/Father test tokens on parent1/parent2, keep live ENABLED=false until production stops returning 503. Privacy wording published in preview as v11. Codes: Align hasn't sent them yet.
- 2026-10-27 Foundation own-card / finish / blank Mom-Dad PDFs: PREVIEW ONLY. Do not deploy until the user says so.


## P0 (2026-10-28, preview only)
- Guided Self Journey (/self-journey/guided) still has a "Child's needs" step (educational/medical/emotional) — ask the user
  whether it should also leave the Self Journey.
- Possible agreement additions (user asked to report only, not add yet): medicines between homes, upcoming appointments,
  choosing doctors, school message lists, conferences, 504 plans / IEP-504 meetings.
- Align preview send (user chose "later" on 2026-10-28): PREVIEW_ENDPOINT holds text, not a URL; MOTHER_TOKEN/FATHER_TOKEN
  missing. Fix via secure card, inspect scripts/preview_submit_test.py so it sends proposals only (never whole statements),
  then send once; if rejected, adjust format and retry once.
- Signed statement lock + change note: done 2026-10-28.
- User to review the Father's and Mother's statements and the Joint Co-Parenting Agreement on a phone.
- Open questions from the handover: has a family law professional reviewed the safety check questions? Does checkbox +
  typed name count as a valid signature in Texas, or is a stronger e-signature needed?

## P1
- Agreement AI wording helper (requested earlier; needs integration_expert first). Agreement US Letter print exists in the HTML.
- Optional: one-off sample agreement to review (coparenting-agreement.html?demo=1 is the package's demo).
- Private family files were deleted at the user's request (2026-10-26). Never store real family names in repo files or memory notes. Script for any future merge: scripts/build_foundation_merge_custom.py IN.docx OUT child label parent (put private outputs only in gitignored frontend/public/tmp-share/<token>/).
- Pending: test helpers (court-help-*, pp-help-*), build filled-in sample Commitment Agreement (sections 15-21 + section 4 + Reconciled Summary from merged sample), then publish.
- Helpers beside each Court-Ordered 'Areas of Difference' row and each Parallel Parenting builder step (user approved; not built yet).
- Swap Align text logo for real logo when user attaches it.
- Align outbound import (`push_to_align`): OFF until the exact import URL + key are provided (secure secret card).
- Align to confirm the `cr_*` field meanings, header name and how to remove data after a "no"
  (draft reply: `align_reply_2026-10-21.md`).
- "Who has looked at my information": now only in the AppFooter on in-app pages (home footer was removed by the user).
- Optional: after accepting the AI notice, send the first question automatically (today the parent taps again;
  app-wide AiNoticeProvider behaviour, left as is).

## P2
- Professional / Align "Suggested for your family" mark on the parenting-path cards (both cards still shown).
- "Done" tick on the Start with Safety step when Align confirms the check-in.
- Note on the Court Ordered screen about the safety check-in email.

- Optional: "include my check-ins" choice for the PDF (off today). AI-notice modal copy still says "AI Communication Builder" (app-wide, versioned).
- SelfJourney.jsx is ~1000 lines; split step pages into files when next touched.
