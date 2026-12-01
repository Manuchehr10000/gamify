# Contract: On/off switch for the cron jobs
Status: building
Base: e4e048a9f1
Approved: 2026-11-17 by Manu
Repo: gamify
Depends on: `Foundations: ledger, partners, staff access, job runner`
Tracker: https://app.notion.com/p/41ac62b4be608142b69afd66aec211a1
Claim: 60445ade

Owner's words: «Piece: an on/off switch for the cron jobs. Problem: The Cloudflare cron runs the job runner every minute in dev and production, all month. Each run queries Neon, so the database never sleeps. The project has used 81% of its 100 CU-hour free allowance by 16 November with no event running.» (only dev is deployed today), from backlog, added 2026-11-17

Owner's words: «yes» (to: off means one run a day at 00:00 UTC, so photos are still deleted on their date), from chat 2026-11-16

## What users see

- The owner is the user here; guests and staff see nothing new.
- Setting the Worker secret JOBS_ON to off stops the every-minute jobs in that environment. Capitals and spaces around it don't matter.
- While it is off, the Worker log shows «jobs: off» each minute and the backend is not called, so the container and Neon can sleep.
- While it is off, the jobs still run once a day, in the 00:00 UTC minute (05:00 Dushanbe). Photos are deleted on their date and prize claims lapse within a day.
- No secret, or any other value, runs the jobs every minute, as today.
- A deploy doesn't change the value.
- deploy/README.md says how to flip it per environment: with wrangler, or in the Cloudflare dashboard as a Secret (a Text variable is wiped by the next deploy). It says what stops while it is off, and to turn it on before each event and each test session on dev.
- The cron comment in deploy/wrangler.jsonc names the switch.

## What's out

- No backend change, no change to the cron schedule, nothing in the database
- No admin-page toggle and no sign in the app that jobs are off: «Show when the jobs last ran» is its own piece
- No switch per job
- No catch-up: a push due while it is off expires unsent, as any push over 10 minutes late does today; a missed 00:00 run comes a day later
- Production: it has no Worker yet and gets the switch with its first release

## How to check it

- When I set JOBS_ON to off on gamify-dev, then the Worker log shows «jobs: off» every minute and no «jobs: 200» lines.
- When I then close every tab of the app and wait about 5 minutes, then Neon shows the dev compute as idle.
- When I set it to OFF in capitals, then the log still shows «jobs: off».
- When I read the log the next morning, then I see one «jobs: 200» line, at 00:00 UTC, and job_runs has rows for that minute only since the switch went off.
- When I delete the secret, then «jobs: 200» lines come back every minute and job_runs gets new rows.
- When a deploy to dev finishes while it is off, then the log still shows «jobs: off».

## Size

Screens: 0

Endpoints: 0 (only deploy/src/index.ts, deploy/README.md and a comment in deploy/wrangler.jsonc change)

Tables: 0
