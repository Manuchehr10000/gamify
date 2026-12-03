# Contract: The app matches the Console mockups
Status: building
Base: 4ba3614093
Approved: 2026-11-08 by Manu
Repo: gamify
Chain: head
Tracker: https://app.notion.com/p/412c62b4be6081e0b4d7d464fb0b0f7a
Claim: 744969cd

CHANGE to: 014 (the order of the /app rows: 014:22, 014:47, 014:80), 016 (hall clock, oldest-wait warning on /moderate, and «Выйти» on /desk, /stand/:code and /moderate: 016:25, 016:32, 016:33, 016:35), 017 (admin menu with «Администратор» and «Выйти», /admin/live columns and warning: 017:20, 017:31, 017:32, 017:38; /admin/settings stays off the menu and keeps its look, against 017:18), 010 and 006 (live and moderation readouts); adds one setting to 013
Needs: piece 13 (the settings store and «Журнал»), and 016's «Администратор» title (change of 2026-11-07) on dev
Owner's words (TAG): The live-numbers and moderation mockups colour «Самая старая ждёт» as a warning (e.g. 14 мин); the app shows it in the normal colour and has no threshold., from backlog, added 2026-11-03

Owner's words (TAG): The admin mockups show the signed-in role («Администратор») and a «Выйти» button; staff and admin pages have no way to log out today., from backlog, added 2026-11-03

Owner's words (TAG): The live-numbers mockup adds a «Уникальных участников» column to the task-type and stage tables; today only the partner table has it., from backlog, added 2026-11-03

Owner's words (TAG): The hall-screen mockup shows the current time next to «Топ-10»; the app's /hall has no clock., from backlog, added 2026-11-03

Owner's words (TAG): The feed mockup puts «Партнёрский маркет» and «Рейтинг» below the tasks; the app has them above., from backlog, added 2026-11-03

Owner's words: «Approve with your picks» (one chain; the CHANGE to 014, 016 and 017 now; default 10 minutes; clock next to «Топ-10»; role only on logout; /admin/settings off the menu; market and rating below the tasks), from chat 2026-11-08

Design: Gamify Console design system · Live, Moderation, Admin, Hall and Feed artboards

## What users see

- On /admin/live and /moderate, once the oldest waiting submission has waited N minutes or more (compared in seconds), «Самая старая ждёт» turns the skin's warning colour (amber in Console) and shows a clock icon and «Долго». Below N it looks as today. On /moderate with «Топ-20» on, it goes by the oldest wait shown.
- N is a setting in «Настройки» on /admin/settings: «Модерация: предупреждать, когда самая старая ждёт N мин и дольше», 1–120, default 10, effect «from now on». Changes show in «Журнал».
- Every admin page shows «Администратор» and «Выйти»: in the menu on /admin/live, /admin/tasks, /admin/tasks/qr and /admin/guests (below 768 px fixed at the end of the top bar, outside the part that scrolls), and in the page head on /admin/settings.
- /desk, /stand/:code and /moderate each have a «Выйти» button.
- «Выйти» ends this device's session on the server and shows that page's login card; the old session stops working. On admin it signs this device out of every admin page.
- On /admin/live, «Выполнения по типам заданий» and «Выполнения по этапам» get «Уникальных участников» (also on the phone cards): different guests with at least one counted completion of that type or in that stage, counted as in the partner table. None shows 0.
- On /hall, the event time (HH:MM, Dushanbe) shows next to «Топ-10» in the skin's number font on the top-10 and «Эфир» slides. It follows the server's time and keeps running if the network drops.
- /app shows the wallet, then the stage bar and task cards (or «Игра начнётся в …» / «Игра завершена»), then «Партнёрский маркет» and «Рейтинг». Banners and prompts above the wallet stay where they are; the empty-stage text stays with the cards.

## Rules

- POST /api/staff/logout ends the session of the token it is called with, for any staff role. Again, or with a token already gone: still OK. A guest token is left alone (OK, nothing deleted).
- GET /api/admin/live and GET /api/moderation/queue return N next to the oldest wait; the page compares them.
- A guest can count in several stages or types, so the new column doesn't add up to «Гостей вошло».

## What's out

- The admin's name (role only), a "who am I" endpoint, session expiry, logging guests out, a confirm before «Выйти», ending the account's sessions on other devices, a redirect back after logging in again
- /admin/settings in the menu, and the Console look or AdminShell on /admin/settings (only «Администратор» and «Выйти» are added to its head)
- A warning sound or push, N per moderator, a separate warning colour per skin, colouring moderation cards or «Ждут проверки» by age, any other change to the oldest-wait readout
- A types or stages breakdown in any download (the partner report keeps its columns)
- Seconds or a date on the hall clock; the clock on the countdown, logo or push slides
- Keeping the market row on top while the market is open
- Times in the profile history (015:18)
- Any other change to what these pages do

## How to check it

- When the oldest photo has waited 11 minutes with the default, then «Самая старая ждёт» on /admin/live and /moderate is amber with «Долго»; at 9 minutes it is plain; at exactly 10:00 it is amber.
- When I set N to 3 in /admin/settings, then a 4-minute wait is amber on the next refresh, and «Журнал» shows 10 → 3 under my name.
- When I open /admin/live on a laptop, then the menu shows «Администратор» and «Выйти», and both tables have «Уникальных участников», like the Live artboard.
- When I open /admin/live on a phone, then «Выйти» is visible without scrolling the menu, and each type and stage card shows Уникальных участников.
- When I press «Выйти» on /admin/live, then I see the login card, and /admin/tasks also asks for the password.
- When I press «Выйти» on /admin/settings, /desk, /stand/:code and /moderate, then I see that page's login card, and another tab on that session gets the login card on its next request.
- When two guests have done three photo tasks between them, then the photo row shows Выполнений 3 and Уникальных участников 2.
- When I open /hall on a 1920×1080 screen, then the event time shows next to «Топ-10» and all ten rows fit; when the network drops, the clock keeps moving.
- When I open /app on an iPhone, then I see the wallet, the stage bar, the task cards, then «Партнёрский маркет» and «Рейтинг», in that order.

## Size

Screens: 10

- /admin/live
- /admin/tasks
- /admin/tasks/qr
- /admin/guests
- /admin/settings
- /desk
- /stand/:code
- /moderate
- /hall
- /app

Endpoints: 3

- POST /api/staff/logout
- GET /api/admin/live
- GET /api/moderation/queue

Tables: 0 (one new key in settings, no migration; logout deletes rows in sessions, no schema change)

## Settings (piece 13)

- moderation_warn_minutes: 1–120, default 10, from now on

## Reuse

- Oldest-wait warning: build — one key in piece 13's settings store plus each skin's existing warning tone. No package does this.
- Logout: build — staff sessions are our own token rows, so logout deletes one row. No auth package needed.
- Unique participants: build — one distinct-guest count added to the existing live query (sqlalchemy, in the stack).
- Hall clock: build — the existing Dushanbe HH:MM formatter (browser Intl) and the hall's server-corrected clock.
- Feed order: build — moves two existing rows.

## Decided

- New language-file keys: the setting's label, «Долго», «Выйти». Reused: staff.adminTitle «Администратор» and live.guests «Уникальных участников».
