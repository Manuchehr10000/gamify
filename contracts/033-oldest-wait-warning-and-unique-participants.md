# Contract: Oldest-wait warning and unique participants
Status: building
Base: ada5cfa6ce
Tracker: https://app.notion.com/p/42bc62b4be60817197c3f289bfdffabf
Head: 031-the-app-matches-the-console-mockups
Approved: 2026-12-03 by Manu, go on chain 031-the-app-matches-the-console-mockups
Repo: gamify

From the head: The app matches the Console mockups

## What users see
- On /admin/live and /moderate, once the oldest waiting submission has waited N minutes or more (compared in seconds), «Самая старая ждёт» turns the skin's warning colour (amber in Console) and shows a clock icon and «Долго». Below N it looks as today. On /moderate with «Топ-20» on, it goes by the oldest wait shown.
- N is a setting in «Настройки» on /admin/settings: «Модерация: предупреждать, когда самая старая ждёт N мин и дольше», 1–120, default 10, effect «from now on». Changes show in «Журнал». Its key is moderation_warn_minutes in piece 13's settings store (no migration).
- GET /api/admin/live and GET /api/moderation/queue return N next to the oldest wait; the page compares them.
- On /admin/live, «Выполнения по типам заданий» and «Выполнения по этапам» get «Уникальных участников» (also on the phone cards): different guests with at least one counted completion of that type or in that stage, counted as in the partner table. None shows 0. A guest can count in several stages or types, so the column doesn't add up to «Гостей вошло».
- New language-file keys: the setting's label and «Долго»; the column reuses live.guests.

## What's out
- A warning sound or push, N per moderator, a separate warning colour per skin, colouring moderation cards or «Ждут проверки» by age, any other change to the oldest-wait readout
- A types or stages breakdown in any download (the partner report keeps its columns)
- Any other change to what these pages do

## How to check it
- When the oldest photo has waited 11 minutes with the default, then «Самая старая ждёт» on /admin/live and /moderate is amber with «Долго»; at 9 minutes it is plain; at exactly 10:00 it is amber.
- When I set N to 3 in /admin/settings, then a 4-minute wait is amber on the next refresh, and «Журнал» shows 10 → 3 under my name.
- When two guests have done three photo tasks between them, then the photo row shows Выполнений 3 and Уникальных участников 2.
- When I open /admin/live on a phone, then each type and stage card shows Уникальных участников.

## Size
Screens: 0
Endpoints: 2
- GET /api/admin/live
- GET /api/moderation/queue
Tables: 0
