# Contract: Room for 100 guests
Status: building
Lesson: test backend/tests/test_room_for_guests.py
Base: 8cd1effb41
Approved: 2026-12-06 by Manu
Repo: gamify
Depends on: Fast answers under 100 guests, Container next to the database
Tracker: https://app.notion.com/p/42ec62b4be608108a011e6f13be22220
Claim: c6c6196b

Fixes: after 048, 100 guests on dev still wait 3.3 s per tap (slowest 5%: 15 s) and a 100-guest feed burst takes 13 s: each tap holds one of only 10 database slots for about 30 trips to Neon, and the container has a quarter of a CPU
Owner's words: «Yes, spec config fix» — after the measurement on 2026-12-06

## What users see

- Guests' taps answer in about a second with 100 guests playing.
- A push that brings 100 guests back at once answers them all within 10 s.

## What's built

- 30 requests may use the database at once instead of 10, with the connection pool raised to match (Neon's pooled endpoint allows 901).
- The container moves from basic (a quarter of a CPU) to standard-2 (one CPU), on dev and production.

## What's out

- Fewer database trips per request (a code piece of its own, if this isn't enough).
- A second container, or moving Neon or the container's region.
- Photos out of the database.

## How to check it

- When I rerun the 100-guest test on dev, then the median request during play is under 1 s, and the slowest 5% is under 5 s outside bursts.
- When I rerun it, then a 100-guest feed burst answers in under 10 s, and nothing fails.
- When the rerun ends, then the ledger checks are clean, as before.

## Size

Screens: 0

Endpoints: 0

Tables: 0
