# Contract: Polls and text after a task
Status: building
Base: 743755630b
Approved: 2026-12-04 by Manu
Repo: gamify
Depends on: none
Tracker: https://app.notion.com/p/42bc62b4be60812eb5b2ce1b9b9e761c
Claim: ff2fe806

Client's words (TAG): «Условия зачёта: засчитывается любой ответ, один голос на участника. … Для организаторов: итоги голосования (сколько гостей выбрали каждый дизайн) — в отчёт банку, данные обезличенные.», from backlog, added 2026-12-04

Client's words (TAG): «Пояснение показывается после ответа участника.», from backlog, added 2026-12-04

## What users see

- In the task file, «Выполнение» takes a new value «Опрос». A poll uses the «Вопросы» sheet like a quiz, with «Правильный (1–4)» left blank.
- On /app/quiz/:id a guest picks one option. Any answer earns the task's full points and coins. The result says «Спасибо за ответ», not «верно X из Y».
- «Вопросы» gets a «Пояснение» column. After a quiz or a poll, the result screen shows each question's explanation.
- «Задания» gets a «Сообщение после выполнения» column. The guest sees it on the quiz or poll result screen, and on /app/tasks/:id once any other task counts. For a photo: only after approval.
- The partner report gets, for each poll of that partner, the question, each option and how many guests chose it. No names.
- The export writes both columns and «Опрос» back, so the file uploads again unchanged.

## Rules

- A poll row with «Таймер, сек» or «Блиц» set is refused, naming the row.
- A poll question with «Правильный» set is refused; a quiz question without it is refused, as today.
- A poll doesn't count toward «Квизы подряд» and doesn't break the streak.
- «Пояснение» and «Сообщение после выполнения»: up to 500 characters, may be blank; blank shows nothing.

## What's out

- Images as poll options (Freedom's designs stay as text «Дизайн 1–3»)
- Live vote results shown to guests
- Explanations between questions (it would eat blitz speed time)
- Editing these fields in a form; they come from the file only

## How to check it

- When I upload a file with Freedom's poll, then the preview lists it as added; on /app the guest picks «Дизайн 2», gets 25 points and 38 coins, and sees «Спасибо за ответ» and the message.
- When 3 guests vote 2/1/0, then Freedom's partner report shows «Дизайн 1 — 2, Дизайн 2 — 1, Дизайн 3 — 0».
- When a guest answers a GEOMOTIVE quiz, then the result screen shows its «Пояснение», right or wrong.
- When a moderator approves a Colorit photo, then /app/tasks/:id shows «Вы познакомились с Colorit…»; while it waits for review, the message doesn't show.
- When a poll row has «Блиц: да», or a quiz question has no «Правильный», then the upload is refused and names the row.
- When I export and upload the same file again, then the preview shows no changes.

## Size

Screens: 0

Endpoints: 0

Tables: 0 (one new column on tasks and on questions; changes /app/quiz/:id, /app/tasks/:id, the task import and export, the three quiz endpoints, GET /api/tasks/{task_id} and GET /api/admin/partners/{partner_id}/report)
