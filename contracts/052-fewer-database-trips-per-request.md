# Contract: Fewer database trips per request
Status: building
Lesson: test backend/tests/test_fewer_trips.py
Base: abfcb1006e
Approved: 2026-12-07 by Manu
Repo: gamify
Depends on: Update check answered by the Worker, Fast answers under 100 guests, Room for 100 guests, Fast market rush
Tracker: https://app.notion.com/p/42fc62b4be608172a985e1f23ea71648
Claim: 05e6eb42

Fixes: with 500 guests on dev, taps waited 6–13 s and 206 of 500 guests gave up; dev served about 70 requests a second while Neon sat idle
Owner's words: «A then B, spec it» — B: cut database round trips per request from about 30 to about 10, from backlog, added 2026-12-07

## What users see

- Taps (scan, photo, quiz, feed, claim) answer in about a second with 500 guests playing.
- No guest's day stops on an error or a timeout.

## What's out

- More backend processes or containers, a bigger Neon, and moving photos out of Postgres.
- Any change to coins, points or stock rules.
- Bursts of 1000 phones at once, where the limit is the CPU.

## How to check it

- When I run the 500-guest test on dev, then all 500 guests finish their day, with no request left unanswered.
- When I run it, then the median request during play is under 1 s, and the slowest 5% is under 5 s outside bursts.
- When it ends, then the balance check, the double-award check and the stock check are clean.
- When I count database trips locally, then a scan, a photo upload, a feed load and a claim each take at most 12 (today they take 24–33).

## Size

Screens: 0

Endpoints: 0

Tables: 0
