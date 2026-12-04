# Contract: Log out on staff and admin pages
Status: building
Base: 731de093d7
Tracker: https://app.notion.com/p/42bc62b4be6081b1b79fe0189bdb9f7e
Head: 031-the-app-matches-the-console-mockups
Approved: 2026-12-03 by Manu, go on chain 031-the-app-matches-the-console-mockups
Repo: gamify

From the head: The app matches the Console mockups

## What users see
- Every admin page shows «Администратор» and «Выйти»: in the menu on /admin/live, /admin/tasks, /admin/tasks/qr and /admin/guests (below 768 px fixed at the end of the top bar, outside the part that scrolls), and in the page head on /admin/settings.
- /desk, /stand/:code and /moderate each have a «Выйти» button.
- «Выйти» ends this device's session on the server and shows that page's login card; the old session stops working. On admin it signs this device out of every admin page.
- POST /api/staff/logout ends the session of the token it is called with, for any staff role. Again, or with a token already gone: still OK. A guest token is left alone (OK, nothing deleted).
- New language-file key «Выйти»; «Администратор» reuses staff.adminTitle.

## What's out
- The admin's name (role only), a "who am I" endpoint, session expiry, logging guests out, a confirm before «Выйти», ending the account's sessions on other devices, a redirect back after logging in again
- /admin/settings in the menu, and the Console look or AdminShell on /admin/settings (only «Администратор» and «Выйти» are added to its head)
- Any other change to what these pages do

## How to check it
- When I open /admin/live on a laptop, then the menu shows «Администратор» and «Выйти».
- When I open /admin/live on a phone, then «Выйти» is visible without scrolling the menu.
- When I press «Выйти» on /admin/live, then I see the login card, and /admin/tasks also asks for the password.
- When I press «Выйти» on /admin/settings, /desk, /stand/:code and /moderate, then I see that page's login card, and another tab on that session gets the login card on its next request.

## Size
Screens: 8
- /admin/live
- /admin/tasks
- /admin/tasks/qr
- /admin/guests
- /admin/settings
- /desk
- /stand/:code
- /moderate
Endpoints: 1
- POST /api/staff/logout
Tables: 0
