"""Tests that expect Align sending to be OFF skip themselves while it is switched on in preview."""
from dotenv import dotenv_values

SENDING_ON = (dotenv_values("/app/backend/.env").get("ALIGN_CASE_UPDATE_ENABLED") or "").strip().lower() in ("test", "true")
OFF_ONLY = "Align sending is switched on in preview"
