import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ApiError, api, blob, tokens } from '../api'
import { LogoutButton, StaffLogin } from '../components/StaffLogin'
import { HallSwitch, StatTile } from '../components/console/staff'
import { Amount, Band, Button, Callout, Checkbox, Loading, MessageCard, Spinner, StaffPage } from '../components/console/ui'
import { hhmm } from '../feed'

type Item = { id: number; task: string; points: number; guest: string; text: string; photo: boolean; created_at: string }
// warn_minutes: N, the oldest wait turns the warning colour at N minutes or more
// coins_market: the admin's «Coins and market»; off, only Accept and Reject (a retake), no bonus or penalty
type Queue = { moderator: string; waiting: number; oldest_seconds: number | null; warn_minutes: number; coins_market: boolean; items: Item[] }
type Action = 'accept' | 'bonus' | 'retake' | 'penalty'
type Decision = { result: 'decided' | 'already'; status: string; moderator: string; decided_at: string | null }

// A guest's photo shows up within 10 seconds
const POLL_MS = 5_000

// The moderator's tablet: unchecked photos and texts, newest first, each decided once
export function Moderate() {
  const { t } = useTranslation()
  const [token, setToken] = useState(tokens.get('moderator'))
  const [queue, setQueue] = useState<Queue | null>(null)
  const [top20, setTop20] = useState(false)
  const [error, setError] = useState(false)
  // Decided here: kept off the list even if a poll that started before the decision brings them back
  const [decided, setDecided] = useState<ReadonlySet<number>>(new Set())
  // Only the latest request may fill the list: an answer for the old filter can arrive after «Топ-20» is switched
  const latest = useRef(0)

  const logOut = useCallback(() => {
    tokens.clear('moderator')
    setToken(null)
  }, [])

  const load = useCallback(async () => {
    if (!token) return
    const mine = ++latest.current
    try {
      const q = await api<Queue>(`/api/moderation/queue${top20 ? '?top20=true' : ''}`, { token })
      if (mine !== latest.current) return
      setQueue(q)
      setError(false)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) logOut()
      else if (mine === latest.current) setError(true)
    }
  }, [token, top20, logOut])

  useEffect(() => {
    // The first load and the timer both refresh the queue from outside React's render
    // eslint-disable-next-line react-hooks/set-state-in-effect
    load()
    const timer = setInterval(load, POLL_MS)
    const wake = () => document.visibilityState === 'visible' && load()
    document.addEventListener('visibilitychange', wake)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', wake)
    }
  }, [load])

  if (!token) return <StaffLogin role="moderator" onLogin={setToken} />

  const items = queue?.items.filter((i) => !decided.has(i.id)) ?? []
  const oldest = queue?.oldest_seconds ?? null
  return (
    <StaffPage role={t('staff.moderatorTitle')} aside={<LogoutButton role="moderator" token={token} onDone={() => setToken(null)} />} wide>
      <Band tone="royal" top title={queue?.moderator ?? t('staff.moderatorTitle')}>
        <Checkbox checked={top20} onChange={setTop20}>{t('moderate.top20')}</Checkbox>
        {queue && (
          <div className="gc-moderate-stats">
            <StatTile label={t('live.waiting')} value={queue.waiting} />
            {oldest !== null && (
              <StatTile
                label={t('live.oldest')}
                value={oldest < 60 ? t('moderate.oldestNow') : t('live.minutes', { count: Math.floor(oldest / 60) })}
                warn={oldest >= queue.warn_minutes * 60 ? t('live.long') : undefined}
              />
            )}
          </div>
        )}
        <HallSwitch token={token} onLoggedOut={logOut} />
      </Band>
      <Band tone="white">
        {error && <Callout tone="danger">{t('common.error')}</Callout>}
        {!queue && !error && <Loading />}
        {queue && items.length === 0 && <MessageCard icon="check" title={t('moderate.empty')} />}
        {items.length > 0 && (
          <ul className="gc-moderation-grid">
            {items.map((item) => (
              <li key={item.id}>
                <ItemCard
                  extras={queue?.coins_market ?? false}
                  item={item}
                  token={token}
                  onDecided={() => {
                    setDecided((d) => new Set(d).add(item.id))
                    setQueue((q) => (q ? { ...q, waiting: Math.max(0, q.waiting - 1) } : q))
                  }}
                  onLoggedOut={logOut}
                />
              </li>
            ))}
          </ul>
        )}
      </Band>
    </StaffPage>
  )
}

