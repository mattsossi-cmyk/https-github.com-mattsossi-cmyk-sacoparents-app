"""One-off: owner-approved note to Judge Alvarado (exact owner wording). Run from /app/backend after the portal fix is live."""
import asyncio
import os
import sys
from html import escape

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

TO = "rosie.alvarado@bexar.org"
NOTE = "Judge Alvarado - edits are made, please resend the client's information - if there any issues text me at 210-620-5556! matt sossi"


async def main() -> None:
    from email_utils import EMAIL_FROM_NAME, send_email_detailed
    html = ('<table role="presentation" width="100%"><tr><td style="padding:24px;font-family:Arial,sans-serif;font-size:15px;line-height:1.5">'
            f"<p>{escape(NOTE)}</p>"
            f'<p style="font-size:12px;color:#888">Sent from {escape(EMAIL_FROM_NAME)} - <a href="https://www.sacoparentsalign.com/auth?court=1">Judicial Portal sign-in</a></p>'
            "</td></tr></table>")
    pid, provider = await send_email_detailed(to=TO, subject="SA CoParents Align - Judicial Portal is fixed, please resend", html=html,
                                              reply_to=os.environ.get("ADMIN_EMAIL"), kind="owner_note", to_role="Judge")
    print("sent", provider, bool(pid))


if __name__ == "__main__":
    asyncio.run(main())
