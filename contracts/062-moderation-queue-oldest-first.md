# Contract: Moderation queue oldest first
Status: building
Base: 3275c34a22
Approved: 2026-12-12 by Yakub, in Claude Code ("пусть новые падают с конца чтобы плитки при обновлении не менялись")
Repo: gamify
Claim: 6f87c415

Owner's words: "очень неудобно когда два модератора сидят в /moderate, пусть новые падают с конца чтобы плитки при обновлении не менялись", in Claude Code, 2026-12-12

## What users see

- /moderate lists the waiting photos oldest first: a new one is added at the end of the queue, so the cards on screen don't move when the list refreshes every 5 seconds.
- A card another moderator decided still leaves the queue.

## What's out

- Splitting the queue between moderators.
- Any other change to /moderate.

## How to check it

- When a guest sends a new photo while I look at /moderate, then it appears after the last card and the cards above it stay where they were.

## Size

Screens: 0
Endpoints: 0
Tables: 0
