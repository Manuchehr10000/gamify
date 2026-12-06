# Contract: Fast answers under 100 guests
Status: building
Lesson: test backend/tests/test_shared_answers.py
Base: f4ff2ee95b
Approved: 2026-12-06 by Manu
Repo: gamify
Depends on: `Forum-day fixes: load bursts, stage safety, bad input`, One look and no skins, Polls and text after a task
Tracker: https://app.notion.com/p/42ec62b4be6081a89606dcb2be583b4e
Claim: 414ddef0

Fixes: after the container moved next to the database, 100 guests on dev still wait about 9 s per tap, hall and version checks take up to 18 s, and a 100-guest feed burst takes 12.7 s
Owner's words: «Keep 047, spec F1 code» — after the rerun on 2026-12-06

## What users see

- Guests' taps (photos, quizzes, scans, feed) answer in about a second with 100 guests playing.
- Hall screens and the update check always answer within 8 s, so screens never freeze and an admin's save reaches phones.
- A push that brings 100 guests back at once answers them all within 10 s.

## What's out

- Moving photos out of the database.
- A second container, or moving the Neon database.
- Desk and stand flows, and the buy resend (F2's own piece if the next rerun needs it).
- Restocking dev's prizes: a test-data step before the rerun, not code.

## How to check it

- When I rerun the 100-guest test on dev, then the median request during play is under 1 s, and the slowest 5% is under 5 s outside bursts.
- When I rerun it, then /api/hall and /api/version answer within 8 s at every point, including bursts.
- When I rerun it, then a 100-guest feed burst answers in under 10 s, and nothing fails.
- When the rerun ends, then the ledger checks are clean, as before.

## Size

Screens: 0

Endpoints: 0

Tables: 0
