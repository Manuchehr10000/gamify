# Contract: Guest arrival and tasks in the forum look
Status: building
Base: 5fe750ee3c
Tracker: https://app.notion.com/p/42dc62b4be608114a8a1fed3a3cb734d
Head: 039-the-app-in-the-marketing-forum-design
Approved: 2026-12-05 by Manu, go on chain 039-the-app-in-the-marketing-forum-design
Repo: gamify

From the head: The app in the Marketing Forum design

## What users see
- /app/welcome uses the site's hero: big heading, lead text, the main pill.
- /app, /app/tasks/:id, /app/quiz/:id and /q/:code are stacks of the site's bands: royal and white or pale-blue bands alternate, each opening with an eyebrow, then a heading and muted lead text.
- The top bar shows the wallet as a big yellow Unbounded number.
- Task cards are the site's pale-blue cards with a pill tag; a boosted task is the all-yellow card. Task names are in Montserrat 800.
- The stage bar is the site's timeline: yellow dots with times, the current stage a filled dot.
- Quiz timers and scores are yellow Unbounded numbers; answer choices and the main action are pills.
- Layout order, words and behaviour stay as they are, except where a band replaces a frame.

## What's out
- Any change to a screen's words, order or behaviour
- Photos, video, gradients, or animation beyond what exists today

## How to check it
- When I open /app/welcome, /app, /app/tasks/:id, /app/quiz/:id and /q/:code on an iPhone, then each has the blue top bar, alternating bands, yellow eyebrows, pills and big yellow numbers, with no Console frames or pixel icons.
- When a task is called «Тоҷикӣ, ҳамаи ҷойҳо, қоидаҳо, ғолиб», then every letter shows in Montserrat, in one font.
- When I open these screens at 320px wide, then nothing overlaps or scrolls sideways.

## Size
Screens: 5
- /app/welcome
- /app
- /app/tasks/:id
- /app/quiz/:id
- /q/:code
Endpoints: 0
Tables: 0
