# Contract: One look and no skins
Status: building
Base: 62393dadef
Tracker: https://app.notion.com/p/42dc62b4be6081c7a834cb5a124c9623
Head: 039-the-app-in-the-marketing-forum-design
Approved: 2026-12-05 by Manu, go on chain 039-the-app-in-the-marketing-forum-design
Repo: gamify

From the head: The app in the Marketing Forum design

## What users see
- The skin system is gone: «Настройки» on /admin/settings no longer offers a skin, and GET /api/version stops sending one. A phone that saved a skin ignores it.
- The skin setting comes out of the settings list; PUT /api/admin/settings/{key} no longer takes it.
- The site's parts, built once and used by every later sub-piece: the royal top bar (mountain logo when it is in the repo, else the «MARKETING FORUM» wordmark in Unbounded; the wallet on the right for guests, the role and «Выйти» for staff and admins), the band (royal, white or pale blue), the small-caps eyebrow, the pale-blue card with 20px corners and a pill tag, the all-yellow card, the yellow main pill and the outline second pill, pill filters and tabs, the big yellow Unbounded stat number with a caption, the timeline with yellow dots, and the white logo tile with 14px corners and a 1px edge.
- Tokens are the forum skin's from 037: royal #1E20B6, deep #14158A, yellow #FED046, ink #121436, muted #4A4E7A and #C9CBF5, pale #EEF0FB; type scale and spacing follow the site, sized down for a 320px phone.
- Fonts ship with the app: Unbounded (only its Latin and Cyrillic files) for the app's own Russian headings, the wordmark and every number; Montserrat (Latin, Cyrillic and Cyrillic Extended files) for body text and in 800 for any heading TAG types. No other font loads.
- Icons are line icons from lucide-react; the pixel icons, stripes, wood frames, scanlines and CRT frames are deleted with the old skins.
- /admin/settings uses the top bar, bands, cards and pills. An address that matches no page still goes to /app, as piece 028 says. Every other screen keeps its layout and picks up the new colours and fonts until its own sub-piece.
- All text keeps 4.5:1 contrast or more.

## What's out
- The site's nav links, RU/TJ/EN switch, ticket links, footer and Instagram link
- A Tajik or English version of the app
- Photos, video, gradients, or animation beyond what exists today
- Any change to a screen's words, order or behaviour
- Keeping the old skins anywhere
- The band layout of any screen but /admin/settings
- A not-found page: an unknown address keeps going to /app (owner, 2026-12-05: «To app»)

## How to check it
- When I open «Настройки» on /admin/settings, then there is no skin choice, and the page has the royal top bar with «Выйти», bands, cards and pills.
- When I open the network panel on any screen, then only Montserrat and Unbounded load.
- When I open GET /api/version, then it has no skin.
- When I open /nothing-here, then I am at /app, in the forum look.

## Size
Screens: 2
- /admin/settings
- * (the not-found page)
Endpoints: 2
- GET /api/version
- PUT /api/admin/settings/{key}
Tables: 0
