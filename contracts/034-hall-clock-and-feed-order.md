# Contract: Hall clock and feed order
Status: building
Base: f11bd2181d
Tracker: https://app.notion.com/p/42bc62b4be6081aa934fe3eaad61b8da
Head: 031-the-app-matches-the-console-mockups
Approved: 2026-12-03 by Manu, go on chain 031-the-app-matches-the-console-mockups
Repo: gamify

From the head: The app matches the Console mockups

## What users see
- On /hall, the event time (HH:MM, Dushanbe) shows next to «Топ-10» in the skin's number font on the top-10 and «Эфир» slides. It follows the server's time and keeps running if the network drops.
- /app shows the wallet, then the stage bar and task cards (or «Игра начнётся в …» / «Игра завершена»), then «Партнёрский маркет» and «Рейтинг». Banners and prompts above the wallet stay where they are; the empty-stage text stays with the cards.

## What's out
- Seconds or a date on the hall clock; the clock on the countdown, logo or push slides
- Keeping the market row on top while the market is open
- Times in the profile history (015:18)
- Any other change to what these pages do

## How to check it
- When I open /hall on a 1920×1080 screen, then the event time shows next to «Топ-10» and all ten rows fit; when the network drops, the clock keeps moving.
- When I open /app on an iPhone, then I see the wallet, the stage bar, the task cards, then «Партнёрский маркет» and «Рейтинг», in that order.

## Size
Screens: 2
- /hall
- /app
Endpoints: 0
Tables: 0
