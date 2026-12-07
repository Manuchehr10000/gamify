# Contract: Update check answered by the Worker
Status: building
Lesson: fact Every open phone and hall screen asks `GET /api/version` every 10 s; the Worker answers it from memory (5 s fresh, up to 60 s stale, deploy/src/index.ts). Any new request every phone sends on a timer gets the same treatment in the Worker, never a straight pass to the container.
Base: 8fe4e94162
Approved: 2026-12-07 by Manu
Repo: gamify
Depends on: Fast answers under 100 guests
Tracker: https://app.notion.com/p/42fc62b4be6081d398b3c99358d9872f
Claim: ca3a373b

Fixes: with 500 guests on dev, the update check took up to 32 s for the slowest 5%, past the phone's 8 s limit, and update checks were 47% of all requests
Owner's words: «A then B, spec it» — A: the Worker answers the update check from a short cache, so those polls never reach the container, from backlog, added 2026-12-07

## What users see

- The update check answers in under a second, even with 500 guests playing.
- An admin's save still reaches every open phone and hall screen, within about 15 s.

## What's out

- The hall screen's own data (/api/hall) and every other request: they still go to the container.
- How often phones check, and any change to the backend.

## How to check it

- When I save a setting in /admin/settings with a guest phone open, then the phone shows the change within 20 s.
- When I run the 500-guest test on dev, then every update check answers within 1 s.

## Size

Screens: 0

Endpoints: 0

Tables: 0
