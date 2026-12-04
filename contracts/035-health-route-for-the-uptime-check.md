# Contract: Health route for the uptime check
Status: building
Base: b1a42d0b39
Approved: 2026-12-01 by Manuchehr
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/429c62b4be6081e493ffd21784d56b54
Claim: 234af334

Owner's words: The uptime check must tell whether the app is up without touching the database: GET /api/health answers 200 with no database query (Claude's wording, chat 2026-12-01), from backlog, added 2026-12-01

## What users see

- Nothing in the app. An uptime service can open /api/health and get {"ok": true}.

## What's out

- The uptime service itself, and any change to the cron or the jobs.
- A database check: the route says the container is up, not that Neon works.
- Login: the route is public and shows no data.

## How to check it

- When I open /api/health on the dev URL, then I see {"ok": true} with status 200.
- When the database is unreachable, then /api/health still answers 200.

## Size

Screens: 0

Endpoints: 1

- GET /api/health

Tables: 0
