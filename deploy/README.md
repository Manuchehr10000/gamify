# Deploy (Cloudflare)

One Worker per environment serves the built frontend and passes `/api/*` and `/b/*` to the FastAPI backend, which runs in a Cloudflare Container (`Dockerfile`, built from `backend/`). Postgres lives on Neon. App and API share one address.

`.github/workflows/deploy.yml` deploys `dev` after the Ship check passes on it. Never deploy by hand.

## One-time setup (owner)

1. **Cloudflare**: on the Workers Paid plan ($5/month; Containers need it). Note the account ID and the `workers.dev` subdomain (Workers & Pages → your subdomain).
2. **Cloudflare API token**: My Profile → API Tokens → Create Token → "Edit Cloudflare Workers" template, scoped to this account. If the first deploy says the token can't push the container image, add the Containers permission the error names.
3. **Neon**: create a project, then copy the connection string of its database for dev.
4. **GitHub** (repo → Settings → Environments → New environment `dev`):
   - secrets: `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`, `DATABASE_URL` (the Neon string), `DESK_PIN` (long), `ADMIN_PASSWORD`, `STAND_PIN` (the partner stands' PIN in the market; not the desk PIN), `MODERATORS` (each moderator's name and own PIN, `Модератор 1:PIN;Модератор 2:PIN;Модератор 3:PIN`), `JOBS_SECRET` (a long random string; the every-minute job trigger sends it to the backend, which refuses job runs without it), `VAPID_PUBLIC_KEY` and `VAPID_PRIVATE_KEY` (one web push key pair, both base64url; a new pair drops every phone's subscription), `VAPID_SUBJECT` (`mailto:` an address the push services can write to; without all three the app never asks for pushes and sends none)
   - variable: `APP_URL` = `https://gamify-dev.<your-subdomain>.workers.dev`

The first deploy sets the secrets in the step after the Worker goes up: open the app only when the Deploy job is green.

The staff PINs and the admin password are read once: the first start after the staff migration stores them hashed in the database, and after that the environment values are ignored. They leave this list in a follow-up commit, once that start has run on dev and production.

## Run it locally

Needs Docker running. In `deploy/`: `npm install`, put test values in `.dev.vars` (git-ignored: `DATABASE_URL`, `DESK_PIN`, `ADMIN_PASSWORD`, `STAND_PIN`, `MODERATORS`, `JOBS_SECRET`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT`, `APP_URL=http://localhost:8787`), build the frontend, then `npx wrangler dev --env dev`. The container reaches a Postgres on your Mac at `host.docker.internal`.

## Jobs on and off

The cron calls the job runner every minute, so the container and Neon never sleep. Between events, switch the jobs off to save Neon's compute hours.

- **Off**: set the Worker secret `JOBS_ON` to `off` (any capitals, spaces around it don't matter). In `deploy/`: `npx wrangler secret put JOBS_ON --env dev`, then type `off`. Or in the Cloudflare dashboard: Workers & Pages → gamify-dev → Settings → Variables and Secrets → Add, type **Secret**, name `JOBS_ON`, value `off`. Pick Secret, not Text: the next deploy wipes a Text variable.
- **On**: delete the secret (`npx wrangler secret delete JOBS_ON --env dev`, or delete it in the dashboard). No secret, or any value but `off`, runs the jobs every minute.
- A deploy keeps the value: the deploy job sets only the secrets it lists.
- Each environment has its own switch. Production gets it with its first release; use `--env production` there.

While it is off, the Worker log shows `jobs: off` each minute and the backend is not called. The jobs still run once a day, in the 00:00 UTC minute (05:00 Dushanbe): photos are deleted on their date, and prize claims lapse within a day. Pushes due while it is off expire unsent, and nothing catches up.

Turn it on before each event and before each test session on dev.

## Watch for

The Worker retries once when the runtime drops its connection to the container before the request reaches the app (seen locally after each badge redirect). After a deploy, Workers & Pages → gamify-dev → Logs shows any `Error proxying request to container` lines; tell Claude if they appear.
