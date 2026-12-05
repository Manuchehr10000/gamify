# Contract: The app in the Marketing Forum design
Status: building
Base: c335363e26
Approved: 2026-12-05 by Manu
Repo: gamify
Depends on: The app matches the Console mockups, Polls and text after a task, `Forum skin, in the Marketing Forum look`
Chain: head
Tracker: https://app.notion.com/p/42cc62b4be6081838787ffd7ff2f449f
Claim: 23e3608d

Owner's words (TAG): «forum skin needs to be a full copy of website design. Now it is a mix of old gamify and website», then «2» (drop the skin system), «2» (all 18 screens), «agree» (heading fonts and the site-to-app mapping), from chat 2026-12-04 and 2026-12-05

CHANGE to: 027 and 037 (the skin system and the forum skin are replaced), 014–017 (every screen's look)

Design: the live site https://mktb.pro, read 2026-12-04

## What users see

- One look on every screen: the mktb.pro design. No skins; «Настройки» no longer offers a skin.
- Top bar on every screen: royal blue, the mountain logo and «MARKETING FORUM» in Unbounded; guests see the wallet on the right, staff and admins see their role and «Выйти».
- Each screen is a stack of the site's bands: royal blue and white or pale-blue bands alternate; each opens with a small-caps eyebrow (yellow on blue, royal on white), then a heading and muted lead text.
- Fonts: Unbounded for the app's own Russian headings, the wordmark and every number; Montserrat for body text; Montserrat 800 for any heading TAG types (task, prize, stage, badge and guest names).
- Cards: the site's pale-blue cards, 20px corners, a pill tag on top. A boosted task, or a prize the guest can afford, is the site's all-yellow card.
- Buttons: yellow pill with deep-blue text for the main action; white-outline pill (royal-outline on white) for the second. Filters and tabs are pills; the active one is yellow.
- Numbers: wallet, points, rank and stat tiles are big yellow Unbounded numbers with a short caption, as the site's «500 мест в зале».
- Stage bar and stage schedule: the site's timeline, yellow dots with times; the current stage is a filled dot.
- Partner logos: the site's white tiles, 14px corners, 1px edge, on /hall and in the market.
- /app/welcome and the /hall title slide use the site's hero: big heading, lead text, the main pill.
- Icons are line icons. No pixel tiles, stripes, wood frames, scanlines or CRT frames remain anywhere.
- The level-up and badge moment is a full-screen royal band with a big yellow number or badge and one pill.
- Layout order, words and behaviour stay as they are, except where a band replaces a frame.

## Rules

- Tokens are the forum skin's from 037: royal #1E20B6, deep #14158A, yellow #FED046, ink #121436, muted #4A4E7A and #C9CBF5, pale #EEF0FB. Type scale and spacing follow the site, sized down for a 320px phone.
- Fonts ship with the app. Unbounded loads only its Latin and Cyrillic files; Montserrat its Latin, Cyrillic and Cyrillic Extended files.
- The logo is an SVG that TAG gives Manu, kept in the app. Until it is in the repo, the top bar shows the wordmark alone.
- The skin setting comes out of the settings list, and GET /api/version stops sending a skin. A phone that saved a skin ignores it.
- All text keeps 4.5:1 contrast or more.

## What's out

- The site's nav links, RU/TJ/EN switch, ticket links, footer and Instagram link
- A Tajik or English version of the app
- Photos, video, gradients, or animation beyond what exists today
- Any change to a screen's words, order or behaviour
- Keeping the old skins anywhere

## How to check it

- When I open /app/welcome, /app, /app/tasks/:id, /app/quiz/:id, /q/:code, /market, /app/rating and /app/profile on an iPhone, then each looks like mktb.pro: blue top bar, alternating bands, yellow eyebrows, pills and big yellow numbers, with no Console frames or pixel icons.
- When I open /hall on a 1920×1080 screen, then the top-10 is a royal band with big yellow Unbounded places and points, partner logos sit on white tiles, and all ten rows fit.
- When I open /desk, /stand/:code, /moderate and each /admin page on a laptop and on a phone, then they use the same top bar, bands, cards and pills, with «Выйти» in the top bar.
- When a task is called «Тоҷикӣ, ҳамаи ҷойҳо, қоидаҳо, ғолиб», then every letter shows in Montserrat, in one font.
- When I open «Настройки», then there is no skin choice.
- When I open the network panel, then only Montserrat and Unbounded load.
- When I open every screen at 320px wide, then nothing overlaps or scrolls sideways.

## Size

Screens: 18

- /app/welcome
- /app
- /app/tasks/:id
- /app/quiz/:id
- /q/:code
- /market
- /app/rating
- /app/profile
- /hall
- /desk
- /stand/:code
- /moderate
- /admin/live
- /admin/tasks
- /admin/tasks/qr
- /admin/guests
- /admin/settings
- * (the not-found page)

Endpoints: 3

- GET /api/version
- PUT /api/admin/settings/{key}
- GET /api/market

Tables: 0

## Reuse

- Line icons: adopt lucide-react (node, ISC)
- Site components (top bar, band, eyebrow, card, pill, stat, timeline, logo tile): build — they are the site's own markup; no package does this
