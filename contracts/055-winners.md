# Contract: Winners
Status: building
Base: fc3369ab72
Approved: 2026-12-07 by Manu
Repo: gamify
Depends on: Points only
Tracker: https://app.notion.com/p/42fc62b4be60815d89d7f2be6636613f
Claim: 573f4ce5

From my notes on the client (TAG): «Finishes all task can be only 1st, 2nd, and 3rd. If nobody finishes task by 17:00, winners are top 3 from leaderboard. There might be 1 or 2 winners who finished all tasks before 17:00 and 3rd will be determined from leaderboard at 17:00. When someone finished all tasks before 17:00 his win is fixed as top 1 in leaderboard and other participants play for 2nd and 3rd palces», from meeting 2026-12-07. Agreed the same day: finish time is the time of the last send; the place is confirmed once every task is approved; a rejection drops the guest back to the points race; a points tie goes to whoever reached the score first; «all tasks» is every active task except market tasks, a quiz counts once finished whatever the score, and no task has a guest limit.

## What users see

- The guest's profile shows «12 of 30 tasks done» (every active task except market tasks).
- When a guest sends their last task, they see «You've finished! Your place is confirmed once every task is approved.»; that send's time is their finish time.
- Once all their tasks are approved, they hold the next free place (1st, 2nd, then 3rd) in order of finish time; a rejection drops them back into the points race.
- /app/rating and /hall show locked places first with a «Finished» mark; the points ranking fills the places after them, ties to whoever reached the score first.
- At 17:00 the game closes: no new sends, quiz starts or scans, with «The game is over». Moderators finish the queue, then the admin presses Freeze; its top 3 is final and keeps the locked places.
- The task upload warns the admin when any active task has a guest limit.

## What's out

- Prize names and photos: TAG still owes them.
- No automatic freeze at 17:00: the admin presses Freeze after the queue is empty.

## How to check it

- When a test guest sends every task and all are approved, then they show 1st with «Finished», even with fewer points than others.
- When one of their photos is rejected, then they drop back into the points ranking.
- When two guests finish, then the earlier sender is 1st.
- When I send a task after 17:00, then I see «The game is over».
- When I upload a task file with a limit, then I see a warning.

## Size

Screens: 0

Endpoints: 0

Tables: 0

Changes, not counted: /app/profile, /app/rating, /hall, POST /api/admin/rating/freeze, POST /api/admin/tasks/import/preview, the send, quiz-start and scan endpoints.
