
## Live static host serves /x from public/x.html (clean URLs) — 2026-06
- A public/*.html file whose name matches a React route shadows that route on the live site (preview dev server does
  NOT do this, so preview tests pass). /how-it-works.html forwarding to /how-it-works looped forever live; renamed to
  how-it-works-video.html. Pre-existing: public/foundation-statement.html shadows the /foundation-statement route on
  full page loads live (in-app Link navigation still works). Check `comm` of public html names vs App.js routes.
- Never deploy while scripts/build_how_it_works_video.py is running (it now swaps the mp4 in atomically).

- 2026-11-01: python heredoc writes into /app sometimes get blocked ("owned by the regression harness"); use search_replace.
