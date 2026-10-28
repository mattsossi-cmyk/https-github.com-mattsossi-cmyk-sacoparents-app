# Step A audit — Signing + Amendments spec vs. current build (2026-10-28)

Spec source: user message "Here's the signing section for Emergent. It replaces stages 6 and 7 from the earlier prompt."
Stages 1-5 of that earlier prompt were never received in this job.

## Already built
- One shared draft; every content change = new numbered version and clears ALL approvals (agreement_logic._new_version).
- Approval tied to the version: sign {name, version}; must match current; SHA-256 of version text stored per signature.
- Both sign same version+hash -> locked (in_effect) + finalHash; edits refused afterwards.
- Final PDF (GET /api/coparenting-agreement/final.pdf): clauses, both typed names, signing dates, version number, SHA-256.
  No private Foundation answers, no unchosen positions, no "who chose what".
- Hold: neutral identical screen, admin-only clear, logged.

## Gaps / conflicts
1. No "needs a mediator" status. Signing today needs EVERY item agreed or left out.
2. No outstanding-topics count (agreement, PDF or dashboard).
3. Final PDF prints "Left out: ..." lines (spec: matched clauses only + count note).
4. Notifications: only the other parent, own wording ("X approved version 7..."). Spec: 5 fixed messages, change-after-sign to BOTH.
5. "Start a change" reopens the signed agreement as a new draft (conflicts with "original stays locked, amendments never edit it").
6. No amendments (no new round, no recorded mediator outcome, no amendment signing, no combined PDF).
7. Hold blocks EVERYTHING incl. viewing/downloading a signed agreement (spec: signed stays viewable + downloadable).
8. No AI options round exists; "options" today = each parent's own answer.
9. "Topic" unit undefined: 16 sections / ~100 items today.

## Open decisions asked
topic unit, who marks mediator, who records mediator outcome, Start a change, AI options round.
