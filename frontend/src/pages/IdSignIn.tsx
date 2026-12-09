import { useEffect, useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { API_URL } from '../api'
import { TextInput } from '../components/console/staff'
import { Band, Button, Card, Icon, GuestPage } from '../components/console/ui'

// Case, spaces and the dash don't matter: GK7T-RWZW, gk7t rwzw and gk7trwzw are one ID
function clean(typed: string): string {
  return typed.replace(/[\s-]/g, '').toLowerCase()
}

// The badge link signs the guest in and opens the welcome page; via=r sends a wrong ID back here
function signIn(id: string) {
  window.location.replace(`${API_URL}/b/${encodeURIComponent(id)}?via=r`)
}

// /r?id=… is where a printed card's QR lands (through mktb.pro/game); /r alone asks for the ID
export function IdSignIn() {
  const { t } = useTranslation()
  const params = new URLSearchParams(window.location.search)
  const fromQr = clean(params.get('id') ?? '')
  const [id, setId] = useState('')
  const [busy, setBusy] = useState(Boolean(fromQr))

  useEffect(() => {
    if (fromQr) signIn(fromQr)
  }, [fromQr])

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!clean(id)) return
    setBusy(true)
    signIn(clean(id))
  }

  return (
    <GuestPage>
      <Band tone="royal">
        <Card className="gc-staff-login">
          <form onSubmit={submit} className="gc-staff-login__form" noValidate aria-busy={busy || undefined}>
            <div className="gc-staff-login__head">
              <Icon name="qr" size={20} />
              <h1 className="gc-staff-login__title gc-display-m">{t('idSignIn.title')}</h1>
            </div>
            <TextInput
              label={t('idSignIn.label')}
              autoComplete="off"
              value={id}
              onChange={setId}
              error={params.get('error') === 'notfound' ? t('idSignIn.notFound') : ''}
              autoFocus={!fromQr}
            />
            <Button type="submit" busy={busy} disabled={!clean(id)}>{t('idSignIn.enter')}</Button>
          </form>
        </Card>
      </Band>
    </GuestPage>
  )
}
