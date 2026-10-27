# SA CoParents — Roadmap

## P0
- Self Journey guide: user to review in preview / live.
- Journey photos: user to attach the five photos (self, safety, coparent, parallel, needs) as one .zip to
  replace the stand-ins in `frontend/public/images/journey/` ("next" no longer used).

## P0 (pending publish)
- 2026-10-26 assessments / Safety First / Communication Builder / Privacy v10 deploy queued — confirm live.
- Align assessment-sharing endpoint + upload page: null until user supplies the address (today sharing downloads a file).
- Foundation "Share with Align" (case-update): OFF until Align's confirmed request body is added to CONFIRMED_BODY in backend/foundation_align_share.py, plus ALIGN_CASE_UPDATE_URL/KEY (secure secret card) and switches. Then publish the drafted privacy wording.
- 2026-10-27 Foundation own-card / finish / blank Mom-Dad PDFs: PREVIEW ONLY. Do not deploy until the user says so.


## P1
- Private family files were deleted at the user's request (2026-10-26). Never store real family names in repo files or memory notes. Script for any future merge: scripts/build_foundation_merge_custom.py IN.docx OUT child label parent (put private outputs only in gitignored frontend/public/tmp-share/<token>/).
- Pending: test helpers (court-help-*, pp-help-*), build filled-in sample Commitment Agreement (sections 15-21 + section 4 + Reconciled Summary from merged sample), then publish.
- Helpers beside each Court-Ordered 'Areas of Difference' row and each Parallel Parenting builder step (user approved; not built yet).
- Card chat boxes on the Mom/Dad card (ready answers, AI explain/suggest wording, Listen + Talk). Not built. User answered both "Nothing saved" and "Keep the chat in their account" — confirm one before building; use integration_expert.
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
