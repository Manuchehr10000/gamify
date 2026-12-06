# Contract: Container next to the database
Status: building
Lesson: fact The container starts in the Cloudflare location nearest to the request that wakes it, unless `constraints.regions` in `deploy/wrangler.jsonc` pins it. Neon is in AWS eu-central-1 (Frankfurt), so keep it pinned to WEUR: unpinned, each query paid about 110 ms and 100 guests waited 30–40 s.
Base: 566b82b03b
Approved: 2026-12-06 by Manu
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/42dc62b4be60815492a8d86ab80845ab
Claim: 37a02a4e

Fixes: under 100 guests on dev, every request that uses the database waits 30–40 s, and a hall screen poll takes 43 s
Owner's words: «Pin first, then rerun» — the owner's pick for F1 after the dev load test, from backlog, added 2026-12-06

## What users see

- Guests' taps (photos, quizzes, scans, feed) answer in about a second, not 30–40 s, with 100 guests playing.
- Hall screens keep updating during the event instead of freezing.
- The moderator's queue and decisions answer at once.

## What's out

- Code changes: the version check, a shared hall answer, quiz settling, the gate size. These wait for the rerun.
- Moving the Neon database.
- Desk and stand flows, which aren't in the rerun.

## How to check it

- When I open /hall on dev with nothing else running, then it answers in about 1 s, not 4 s.
- When I rerun the 100-guest test on dev, then the median request is under 1 s, /api/hall and /api/version always answer within 8 s, and a 100-guest feed burst answers in under 10 s with nothing failing.
- When the rerun ends, then the ledger checks are clean, as before.

## Size

Screens: 0

Endpoints: 0

Tables: 0
