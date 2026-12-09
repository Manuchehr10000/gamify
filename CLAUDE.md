# Event Gamification

<!-- Rules and stack only. If the code can show it, it does not belong here. Keep it under 150 lines.
Updates happen at the gate: when a piece passes the CTO check, Claude proposes edits and the owner
approves in one line. After each model release run `/doctor prompt-audit` (Claude Code 2.1.283 or later) to catch stale rules. -->

Ship's rules come from the mg-ship-kit plugin at session start, not from this file. This file holds only what's true of this project.

## What this is
- Online gamification for events: guests play games and solve puzzles to earn coins, then exchange coins for prizes. Built for one client (TAG).
- Not yet decided: set in chat with ship-spec.
- Not yet decided: set in chat with ship-spec.

## Stack
- Backend: Python, FastAPI, Postgres (SQLAlchemy, Alembic) in `backend/`.
- Frontend: React + TypeScript on Vite, Tailwind with shadcn/Base UI, Recharts, lucide-react, in `frontend/`.

## Commands
- Backend (in `backend/`): `python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`; copy `.env.example` to `.env`; `.venv/bin/alembic upgrade head`; `.venv/bin/uvicorn app.main:app --reload --port 8000`.
- Frontend (in `frontend/`): `npm install`; `npm run dev` (port 5173, passes `/api` to :8000); `npm run build`; `npm run lint`.
- Tests: `cd backend && .venv/bin/pytest` (needs a local Postgres database `gamify_test`). Run them before calling a piece done.
- Locally use `TEST_DATABASE_URL="postgresql+psycopg:///gamify_test?host=/var/run/postgresql"`, and run `service postgresql start` after a container restart.

## Rules the code can't show
- The Worker (deploy/src/index.ts) resends a request the container dropped only for GET/HEAD and the sends in SAFE_SENDS. A new POST goes on that list when repeating it after a success answers with the first result or an "already" answer that reads as done.
- Push a piece's 'on dev' commit only after GitHub's Ship check on the piece's commit has finished. Pushed sooner, CI measures from an older pass and fails with 'no contract is building'.
- Backend tests read `console.css` with helpers that match the first rule for a selector, so change the original rule rather than adding a later override.
- The container starts in the Cloudflare location nearest to the request that wakes it, unless `constraints.regions` in `deploy/wrangler.jsonc` pins it. Neon is in AWS eu-central-1 (Frankfurt), so keep it pinned to WEUR: unpinned, each query paid about 110 ms and 100 guests waited 30–40 s.
- Every push to dev or main redeploys and restarts that environment's container, dropping the requests in flight; Cloudflare swaps it up to a minute after the Deploy run finishes. Never push during a live event, and start a load test at least a minute after the last push's Deploy run has finished.
- On dev, 500 guests hit a ceiling of about 70 requests a second: each request holds one of the 30 DB slots for about 30 round trips of ~16 ms to Neon, while Neon itself sits idle. A bigger Neon compute doesn't raise it; fewer round trips or fewer requests do.
- Every open phone and hall screen asks `GET /api/version` every 10 s; the Worker answers it from memory (5 s fresh, up to 60 s stale, deploy/src/index.ts). Any new request every phone sends on a timer gets the same treatment in the Worker, never a straight pass to the container.
- Guests' requests read what the admin sets (stages, tasks, partners, levels, badges, settings, the push banner) through `backend/app/shared.py`: a 2 s copy that `settings.bump` clears when an admin save commits. Any new admin save must call `settings.bump`, and the copy is only right while dev runs one container (`max_instances` 1).
- Backend tests run with «Coins and market» on (`tests/conftest.py` sets `coins_market` to 1, for the older coin tests); a test of the points-only app sets it to 0 itself, as `test_points_only.py`'s `off` fixture does.
- <Add a rule here only when Claude has broken it twice, or a new teammate would need it on day one.>
