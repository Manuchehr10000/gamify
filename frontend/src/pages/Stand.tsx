import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { useParams } from 'react-router-dom'
import { api, ApiError, tokens } from '../api'
import { LogoutButton, StaffLogin } from '../components/StaffLogin'
import { Band, Button, Card, Icon, Loading, MessageCard, StaffPage } from '../components/console/ui'
import { hhmm } from '../feed'

type Handover = { prize: string; partner: string; first_name: string; issued_at: string | null }
type Issue = { result: 'issued' | 'already'; handover: Handover }

type State =
  | { kind: 'loading' }
  | { kind: 'message'; text: string }
  | { kind: 'ready'; handover: Handover; issuedNow: boolean }

// Stand staff scan the QR on a guest's /market screen with their phone camera; it opens here
export function Stand() {
  const { t } = useTranslation()
  const code = useParams().code ?? ''
  const [token, setToken] = useState(tokens.get('stand'))
  const [state, setState] = useState<State>({ kind: 'loading' })
  const [busy, setBusy] = useState(false)

  const fail = useCallback((err: unknown) => {
    if (err instanceof ApiError && err.status === 401) {
      tokens.clear('stand')
      setToken(null)
    } else if (err instanceof ApiError && err.status === 404) {
      setState({ kind: 'message', text: t('stand.notFound') })
    } else {
      setState({ kind: 'message', text: t('common.error') })
    }
  }, [t])

  useEffect(() => {
    if (!token) return
    api<Handover>(`/api/stand/${encodeURIComponent(code)}`, { token })
      .then((handover) => setState({ kind: 'ready', handover, issuedNow: false }))
      .catch(fail)
  }, [code, token, fail])

  async function issue() {
    setBusy(true)
    try {
      const r = await api<Issue>(`/api/stand/${encodeURIComponent(code)}/issue`, { token, method: 'POST' })
      setState({ kind: 'ready', handover: r.handover, issuedNow: r.result === 'issued' })
    } catch (err) {
      fail(err)
    } finally {
      setBusy(false)
    }
  }

  if (!token) return <StaffLogin role="stand" onLogin={setToken} />

  const logout = <LogoutButton role="stand" token={token} onDone={() => setToken(null)} />
  const page = (tone: 'royal' | 'white', children: ReactNode) => (
    <StaffPage role={t('staff.standTitle')} aside={logout}>
      <Band tone={tone}>{children}</Band>
    </StaffPage>
  )
  if (state.kind === 'loading') return page('royal', <Loading />)
  if (state.kind === 'message') return page('white', <MessageCard icon="alert" title={state.text} />)

  const { handover, issuedNow } = state
  return page(
    'white',
    <Card className="gc-handover">
      <span className="gc-prize-card__partner gc-body-s">
        <Icon name="star" size={16} />
        <span className="gc-prize-card__partner-name">{handover.partner}</span>
      </span>
      <p className="gc-handover__prize gc-body-l">{handover.prize}</p>
      <p className="gc-handover__guest gc-body">{t('stand.guest', { name: handover.first_name })}</p>
      {issuedNow && (
        <p className="gc-handover__result gc-handover__result--issued gc-body-l" role="status">
          <Icon name="check" size={24} />
          {t('stand.issued')}
        </p>
      )}
      {!issuedNow && handover.issued_at && (
        <p className="gc-handover__result gc-handover__result--already gc-body-l" role="alert">
          <Icon name="alert" size={24} />
          {t('stand.already', { time: hhmm(handover.issued_at) })}
        </p>
      )}
      {!handover.issued_at && (
        <div className="gc-handover__action">
          <Button size="lg" icon="check" busy={busy} onClick={issue}>{t('stand.issue')}</Button>
        </div>
      )}
    </Card>,
  )
}
