# Contract: Forum skin, in the Marketing Forum look
Status: building
Base: 7f860dda08
Approved: 2026-12-04 by Manu
Repo: gamify
Depends on: The app matches the Console mockups
Tracker: https://app.notion.com/p/42cc62b4be60810d8741e5599421f09f
Claim: da56d28a

Owner's words (TAG): «spec design template based on forum design» https://mktb.pro/#format, «this. spec it», from chat 2026-12-04

CHANGE to: 027 (adds a fifth skin; 027 listed the client's brand colours as out)

Design: the live site mktb.pro, styles read 2026-12-04

## What users see

- «Настройки» on /admin/settings offers a fifth skin, «Маркетинг Форум», with the same preview card as the others. Console stays the default.
- Dark theme «Форум» (guests and /hall): royal blue ground, white text, yellow pill buttons with deep-blue text, yellow coin and point numbers, panels in 12% white, no textures, no hard shadows.
- Light theme «Форум светлый» (/desk, /stand/:code, /moderate, every /admin page): pale blue ground, white cards, dark ink text, royal blue pill buttons with white text; yellow kept for coins.
- Fonts: Montserrat 400–800 for all text and headings. Unbounded 800 only for digits: wallet, points, ranks, timers, the hall top-10 and stat numbers.
- Layout, words and behaviour stay as in every skin. Switching, confirmation, «Журнал» and offline behaviour work as piece 027 says.

## Decided

- Dark tokens: ground #1E20B6, surface #14158A, raised #2A2CC4, sunken #10116E, line 12% white, ink #FFFFFF, muted #C9CBF5, primary #FED046, on-primary #14158A, coin #FED046, xp #A9B4FF, success #5FE3A1, danger #FF9B8F, warning #FED046, focus #FFFFFF.
- Light tokens: ground #EEF0FB, surface #FFFFFF, ink #121436, muted #4A4E7A, primary #1E20B6, on-primary #FFFFFF, coin-ink #8A6200, success #0B7A4B, danger #C02A1A, warning #8A5800.
- Corners: buttons 999px, cards 16px, panels 20px. Shadows: none on dark; light uses one soft shadow, 0 6px 18px at 15% #14158A.
- All text pairs measured at 4.5:1 or above; the lowest is danger on raised, 4.58.
- Fonts ship via @fontsource (unbounded, montserrat, both OFL-1.1), loaded only in this skin; Unbounded loads its digit range only. Unbounded has no Tajik letters (ҳ ҷ ӣ қ ғ ӯ), checked in its font files, so it never sets letters.
- Skin name «Маркетинг Форум» and the two theme names are new ru.json keys.

## What's out

- The forum's logo, the beMa! wordmark, partner logo styling, the RU/TJ/EN switch, the schedule timeline
- Unbounded on any letters
- Gradients, photos, new layouts
- A per-guest skin choice

## How to check it

- When I pick «Маркетинг Форум» and confirm, then within 10 s /app shows royal blue with yellow pill buttons, /hall shows the blue board, and /admin/live shows the pale-blue light theme.
- When I open /app, then the wallet number is in Unbounded and the headings are in Montserrat.
- When a task title reads «Тоҷикӣ, ҳамаи ҷойҳо, қоидаҳо, ғолиб», then every letter shows in Montserrat, with no fallback font.
- When I open the network panel in this skin, then only Montserrat and Unbounded's digit file load.
- When I open /app/welcome, /app and /market at 320 px wide and /hall at 1920 px, then nothing overlaps or scrolls sideways.
- When I switch back to Console, then everything returns to Console with no forum colours left.

## Size

Screens: 0

Endpoints: 0

Tables: 0 (one more value for the existing skin key in settings)
