import { Container, getContainer } from '@cloudflare/containers'

interface Env {
  BACKEND: DurableObjectNamespace<Backend>
  APP_URL: string
  DATABASE_URL: string
  DESK_PIN: string
  ADMIN_PASSWORD: string
  STAND_PIN: string
  MODERATORS: string
  JOBS_SECRET: string
  VAPID_PUBLIC_KEY: string
  VAPID_PRIVATE_KEY: string
  VAPID_SUBJECT: string
  NEON_RESTORE_DAYS: string
  JOBS_ON?: string // the switch: "off" leaves one run a day (deploy/README.md)
}

// Runs the FastAPI backend (deploy/Dockerfile). Static assets serve the frontend;
// only /api/* and /b/* reach this Worker (run_worker_first in wrangler.jsonc).
export class Backend extends Container<Env> {
  defaultPort = 8000
  sleepAfter = '2h'
  enableInternet = true // the database lives outside Cloudflare

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env)
    this.envVars = {
      DATABASE_URL: env.DATABASE_URL,
      DESK_PIN: env.DESK_PIN,
      ADMIN_PASSWORD: env.ADMIN_PASSWORD,
      STAND_PIN: env.STAND_PIN,
      MODERATORS: env.MODERATORS,
      JOBS_SECRET: env.JOBS_SECRET,
      // Web push; any one missing and the backend sends no pushes
      VAPID_PUBLIC_KEY: env.VAPID_PUBLIC_KEY,
      VAPID_PRIVATE_KEY: env.VAPID_PRIVATE_KEY,
      VAPID_SUBJECT: env.VAPID_SUBJECT,
      // Days Neon's restore history keeps old data (wrangler.jsonc vars): the photo deletion log's last date
      NEON_RESTORE_DAYS: env.NEON_RESTORE_DAYS,
      // App and API share one address, so badge links and CORS both point at it
      PUBLIC_BASE_URL: env.APP_URL,
      FRONTEND_URL: env.APP_URL,
    }
  }
}

// What @cloudflare/containers answers (HTTP 500) when the runtime drops its connection to the container.
// Seen on dev a few times an hour, and in wrangler dev on the request after each badge redirect.
const DROPPED = ['Container suddenly disconnected', 'Error proxying request to container']

// The sends that answer with the first result, or an "already" answer that reads as done, when repeated
// after a success. Every other send still shows the error on a drop: a repeat could do it twice.
const SAFE_SENDS = [
  /^\/api\/tasks\/[^/]+\/claim$/, // photo and text claims
  /^\/api\/claims\/[^/]+\/files$/, // and their files
  /^\/api\/quiz\/[^/]+\/(start|answer|finish)$/,
  /^\/api\/scan$/, // QR scan
  /^\/api\/tasks\/[^/]+\/complete$/, // link tasks
  /^\/api\/consent$/,
  /^\/api\/me\/name$/, // a blank ID's name form: the same name again reads as done
  /^\/api\/submissions\/[^/]+\/decision$/, // the moderator's decision
  /^\/api\/push\/subscribe$/,
  /^\/api\/push\/[^/]+\/received$/,
  /^\/api\/hall\/logo-shows$/,
  /^\/api\/admin\/rating\/freeze$/,
  /^\/api\/admin\/(tasks|guests)\/import\/preview$/, // the two upload previews
]

function retryable(method: string, path: string): boolean {
  if (method === 'GET' || method === 'HEAD') return true
  return method === 'POST' && SAFE_SENDS.some((pattern) => pattern.test(path))
}

// The update check (GET /api/version): every open phone and hall screen asks every 10 s, about half of all
// requests at an event. The Worker answers it from the last answer it got, so those asks never queue in the
// container. Fresh for 5 s; after that the old answer still goes out at once while one ask refreshes it, so an
// admin's save reaches the phones within 5 s plus their 10 s poll. Kept per Worker instance, in memory: the Cache
// API does nothing on workers.dev. Older than a minute (the container stopped answering), the ask waits for it.
const VERSION_PATH = '/api/version'
const VERSION_FRESH_MS = 5_000
const VERSION_STALE_MS = 60_000

let versionBody: string | null = null
let versionAt = 0
let versionAsking: Promise<Response> | null = null

function versionAnswer(body: string): Response {
  return new Response(body, { headers: { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' } })
}

// One ask at a time per instance; a good answer replaces the kept one
function askVersion(env: Env, request: Request): Promise<Response> {
  versionAsking ??= forward(env, new Request(request.url, { method: 'GET' }), VERSION_PATH)
    .then(async (res) => {
      if (res.status !== 200) return res
      versionBody = await res.text()
      versionAt = Date.now()
      return versionAnswer(versionBody)
    })
    .finally(() => {
      versionAsking = null
    })
  return versionAsking.then((res) => (res.status === 200 ? versionAnswer(versionBody ?? '') : res.clone()))
}

async function updateCheck(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
  const age = Date.now() - versionAt
  if (versionBody === null || age > VERSION_STALE_MS) return askVersion(env, request)
  if (age > VERSION_FRESH_MS) ctx.waitUntil(askVersion(env, request).catch(() => {}))
  return versionAnswer(versionBody)
}

// To the container, sent once more after a drop for reads and the sends in SAFE_SENDS
async function forward(env: Env, request: Request, path: string): Promise<Response> {
  // One named container for everyone: it runs migrations on start
  const container = getContainer(env.BACKEND)
  if (!retryable(request.method, path)) return container.fetch(request)
  const res = await container.fetch(request.clone())
  if (res.status !== 500) return res
  const body = await res.text()
  const dropped = DROPPED.find((error) => body.startsWith(error))
  if (!dropped) return new Response(body, res)
  console.log(`retry: ${request.method} ${path} after «${dropped}»`)
  return container.fetch(request)
}

function jobsOff(env: Env): boolean {
  return (env.JOBS_ON ?? '').trim().toLowerCase() === 'off'
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext) {
    // The job runner is reached only by the scheduled trigger below, never from outside
    // Compared decoded, as the backend routes it: /api/%6Aobs/run is /api/jobs/run there
    let path: string
    try {
      path = decodeURIComponent(new URL(request.url).pathname)
    } catch {
      return new Response('Not Found', { status: 404 })
    }
    if (path.startsWith('/api/jobs/')) return new Response('Not Found', { status: 404 })
    if (path === VERSION_PATH && request.method === 'GET') return updateCheck(request, env, ctx)
    return forward(env, request, path)
  },

  // The cron in wrangler.jsonc, every minute: the backend runs each registered job and logs it in job_runs.
  // With the secret JOBS_ON set to off, only the 00:00 UTC minute reaches the backend, so Neon can sleep.
  async scheduled(controller: ScheduledController, env: Env) {
    const at = new Date(controller.scheduledTime)
    const daily = at.getUTCHours() === 0 && at.getUTCMinutes() === 0
    if (jobsOff(env) && !daily) {
      console.log('jobs: off')
      return
    }
    const res = await getContainer(env.BACKEND).fetch(
      new Request(`${env.APP_URL}/api/jobs/run`, { method: 'POST', headers: { 'X-Jobs-Secret': env.JOBS_SECRET } }),
    )
    console.log(`jobs: ${res.status} ${await res.text()}`)
  },
}
