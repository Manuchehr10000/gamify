# Contract: Forum-day fixes: load bursts, stage safety, bad input
Status: building
Lesson: test backend/tests/test_forum_day_fixes.py
Base: 986a56b838
Approved: 2026-12-05 by Manu
Repo: gamify
Depends on: The app in the Marketing Forum design, Polls and text after a task
Tracker: https://app.notion.com/p/42dc62b4be608119a0c7d933527148eb
Claim: 4e2c12a8

Fixes: The forum-day simulation broke the app six ways: about 60 guests at once stall it; re-uploading the tasks file undoes a stage started by hand; a double click moves two stages; huge IDs and a NUL character give server errors; desk search lists every guest for % or _.
Owner's words (TAG): «spec all problems as a fix piece», from backlog, added 2026-12-05

## What users see

- When 300 guests open the app at the same moment, after a push, every one gets their feed within a few seconds. Nobody sees «Что-то пошло не так».
- When the admin uploads the tasks file after starting a stage by hand, the running stage and every ended stage keep their times. The preview says so: «Этап 2 уже идёт — время не меняется».
- Clicking «Запустить следующий этап сейчас» twice moves the game one stage, not two.
- A task, quiz, prize or photo number that doesn't exist answers «not found», however large it is.
- A text answer with a hidden NUL character is accepted with the character removed, or refused with a clear message. It never gives a server error.
- At the desk, typing % or _ searches for those characters, not for everyone.
- At most 5 staff logins at once from one device or IP; more get «Слишком много попыток».
- A staff phone that logged in before skips the waiting line on its next logins.

## What's out

- A second container or a bigger server.
- A lockout on staff logins, or any limit beyond the cap of 5 at once.
- Turning off the confirm button in the browser (the server enforces the one-stage rule).
- Any change to how stage times are typed in the file.

## How to check it

- When I run the forum-day simulation with 300 feed loads at once, then all of them answer and the server log has no QueuePool errors.
- When I start stage 2 by hand and upload the same tasks file again, then stage 2 is still running and the market is open.
- When I send the confirmed stage advance twice at once, then the game is exactly one stage further.
- When I open /api/tasks/99999999999 as a guest, then I get 404.
- When I send a text answer with a NUL character, then I get no server error.
- When I search ___ at /desk, then I don't see every guest.

## Size

Screens: 0

Endpoints: 0

Tables: 0
