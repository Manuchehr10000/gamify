# Contract: Sign in again when the login is refused
Status: building
Base: b44b7e2575
Approved: 2026-12-11 by Yakub, in Claude Code ("залей и задеплой")
Repo: gamify
Claim: d8519c97

Owner's words: "доработай момент что при невалидной сессии его сбрасывало на главную страницу", in Claude Code, 2026-12-11

## What users see

- A guest whose login the server no longer knows (the session ended, or the ID was reset) lands on /r to type their ID again, instead of «Бейдж не найден» with no way on. This holds on the feed, rating, profile, market, welcome, task, quiz and task-QR pages.
- The Home Screen app on an iPhone, opened with no login at all, lands on /r too (the fix from fix/iphone-home-screen-login).
- A task QR scanned with no login lands on /r.

## What's out

- Coming back to the scanned task QR after typing the ID: the guest scans it again.
- A wrong badge link (?error=badge) still shows its message.
- Staff pages (desk, moderation, admin, stands) work as before.

## How to check it

- When I open /app with a guest login the server no longer knows, then I see the /r ID page, and after typing my ID I am in the game with my points.
- When I open the Home Screen app with no login, then I see the /r ID page.
- When I scan a task QR with no login, then I see the /r ID page.

## Size

Screens: 0
Endpoints: 0
Tables: 0
