# Contract: Points only
Status: building
Base: a6c03db209
Approved: 2026-12-07 by Manu
Repo: gamify
Depends on: Fast market rush
Tracker: https://app.notion.com/p/42fc62b4be608110a625c8f161c4c4a6
Claim: e6b697d1

From my notes on the client (TAG): «Hide coin system. Only points.» TAG also dropped the moderator penalty and the +50% creativity bonus, from meeting 2026-12-07

## What users see

- Guests see no coins anywhere: feed, task, quiz, profile and reward toasts show points only.
- The market link is gone from the feed; opening /market sends the guest to /app.
- Tasks done by a market purchase (method «market») are not shown in the feed.
- The hall screen never shows the market countdown, and the «market is open» push is never sent.
- Moderators see only Accept and Reject; the server refuses the Bonus and Penalty decisions, so neither can add or take points.
- Admin settings have one switch, «Coins and market», off by default; turning it on brings all of the above back.

## What's out

- No coin data is deleted; admin pages and exports keep their coin columns.
- The «Дух форума» badge needs a moderator bonus, so it can't be earned; it stays in the badge list for the admin to drop.

## How to check it

- When I open /app, a task and /app/profile as a guest, then I see points and no coins.
- When I type /market, then I land on /app.
- When I moderate a photo, then I see only Accept and Reject.
- When I turn «Coins and market» on in /admin/settings, then coins and the market come back.

## Size

Screens: 0

Endpoints: 0

Tables: 0

Changes, not counted: /app, /app/tasks/:id, /app/quiz/:id, /app/profile, /market, /hall, /moderate, /admin/settings; POST /api/submissions/{submission_id}/decision
