import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api, ApiError, tokens } from '../api'
import { LeaderboardRow } from '../components/console/rewards'
import { splitNumber } from '../components/console/icons'
import { Band, Callout, GuestPage, Loading, MessageCard } from '../components/console/ui'
import type { Rating as RatingData } from '../rating'
import { useConfigVersion } from '../version'

type State = { kind: 'loading' } | { kind: 'loggedOut' } | { kind: 'error' } | { kind: 'ready'; rating: RatingData }

export function Rating() {
  const { t } = useTranslation()
  const [state, setState] = useState<State>(() => (tokens.get('guest') ? { kind: 'loading' } : { kind: 'loggedOut' }))

  const load = useCallback(() => {
    const token = tokens.get('guest')
    if (!token) return
    api<RatingData>('/api/rating', { token })
      .then((rating) => setState({ kind: 'ready', rating }))
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) {
          tokens.clear('guest')
          setState({ kind: 'loggedOut' })
        } else {
          setState((s) => (s.kind === 'ready' ? s : { kind: 'error' }))
        }
      })
  }, [])

  useEffect(load, [load])
  // An admin's change (the ranking size, a level) shows within 10 seconds
  useConfigVersion(load)

  if (state.kind === 'loading') return <GuestPage><Band tone="royal"><Loading /></Band></GuestPage>
  if (state.kind !== 'ready') {
    return (
      <GuestPage>
        <Band tone="white">
          <MessageCard icon="alert" title={t(state.kind === 'loggedOut' ? 'welcome.notFound' : 'common.error')} />
        </Band>
      </GuestPage>
    )
  }

  const { rating } = state
  const inTop = rating.top.some((r) => r.me)
  return (
    <GuestPage>
      <Band tone="royal" top back={{ to: '/app', label: t('feed.toFeed') }} eyebrow={t('common.title')} title={t('rating.title')}>
        {rating.frozen && <Callout tone="locked">{t('rating.frozen')}</Callout>}
        {/* Outside the top: my place, as the site's big number with its caption (the API sends no name, level or
            badges for it) */}
        {!inTop && <MyPlace text={rating.me
          ? t('rating.me', { place: rating.me.place, points: t('feed.points', { count: rating.me.points }) })
          : t('rating.notRanked')} />}
      </Band>
      <Band tone="white">
        {rating.top.length === 0 ? (
          <MessageCard icon="trophy" title={t('rating.empty')} />
        ) : (
          <ol className="gc-list-group">
            {rating.top.map((r) => (
              <li key={r.place}><LeaderboardRow {...r} /></li>
            ))}
          </ol>
        )}
      </Band>
    </GuestPage>
  )
}

// «Вы на 12-м месте · 340 баллов»: the place in big yellow Unbounded, the rest its caption
function MyPlace({ text }: { text: string }) {
  const [before, num, rest] = splitNumber(text)
  // «-м» stays with its number
  const [, suffix, after] = /^(\S*)(.*)$/s.exec(rest) ?? ['', '', rest]
  return (
    <p className={`gc-my-place ${num ? '' : 'gc-my-place--unranked'}`}>
      {before && <span className="gc-my-place__caption gc-body">{before}</span>}
      {num && <span className="gc-my-place__num"><span className="gc-stat-num gc-num">{num}</span><span className="gc-body">{suffix}</span></span>}
      {after && <span className="gc-my-place__caption gc-body">{after}</span>}
    </p>
  )
}
