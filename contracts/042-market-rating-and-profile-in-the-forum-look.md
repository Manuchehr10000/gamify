# Contract: Market, rating and profile in the forum look
Status: building
Base: 1e188f519a
Tracker: https://app.notion.com/p/42dc62b4be6081cab9ccd4054615028b
Head: 039-the-app-in-the-marketing-forum-design
Approved: 2026-12-05 by Manu, go on chain 039-the-app-in-the-marketing-forum-design
Repo: gamify

From the head: The app in the Marketing Forum design

## What users see
- /market, /app/rating and /app/profile are stacks of the site's bands, each opening with an eyebrow, then a heading and muted lead text.
- Prizes are the site's pale-blue cards; a prize the guest can afford is the all-yellow card. Partner logos in the market sit on the site's white tiles: GET /api/market sends each prize's partner logo (owner, 2026-12-05: «2 approve»). Prize names are in Montserrat 800.
- Points, rank and level are big yellow Unbounded numbers with a short caption, as the site's «500 мест в зале». Filters and tabs are pills; the active one is yellow.
- The level-up and badge moment is a full-screen royal band with a big yellow number or badge and one pill.
- Layout order, words and behaviour stay as they are, except where a band replaces a frame.

## What's out
- Any change to a screen's words, order or behaviour
- Photos, video, gradients, or animation beyond what exists today

## How to check it
- When I open /market, /app/rating and /app/profile on an iPhone, then each has the blue top bar, alternating bands, yellow eyebrows, pills and big yellow numbers, with no Console frames or pixel icons.
- When a guest has enough coins for a prize, then its card in /market is all yellow.
- When a guest reaches a new level, then a full-screen royal band shows the big yellow level number and one pill.
- When I open these screens at 320px wide, then nothing overlaps or scrolls sideways.

## Size
Screens: 3
- /market
- /app/rating
- /app/profile
Endpoints: 1
- GET /api/market
Tables: 0
