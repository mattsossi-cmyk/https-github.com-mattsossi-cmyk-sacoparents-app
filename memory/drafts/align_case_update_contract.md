# Align case-update contract for Foundation Statements (from the Align team, 2026-10-27). No key values here.

- Preview (test first): POST https://align-report.preview.emergentagent.com/api/integrations/case-update
- Production (only when Align says so): POST https://sacoparentsalign.com/api/integrations/case-update
- Headers: `x-integration-key: <INTEGRATION_SHARED_SECRET>` (preview and production values differ), `Content-Type: application/json`
- No `/api/integrations/import`. Sending is switched by ALIGN_CASE_UPDATE_ENABLED alone (WEBHOOKS_ENABLED not used). Preview key checked 2026-10-27: invalid token -> 404 (key accepted), no key -> 401.

Body, one request per parent with that parent's own Align invitation token:
{"token": "...", "status": "foundation", "foundation_statement": {"completed_at": "ISO", "title": "Mother's Foundation Statement",
 "content": "free text, max 5000 (longer is truncated)", "fields": {child_name, shared_purpose, vision, strengths, child_may_need,
 future, parent_commitment, priorities[], needs[], concerns[], wellness_tech[], commitments[], goals[]}}}

- Required: token + content and/or non-empty fields. Only those 13 field keys are kept. title/completed_at optional.
- Never send parent, role, author, parent_email, case_id. Re-sending with the same token replaces that parent's earlier one.
- Responses: 200 {"ok":true,"case_status":...}; 401 bad key; 404 unknown token; 400 nothing usable / unknown status.
- On receipt Align holds it privately for that parent only and emails a content-free "Something you sent has arrived" notice.
- Coordinated test: Align gives one preview case with a Mother token and a Father token; each is sent with its own token.

Our mapping (foundation_align_share.py): child_info -> child_name; statement -> shared_purpose; core_goals -> vision + goals[];
child_needs -> needs[]; co_values -> priorities[]; commitments -> parent_commitment + commitments[]; parent_names never sent.
Token: the parent enters their own Align invitation code once on the Share box (stored encrypted, never returned).

2026-10-27 update (user): ALIGN_CASE_UPDATE_URL test AND live = https://sacoparentsalign.com/api/integrations/case-update
(preview test sends reach production). INTEGRATION_SHARED_SECRET unchanged. Live sending stays off until production stops
returning 503 (probe 2026-10-27: 503). ALIGN_CASE_UPDATE_ENABLED modes: off | "test" (only parent1@test.com = test mother,
parent2@test.com = test father; title/content/every field value start with TEST) | "true" (live). Preview should use "test".
Note: Align said preview and production keys differ; the preview key may get 401 from production.
