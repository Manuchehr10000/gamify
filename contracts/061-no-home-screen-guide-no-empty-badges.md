# Contract: No home-screen guide, no empty badges
Status: building
Base: c0875ab4e0
Approved: 2026-12-12 by Manu
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/433c62b4be6081d48210ccee66509934
Claim: c1262f2f

Owner's words: remove this message. hide badges. Badge system was fully canceled, from the project thread, added 2026-12-12

## What users see

- On iPhone Safari the feed no longer shows the «Чтобы получать уведомления, добавьте приложение на экран «Домой»» guide card.
- The profile no longer shows the «Как получать уведомления на iPhone» button or the guide.
- The profile shows no badges block when the guest has no badges.

## What's out

- No change to pushes, stages, the push schedule or any data; badges stay switched off in the admin, not deleted.
- The guide's code stays: one switch in push.ts turns it back on.
- Browsers other than iPhone Safari are unchanged.

## How to check it

- When I open /app in Safari on an iPhone, then I see the feed with no home-screen guide card.
- When I open /app/profile, then I see no badges block and no «Как получать уведомления на iPhone» button.

## Size

Screens: 0

Endpoints: 0

Tables: 0
