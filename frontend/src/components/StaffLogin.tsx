import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { api, ApiError, logOut, tokens } from '../api'
import { TextInput } from './console/staff'
import { Band, Button, Card, Icon, StaffPage } from './console/ui'

// The one login card of every staff and admin page, on a pale band under the site's top bar
export function StaffLogin({ role, onLogin }: { role: 'desk' | 'admin' | 'stand' | 'moderator'; onLogin: (token: string) => void }) {
  const { t } = useTranslation()
  const [secret, setSecret] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const pin = role !== 'admin'

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (busy || !secret) return
    setBusy(true)
    setError('')
    try {
      // The key this phone got at its last login lets it skip the line a flood of wrong passwords fills
      const device = localStorage.getItem(`${role}_device`) ?? ''
      // Each moderator has their own PIN, which tells the server who they are
      const answer = role === 'moderator'
        ? await api<{ token: string; device: string }>('/api/moderator/login', { json: { secret, device } })
        : await api<{ token: string; device: string }>('/api/staff/login', { json: { role, secret, device } })
      const { token } = answer
      // Kept through «Выйти»: logging out ends the session, the phone stays known
      localStorage.setItem(`${role}_device`, answer.device)
      tokens.set(role, token)
      onLogin(token)
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? t('staff.wrong')
        : err instanceof ApiError && err.status === 429 ? t('staff.tooMany') : t('common.error'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <StaffPage>
      <Band tone="pale">
        <Card className="gc-staff-login">
          <form onSubmit={submit} className="gc-staff-login__form" noValidate aria-busy={busy || undefined}>
            <div className="gc-staff-login__head">
              <Icon name="lock" size={20} />
              <h1 className="gc-staff-login__title gc-display-m">{t(`staff.${role}Title`)}</h1>
            </div>
            <TextInput
              label={t(pin ? 'staff.pin' : 'staff.password')}
              type="password"
              inputMode={pin ? 'numeric' : undefined}
              autoComplete={pin ? 'off' : 'current-password'}
              value={secret}
              onChange={setSecret}
              error={error}
              autoFocus
            />
            <Button type="submit" busy={busy} disabled={!secret}>{t('staff.enter')}</Button>
          </form>
          </Card>
      </Band>
    </StaffPage>
  )
}

// «Выйти» on every staff and admin page: ends this device's session, then the page shows its login card
export function LogoutButton({ role, token, onDone, block = false }:
  { role: 'desk' | 'admin' | 'stand' | 'moderator'; token: string; onDone: () => void; block?: boolean }) {
  const { t } = useTranslation()
  const [busy, setBusy] = useState(false)
  async function out() {
    setBusy(true)
    await logOut(role, token)
    onDone()
  }
  return <Button variant="outline" icon="lock" busy={busy} block={block} onClick={out}>{t('staff.logout')}</Button>
}
