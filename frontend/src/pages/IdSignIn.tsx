import { Fragment, useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { API_URL } from '../api'
import { Band, Button, Card, Icon, GuestPage } from '../components/console/ui'

const LEN = 8 // the card prints XXXX-XXXX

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
  const [chars, setChars] = useState<string[]>(Array(LEN).fill(''))
  const [busy, setBusy] = useState(Boolean(fromQr))
  const boxes = useRef<(HTMLInputElement | null)[]>([])
  const id = chars.join('')
  const error = params.get('error') === 'notfound' ? t('idSignIn.notFound') : ''

  // Typing, pasting or autofill: keep letters and digits, fill from this box on, focus the next empty one
  function put(at: number, typed: string, old = '') {
    let got = typed.toUpperCase().replace(/[^A-Z0-9]/g, '')
    if (old && got.length === 2) got = got.startsWith(old) ? got.slice(1) : got.slice(0, 1)
    const next = [...chars]
    if (!got) next[at] = ''
    const from = got.length >= LEN ? 0 : at
    got.slice(0, LEN - from).split('').forEach((c, i) => { next[from + i] = c })
    setChars(next)
    if (got) boxes.current[Math.min(from + got.length, LEN - 1)]?.focus()
  }

  // Backspace in an empty box clears the one before and moves there; arrows move between boxes
  function key(at: number, e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Backspace' && !chars[at] && at > 0) {
      e.preventDefault()
      put(at - 1, '')
      boxes.current[at - 1]?.focus()
    } else if (e.key === 'ArrowLeft' && at > 0) boxes.current[at - 1]?.focus()
    else if (e.key === 'ArrowRight' && at < LEN - 1) boxes.current[at + 1]?.focus()
  }

  useEffect(() => {
    if (fromQr) signIn(fromQr)
  }, [fromQr])

  function submit(e: FormEvent) {
    e.preventDefault()
    if (id.length < LEN) return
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
            <fieldset className={`gc-id-boxes ${error ? 'gc-text-input--error' : ''}`}>
              <legend className="gc-text-input__label gc-label">{t('idSignIn.label')}</legend>
              <div className="gc-id-boxes__row">
                {chars.map((c, i) => (
                  <Fragment key={i}>
                    {i === LEN / 2 && <span className="gc-id-boxes__dash" aria-hidden="true">-</span>}
                    <input
                      ref={(el) => { boxes.current[i] = el }}
                      className="gc-text-input__field gc-id-boxes__box"
                      aria-label={`${i + 1} / ${LEN}`}
                      inputMode="text"
                      autoCapitalize="characters"
                      autoCorrect="off"
                      autoComplete="off"
                      spellCheck={false}
                      enterKeyHint={i === LEN - 1 ? 'go' : 'next'}
                      autoFocus={!fromQr && i === 0}
                      value={c}
                      aria-invalid={error ? true : undefined}
                      onFocus={(e) => e.target.select()}
                      onChange={(e) => put(i, e.target.value, c)}
                      onPaste={(e) => { e.preventDefault(); put(i, e.clipboardData.getData('text')) }}
                      onKeyDown={(e) => key(i, e)}
                    />
                  </Fragment>
                ))}
              </div>
              {error && (
                <p className="gc-text-input__error gc-body-s" role="alert">
                  <Icon name="alert" size={16} />
                  <span>{error}</span>
                </p>
              )}
            </fieldset>
            <Button type="submit" busy={busy} disabled={id.length < LEN}>{t('idSignIn.enter')}</Button>
          </form>
        </Card>
      </Band>
    </GuestPage>
  )
}
