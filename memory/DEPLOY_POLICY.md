# Deploy / Publish Policy (approved by user 2026-12-13, audit fix 9)

Nothing is published or deployed from a chat reply alone.

Rules the agent follows before calling the deployer (intent=deploy):
1. The user must send a SEPARATE message containing the explicit typed phrase: **PUBLISH TO PRODUCTION**.
2. The following are NEVER treated as deploy approval: numbered answers, "check", "yes", "ok", "keep it", "continue", "looks good", a suggestion chip / Next Action Item tap, or any message that also contains other instructions.
3. The platform's own Deploy / Redeploy button sends a fixed system string ("Deploy this job using the deployer agent. User has confirmed the attached ECU cost...") — that button is the platform's explicit confirmation and is honoured as-is; the agent will not initiate it.
4. Before any deploy the agent restates: what changed since the last deploy, and that preview tests passed; then waits for the typed phrase.
5. Audit/report files are never left in `frontend/public` after delivery.

Limitation: the agent cannot change the platform's Deploy button or its confirmation dialog; this policy governs chat-initiated deploys only.
