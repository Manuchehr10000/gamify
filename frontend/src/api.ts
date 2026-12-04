export const API_URL = import.meta.env.VITE_API_URL ?? ''

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(`API ${status}`)
    this.status = status
    this.detail = detail
  }
}

type Options = { token?: string | null; method?: string; json?: unknown; form?: FormData; timeoutMs?: number }

async function request(path: string, { token, method, json, form, timeoutMs }: Options = {}): Promise<Response> {
  const headers: Record<string, string> = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (json !== undefined) headers['Content-Type'] = 'application/json'
  const res = await fetch(API_URL + path, {
    method: method ?? (json !== undefined || form ? 'POST' : 'GET'),
    headers,
    body: form ?? (json !== undefined ? JSON.stringify(json) : undefined),
    signal: timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new ApiError(res.status, body.detail)
  }
  return res
}

export async function api<T>(path: string, options?: Options): Promise<T> {
  return (await request(path, options)).json()
}

export async function blob(path: string, options?: Options): Promise<Blob> {
  return (await request(path, options)).blob()
}

export async function download(path: string, token: string, filename: string): Promise<void> {
  const file = await blob(path, { token })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(file)
  a.download = filename
  a.click()
  URL.revokeObjectURL(a.href)
}

// Staff and guest logins are kept per role, so the desk tablet can't turn into a guest by accident
type TokenKey = 'guest' | 'desk' | 'admin' | 'stand' | 'moderator'

export const tokens = {
  get: (key: TokenKey) => localStorage.getItem(`${key}_token`),
  set: (key: TokenKey, value: string) => localStorage.setItem(`${key}_token`, value),
  clear: (key: TokenKey) => localStorage.removeItem(`${key}_token`),
}

// «Выйти»: the server ends this device's session, then this device forgets it. Forgotten even if the server can't be
// reached, so the page still locks; the next request with the old token would be refused anyway once it is ended.
export async function logOut(key: Exclude<TokenKey, 'guest'>, token: string | null): Promise<void> {
  if (token) await api('/api/staff/logout', { token, method: 'POST' }).catch(() => undefined)
  tokens.clear(key)
}