function ItemCard({ item, extras, token, onDecided, onLoggedOut }:
  { item: Item; extras: boolean; token: string; onDecided: () => void; onLoggedOut: () => void }) {
  const { t } = useTranslation()
  // The list shows the 400 px copy; a tap opens the full photo
  const photo = usePhoto(item.photo ? item.id : null, token, true)
  const [full, setFull] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [already, setAlready] = useState('')

  async function decide(action: Action) {
    setBusy(true)
    setError('')
    try {
      const r = await api<Decision>(`/api/submissions/${item.id}/decision`, { token, json: { action } })
      // Someone else was first: say who, and let the next poll take it off the list
      if (r.result === 'already') setAlready(r.moderator)
      else onDecided()
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) onLoggedOut()
      else if (err instanceof ApiError && typeof err.detail === 'string') {
        setError(t(`moderate.errors.${err.detail}`, { defaultValue: t('common.error') }))
      } else setError(t('common.error'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <article className="gc-moderation-card" aria-busy={busy || undefined} aria-label={`${item.guest} · ${item.task}`}>
      {item.photo && (
        <button
          type="button"
          className="gc-photo-frame cursor-zoom-in bg-transparent"
          aria-busy={!photo || undefined}
          aria-label={t('moderate.openPhoto')}
          onClick={() => setFull(true)}
        >
          {photo
            ? <img src={photo} alt={t('moderate.photoAlt')} className="gc-photo-frame__img" />
            : <Spinner size={32} label={t('common.loading')} />}
        </button>
      )}
      {full && <FullPhoto id={item.id} token={token} onClose={() => setFull(false)} />}
      {item.text && <p className="gc-moderation-card__text gc-body">{item.text}</p>}
      <p className="gc-moderation-card__task gc-label">{item.task}</p>
      <p className="gc-moderation-card__meta gc-body-s">
        <span className="gc-moderation-card__guest">{item.guest}</span>
        <Amount kind="points" count={item.points} size="s" />
        <span>{t('moderate.sentAt', { time: hhmm(item.created_at) })}</span>
      </p>
      {already ? (
        <Callout tone="info" icon="eye">{t('moderate.already', { name: already })}</Callout>
      ) : (
        <div className="gc-moderation-card__actions">
          <Button disabled={busy} onClick={() => decide('accept')}>{t('moderate.accept')}</Button>
          {extras && <Button variant="outline" disabled={busy} onClick={() => decide('bonus')}>{t('moderate.bonus')}</Button>}
          <Button variant="outline" disabled={busy} onClick={() => decide('retake')}>{t(extras ? 'moderate.retake' : 'moderate.reject')}</Button>
          {extras && <Button variant="danger" disabled={busy} onClick={() => decide('penalty')}>{t('moderate.penalty')}</Button>}
        </div>
      )}
      {error && <Callout tone="danger">{error}</Callout>}
    </article>
  )
}

// The full photo over the whole screen; a tap anywhere or Escape closes it
function FullPhoto({ id, token, onClose }: { id: number; token: string; onClose: () => void }) {
  const { t } = useTranslation()
  const photo = usePhoto(id, token, false)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div role="dialog" aria-modal="true" aria-label={t('moderate.photoAlt')} className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 p-4" onClick={onClose}>
      {photo
        ? <img src={photo} alt={t('moderate.photoAlt')} className="max-h-full max-w-full object-contain" />
        : <Spinner size={32} label={t('common.loading')} />}
      <div className="absolute right-4 top-4">
        <Button variant="outline" icon="x" block={false} onClick={onClose}>{t('moderate.closePhoto')}</Button>
      </div>
    </div>
  )
}

// Try a photo that didn't load again after this long, so a dropped connection doesn't leave the card blank
const PHOTO_RETRY_MS = 3_000

// An <img> can't send the moderator's token: fetch the photo, show it from memory, let it go when the card leaves
function usePhoto(id: number | null, token: string, thumb: boolean): string {
  const [url, setUrl] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    if (id === null) return
    let objectUrl = ''
    let gone = false
    let retry: ReturnType<typeof setTimeout> | undefined
    blob(`/api/submissions/${id}/photo${thumb ? '?thumb=1' : ''}`, { token })
      .then((photo) => {
        if (gone) return
        objectUrl = URL.createObjectURL(photo)
        setUrl(objectUrl)
      })
      .catch(() => {
        if (!gone) retry = setTimeout(() => setAttempt((a) => a + 1), PHOTO_RETRY_MS)
      })
    return () => {
      gone = true
      clearTimeout(retry)
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [id, token, thumb, attempt])
  return url
}
