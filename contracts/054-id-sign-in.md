# Contract: ID sign-in
Status: building
Base: c9414b7d8f
Approved: 2026-12-09 by Manu
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/42fc62b4be60816bb6b7e617cb9b5b29
Claim: e44d2530

From my notes on the client (TAG): «each participant is handed out a unique QR with ID and short link to game registration page. When QR is scanned or ID entered on registration page, a short form asks for name, surename. Then ID will be tied to person. If person exists webpage or losses somehow game progress, whey can scan QR or enter their ID and jump right back into game with their score saved.», from meeting 2026-12-07. Agreed the same day: the ID is a random code, not a sequential number. TAG confirmed 300 unique QRs.

Owner's words: printed badge codes in the format XXXX-XXXX, letters and digits only; the QR goes to https://mktb.pro/game?id=XXXXXXXX, which the domain owner redirects (302, query kept) to the app's /r?id=…, from chat 2026-12-09.

## What users see

- In /admin/guests the admin types a number (e.g. 300) and presses «Make blank IDs»: that many guests are created with a new 8-character random code (same no-look-alike alphabet as today) and no name.
- The admin downloads a CSV of the blank IDs, one row each: the ID as printed (capitals, XXXX-XXXX) and its QR link https://mktb.pro/game?id=XXXXXXXX, for TAG's printer.
- A backup print page, /admin/guests/qr, shows one QR per card (the same link) with the ID printed under it as XXXX-XXXX.
- Opening /r?id=XXXXXXXX signs the guest straight in, no typing.
- At /r without an id a guest types their ID and lands in the game; case, spaces and the dash are ignored; old 10-character codes work too; a wrong ID shows «ID not found».
- On first entry a guest with no name sees one form: name, surname and the consent tick; once sent, the ID is theirs.
- Scanning the QR again or typing the ID on any phone opens the same game with the score kept.

## What's out

- The mktb.pro/game redirect: the domain owner sets it, nothing here.
- A guest can't change their name later; the help desk can.
- Desk walk-ins, TAG's guest import and existing badge links (10-character codes, /b/…) work as before.
- A guest with no name yet isn't ranked.

## How to check it

- When I make 3 blank IDs and download the file, then I see 3 rows, each an ID like GK7T-RWZW and its mktb.pro/game?id= link.
- When I open /r?id= with one of those IDs on a phone, then I see the name form, and after it the game.
- When I type that ID at /r on a second phone in lower case without the dash, then I'm in the same game with the same points.
- When I type a made-up ID at /r, then I see «ID not found».

## Size

Screens: 2

- /r
- /admin/guests/qr

Endpoints: 3

- POST /api/admin/guests/blank
- GET /api/admin/guests/blank/export
- POST /api/me/name

Tables: 0
