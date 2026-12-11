# Contract: Moderator sees only approve or reject
Status: building
Base: f011206558
Approved: 2026-12-11 by Manu
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/433c62b4be6081dfa143d37c10e5e72d
Claim: bc05303e

Owner's words: "Moderator needs only to see image approval screen with only 2 buttons. Approve/reject. Hide all other options." and "add waiting queue numbers for moderators", from chat, added 2026-12-11

## What users see

- /moderate shows the two queue counters (waiting, and the oldest wait) at the top, then the queue of guest photos with Принять and Отклонить on each card.
- The «Топ-20» filter and the hall screen switch are gone from /moderate.
- Bonus and penalty never show on /moderate, even if «Coins and market» is switched on.
- Still there: tap a photo to see it full size, the guest name, task and points on each card, and «Выйти».

## What's out

- Backend changes: the server still lets a moderator switch the hall screen; only the button goes.
- Admin pages: /admin/live keeps the hall switch and its counters.
- Text answers stay in the queue, because they also need a yes or no to score.

## How to check it

- When I sign in at /moderate, then I see the two counters, photos with two buttons each, and «Выйти», and nothing else.
- When I sign in at /admin/live, then I still see the hall switch.

## Size

Screens: 0

Endpoints: 0

Tables: 0
