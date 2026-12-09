import { QRCodeSVG } from 'qrcode.react'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { ApiError, blob, tokens } from '../api'
import { StaffLogin } from '../components/StaffLogin'
import { AdminShell } from '../components/console/admin'
import { QrCard } from '../components/console/staff'
import { Button, Callout, Loading, MessageCard } from '../components/console/ui'

type Card = { id: string; link: string }

// The blank-ID file the printer gets: «ID;QR», a BOM and one card per row
function cards(csv: string): Card[] {
  return csv.replace(/^\uFEFF/, '').split(/\r?\n/).slice(1).filter(Boolean).map((row) => {
    const [id, link] = row.split(';')
    return { id, link }
  })
}

// The backup to TAG's printer: one card per blank ID, the QR over its ID as printed
export function AdminGuestsQr() {
  const { t } = useTranslation()
  const [token, setToken] = useState(tokens.get('admin'))
  const [list, setList] = useState<Card[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!token) return
    blob('/api/admin/guests/blank/export', { token })
      .then((file) => file.text())
      .then((text) => setList(cards(text)))
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          tokens.clear('admin')
          setToken(null)
        } else {
          setError(t('common.error'))
        }
      })
  }, [token, t])

  if (!token) return <StaffLogin role="admin" onLogin={setToken} />

  return (
    <AdminShell
      token={token}
      onLogout={() => setToken(null)}
      title={t('blankIds.qrTitle')}
      actions={(
        <Button icon="printer" block={false} onClick={() => window.print()} disabled={!list?.length}>{t('qrSheet.print')}</Button>
      )}
    >
      {error && <div className="gc-no-print"><Callout tone="danger">{error}</Callout></div>}
      {!list && !error && <div className="gc-no-print"><Loading /></div>}
      {list && list.length === 0 && <MessageCard icon="qr" title={t('blankIds.none')} />}
      {list && list.length > 0 && (
        <ul className="gc-qr-sheet">
          {list.map((card) => (
            <li key={card.id}>
              <QrCard title={card.id}>
                <QRCodeSVG value={card.link} size={220} marginSize={2} />
              </QrCard>
            </li>
          ))}
        </ul>
      )}
    </AdminShell>
  )
}
