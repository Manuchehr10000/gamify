import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate } from 'react-router-dom'
import { api, ApiError, tokens } from '../api'
import { splitNumber } from '../components/console/icons'
import { TextInput } from '../components/console/staff'
import { Band, Button, Card, Checkbox, GuestPage, Icon, Loading, MessageCard } from '../components/console/ui'

type Me = { first_name: string; consented: boolean; arrival_points: number }
type State = { kind: 'loading' } | { kind: 'notFound' } | { kind: 'error' } | { kind: 'ready'; me: Me; fresh?: boolean }

// /b/<code> lands here with the login in the fragment; keep it and clean the address bar
function firstState(): State {
  const fresh = new URLSearchParams(window.location.hash.slice(1)).get('token')
  if (fresh) {
    tokens.set('guest', fresh)
    window.history.replaceState(null, '', window.location.pathname)
  }
  const badgeError = new URLSearchParams(window.location.search).get('error') === 'badge'
  return badgeError || !tokens.get('guest') ? { kind: 'notFound' } : { kind: 'loading' }
}

export function Welcome() {
  const { t } = useTranslation()
  const [state, setState] = useState<State>(firstState)

  useEffect(() => {
    if (state.kind !== 'loading') return
    api<Me>('/api/me', { token: tokens.get('guest') })
      .then((me) => setState({ kind: 'ready', me }))
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          tokens.clear('guest')
          setState({ kind: 'notFound' })
        } else {
          setState({ kind: 'error' })
        }
      })
  }, [state.kind])

  async function agree() {
    try {
      const me = await api<Me>('/api/consent', { token: tokens.get('guest'), method: 'POST' })
      setState({ kind: 'ready', me, fresh: true })
    } catch {
      setState({ kind: 'error' })
    }
  }

  if (state.kind === 'ready' && !state.me.first_name) {
    return <NameForm onDone={(me) => setState({ kind: 'ready', me, fresh: true })} onError={() => setState({ kind: 'error' })} />
  }
  if (state.kind === 'loading') return <GuestPage><Band tone="royal"><Loading /></Band></GuestPage>
  if (state.kind === 'notFound' || state.kind === 'error') {
    return (
      <GuestPage>
        <Band tone="white">
          <MessageCard icon="alert" title={t(state.kind === 'notFound' ? 'welcome.notFound' : 'common.error')} />
        </Band>
      </GuestPage>
    )
  }
  const { me } = state
  // The ID typed again, on this phone or another: the +10 was shown the first time, so straight to the tasks
  if (me.consented && !state.fresh) return <Navigate to="/app" replace />
  if (!me.consented) {
    return (
      <GuestPage>
        <Band tone="royal">
          <section className="gc-welcome-hero gc-welcome-hero--consent">
            <p className="gc-welcome-hero__consent gc-body-l">{t('welcome.consent')}</p>
            <Button onClick={agree}>{t('welcome.ok')}</Button>
          </section>
        </Band>
      </GuestPage>
    )
  }
  const [before, points, after] = splitNumber(t('welcome.points', { points: me.arrival_points }))
  return (
    <GuestPage>
      <Band tone="royal">
      <section className="gc-welcome-hero">
        <div className="gc-welcome-hero__body">
          <h1 className="gc-welcome-hero__hello gc-display-xl">{t('welcome.hello', { name: me.first_name })}</h1>
          {me.arrival_points > 0 && (
            <p className="gc-welcome-hero__points gc-body-l">
              <Icon name="star" size={32} />
              <span>
                {before}<span className="gc-score-l gc-num">{points}</span>{after}
              </span>
            </p>
          )}
          <div className="gc-welcome-hero__action">
            <Button to="/app" size="lg">{t('welcome.toTasks')}</Button>
          </div>
        </div>
      </section>
      </Band>
    </GuestPage>
  )
}

// A printed card's ID has no name yet: name, surname and the consent tick tie it to this guest, once
function NameForm({ onDone, onError }: { onDone: (me: Me) => void; onError: () => void }) {
  const { t } = useTranslation()
  const [first, setFirst] = useState('')
  const [last, setLast] = useState('')
  const [agreed, setAgreed] = useState(false)
  const [busy, setBusy] = useState(false)
  const ready = Boolean(first.trim() && last.trim() && agreed)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!ready || busy) return
    setBusy(true)
    try {
      onDone(await api<Me>('/api/me/name', {
        token: tokens.get('guest'),
        json: { first_name: first.trim(), last_name: last.trim(), consent: true },
      }))
    } catch {
      onError()
    }
  }

  return (
    <GuestPage>
      <Band tone="royal">
        <Card className="gc-staff-login">
          <form onSubmit={submit} className="gc-staff-login__form" noValidate aria-busy={busy || undefined}>
            <h1 className="gc-staff-login__title gc-display-m">{t('welcome.nameTitle')}</h1>
            <TextInput label={t('welcome.firstName')} autoComplete="given-name" value={first} onChange={setFirst} autoFocus />
            <TextInput label={t('welcome.lastName')} autoComplete="family-name" value={last} onChange={setLast} />
            <Checkbox checked={agreed} onChange={setAgreed}>{t('welcome.consent')}</Checkbox>
            <Button type="submit" busy={busy} disabled={!ready}>{t('welcome.ok')}</Button>
          </form>
        </Card>
      </Band>
    </GuestPage>
  )
}
