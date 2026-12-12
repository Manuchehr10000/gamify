import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api, tokens } from '../../api'
import { coinsShown } from '../../coins'
import { hhmm, multiplierMark, type Award, type Feed, type Stage, type Task } from '../../feed'
import type { FeedPush } from '../../push'
import { splitNumber, typeIcon, type IconName } from './icons'
import { InlineConfirm } from './rewards'
import { Amount, Button, Callout, Icon } from './ui'

// «54:12», or «1:05:12» from an hour up
function mmss(s: number): string {
  const mm = String(Math.floor(s / 60) % 60).padStart(2, '0')
  const ss = String(s % 60).padStart(2, '0')
  return s >= 3600 ? `${Math.floor(s / 3600)}:${mm}:${ss}` : `${mm}:${ss}`
}

// Whole seconds until the time, on the phone's clock, every second; null without a time
function useSecondsTo(at: string | null): number | null {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    if (at === null) return
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [at])
  return at === null ? null : Math.max(0, Math.ceil((Date.parse(at) - now) / 1000))
}

// The top of the feed: the level and how far the next one is, the points and coins; it opens the profile
export function Wallet({ feed }: { feed: Feed }) {
  const { t } = useTranslation()
  return (
    <Link to="/app/profile" aria-label={t('feed.toProfile')} className="gc-wallet">
      {feed.level && (
        <span className="gc-wallet__line">
          <span className="gc-wallet__level gc-label">{feed.level}</span>
          {feed.to_next !== null && <span className="gc-wallet__hint gc-body-s">{t('feed.toNext', { count: feed.to_next })}</span>}
        </span>
      )}
      <span className="gc-wallet__totals">
        <Amount kind="points" count={feed.points} />
        <Amount kind="coins" count={feed.coins} />
      </span>
      <span className="gc-wallet__chev" aria-hidden><Icon name="chevron-right" size={20} /></span>
    </Link>
  )
}

// The stage as the site's timeline: a yellow dot per stage, the current one filled with its start time under it,
// then its name and «до 12:30»
export function StageBar({ stage, count }: { stage: Stage; count: number }) {
  const { t } = useTranslation()
  // The last stage counts down to the end of the game, every second; an earlier one shows «до 12:30»
  const last = stage.number === count
  const left = useSecondsTo(last ? stage.ends_at : null)
  const [before, time, after] = splitNumber(left !== null && left > 0
    ? t('feed.gameEnds', { time: mmss(left) })
    : t('feed.until', { time: hhmm(stage.ends_at) }))
  const mark = multiplierMark(stage)
  return (
    <div className="gc-stage-bar">
      <div className="gc-timeline" role="img" aria-label={t('feed.stageOf', { n: stage.number, count })}>
        {Array.from({ length: count }, (_, i) => {
          const when = i + 1 < stage.number ? 'past' : i + 1 === stage.number ? 'current' : 'future'
          return (
            <span key={i} className={`gc-timeline__step gc-timeline__step--${when}`}>
              <i className="gc-timeline__dot" />
              {when === 'current' && <span className="gc-timeline__time gc-score-s gc-num">{hhmm(stage.starts_at)}</span>}
            </span>
          )
        })}
      </div>
      <div className="gc-stage-bar__row">
        <p className="gc-stage-bar__name gc-display-m">
          {stage.name}
          {mark && <span className="gc-multiplier gc-label gc-num" aria-label={t('feed.multiplier', { mark })}>{mark}</span>}
        </p>
        <p className="gc-stage-bar__until gc-label">
          {before}<span className="gc-stage-bar__time gc-score-m gc-num">{time}</span>{after}
        </p>
      </div>
    </div>
  )
}

// The «×2» in a task card's corner while the stage multiplies points; the card keeps the base points
export function MultiplierCorner({ stage }: { stage: Stage }) {
  const { t } = useTranslation()
  const mark = multiplierMark(stage)
  if (!mark) return null
  return <span className="gc-task-card__multiplier gc-multiplier gc-label gc-num" aria-label={t('feed.multiplier', { mark })}>{mark}</span>
}

// The meta row above a task: its type, the partner and a closing time
export function TaskTypeTag({ task, deadline, showType = true }: { task: Task; deadline?: string; showType?: boolean }) {
  const { t } = useTranslation()
  if (!showType && !task.partner_name && !deadline) return null
  return (
    <div className="gc-task-type-tag">
      {showType && (
        <span className="gc-task-type-tag__type">
          <span className="gc-task-type-tag__icon"><Icon name={typeIcon(task.type)} size={16} /></span>
          <span className="gc-task-type-tag__word gc-display-s">{t(`types.${task.type}`)}</span>
        </span>
      )}
      {task.partner_name && (
        <span className="gc-task-type-tag__partner gc-caption">
          <Icon name="star" size={12} />
          <span className="gc-task-type-tag__partner-name">{task.partner_name}</span>
        </span>
      )}
      {deadline && (
        <span className="gc-task-type-tag__deadline gc-caption">
          <Icon name="clock" size={12} />
          <span>{deadline}</span>
        </span>
      )}
    </div>
  )
}

export function Reward({ task, size = 's' }: { task: Task; size?: 's' | 'm' }) {
  return (
    <span className="gc-task-card__reward">
      <Amount kind="points" count={task.points} size={size} />
      <Amount kind="coins" count={task.coins} size={size} />
    </span>
  )
}

// A moderator's word on what the guest sent: send again, or rejected with a warning
export function ReviewNote({ task }: { task: Task }) {
  const { t } = useTranslation()
  if (task.review === 'retake' && !task.done) return <Callout tone="warning" icon="retry">{t('review.retake')}</Callout>
  if (task.review === 'penalty') return <Callout tone="danger">{t('review.penalty')}</Callout>
  return null
}

// «Удалить фото» on the task page and in the profile, with an in-card confirmation. An undecided photo's
// confirmation says the task will be withdrawn and its points and coins taken back; the server decides by the
// submission's status at that moment
export function DeletePhoto({ photoId, undecided, onDeleted }:
  { photoId: number; undecided: boolean; onDeleted: () => void }) {
  const { t } = useTranslation()
  const [asking, setAsking] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)

  async function remove() {
    setBusy(true)
    setError(false)
    try {
      await api(`/api/submissions/${photoId}/photo`, { token: tokens.get('guest'), method: 'DELETE' })
      setAsking(false)
      onDeleted()
    } catch {
      setError(true)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex flex-col gap-3">
      {asking ? (
        <InlineConfirm
          question={t(`${undecided ? 'photo.confirmUndecided' : 'photo.confirm'}${coinsShown() ? '' : 'Points'}`)}
          busy={busy}
          onConfirm={() => void remove()}
          onCancel={() => setAsking(false)}
        />
      ) : (
        <Button variant="outline" icon="x" onClick={() => setAsking(true)}>{t('photo.delete')}</Button>
      )}
      {error && <Callout tone="danger">{t('common.error')}</Callout>}
    </div>
  )
}

export function StageBanner({ stage, onClose }: { stage: Stage; onClose: () => void }) {
  const { t } = useTranslation()
  const mark = multiplierMark(stage)
  return (
    <div className="gc-stage-banner" role="status">
      <div className="gc-stage-banner__row">
        <span className="gc-stage-banner__num gc-score-m gc-num" aria-hidden>{stage.number}</span>
        <div className="gc-stage-banner__body">
          <p className="gc-stage-banner__title gc-body-l">{t(mark ? 'feed.newStageMultiplier' : 'feed.newStage', { name: stage.name, mark })}</p>
          {stage.message && <p className="gc-stage-banner__message gc-body-s">{stage.message}</p>}
        </div>
        <button type="button" onClick={onClose} aria-label={t('feed.close')} className="gc-stage-banner__close">
          <Icon name="x" size={20} />
        </button>
      </div>
    </div>
  )
}

// A push's text for anyone with the app open: the market opening, a quiz, an organizers' message. A quiz push leads
// to the quiz
export function PushBanner({ push, onClose }: { push: FeedPush; onClose: () => void }) {
  const { t } = useTranslation()
  const body = (
    <div className="gc-stage-banner__body">
      <p className="gc-stage-banner__title gc-body-l">{push.title}</p>
      {push.text && <p className="gc-stage-banner__message gc-body-s">{push.text}</p>}
    </div>
  )
  return (
    <div className="gc-stage-banner" role="status">
      <div className="gc-stage-banner__row">
        <span className="gc-stage-banner__num" aria-hidden><Icon name={push.url === '/app' ? 'sparkle' : 'quiz'} size={24} /></span>
        {push.url === '/app' ? body : <Link to={push.url} className="gc-push-banner__link" onClick={onClose}>{body}</Link>}
        <button type="button" onClick={onClose} aria-label={t('feed.close')} className="gc-stage-banner__close">
          <Icon name="x" size={20} />
        </button>
      </div>
    </div>
  )
}

// Asked once, after the guest's first task points; «Включить» opens the browser's own prompt
export function PushAsk({ busy, onYes, onLater }: { busy: boolean; onYes: () => void; onLater: () => void }) {
  const { t } = useTranslation()
  return (
    <Callout
      tone="info"
      icon="zap"
      action={(
        <div className="gc-push-ask__buttons">
          <Button busy={busy} onClick={onYes}>{t('push.yes')}</Button>
          <Button variant="outline" onClick={onLater}>{t('push.later')}</Button>
        </div>
      )}
    >
      {t('push.ask')}
    </Callout>
  )
}

// iPhone Safari takes no pushes: how to add the app to the Home Screen, where it can
export function HomeScreenGuide({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  return (
    <div className="gc-stage-banner" role="note">
      <div className="gc-stage-banner__row">
        <span className="gc-stage-banner__num" aria-hidden><Icon name="plus" size={24} /></span>
        <div className="gc-stage-banner__body">
          <p className="gc-stage-banner__title gc-body-l">{t('push.guideTitle')}</p>
          <ol className="gc-push-guide__steps gc-body-s">
            <li>{t('push.guideShare')}</li>
            <li>{t('push.guideAdd')}</li>
            <li>{t('push.guideOpen')}</li>
          </ol>
        </div>
        <button type="button" onClick={onClose} aria-label={t('feed.close')} className="gc-stage-banner__close">
          <Icon name="x" size={20} />
        </button>
      </div>
    </div>
  )
}

// What a guest sees after scanning a QR, confirming a link task or sending a photo or text;
// with no award it is the QR that was not found
// The task's «Сообщение после выполнения»: the server sends it only once the task counts
export function DoneMessage({ text }: { text?: string }) {
  if (!text) return null
  return <Callout tone="info" icon="sparkle"><span className="whitespace-pre-line [overflow-wrap:anywhere]">{text}</span></Callout>
}

// The guest's last task is done: their place among the first three waits for the moderators
export function Finished() {
  const { t } = useTranslation()
  return <Callout tone="info" icon="trophy">{t('award.finished')}</Callout>
}

export function ResultCard({ award }: { award: Award | null }) {
  const { t } = useTranslation()
  const result = award?.result ?? 'notFound'
  const look: Record<typeof result, { tone: string; icon: IconName; title?: string }> = {
    awarded: { tone: 'win', icon: 'trophy' },
    already: { tone: 'done', icon: 'check', title: t('award.already') },
    unavailable: { tone: 'neutral', icon: 'alert', title: t('award.unavailable') },
    limit: { tone: 'neutral', icon: 'alert', title: t('award.limit') },
    game_over: { tone: 'neutral', icon: 'alert', title: t('award.gameOver') },
    notFound: { tone: 'neutral', icon: 'alert', title: t('award.notFound') },
  }
  const { tone, icon, title } = look[result]
  return (
    <div className={`gc-result-card gc-result-card--${tone}`} role="status">
      <span className="gc-result-card__icon"><Icon name={icon} size={48} /></span>
      {title && <p className="gc-result-card__title gc-display-m">{title}</p>}
      {award && result === 'awarded' && (
        <div className="gc-result-card__amounts">
          <Amount kind="points" count={award.task.points} size="xl" signed />
          <Amount kind="coins" count={award.task.coins} size="l" signed />
        </div>
      )}
      {award && <p className="gc-result-card__text gc-body">{award.task.text}</p>}
      {award?.finished && <Finished />}
      <div className="gc-result-card__action">
        <Button to="/app">{t('feed.toFeed')}</Button>
      </div>
    </div>
  )
}

// The full-screen moment: shown once per level reached and once per badge earned; «Отлично» or Escape closes it
export function LevelUp({ title, icon, onClose }: { title: string; icon?: IconName; onClose: () => void }) {
  const { t } = useTranslation()
  useEffect(() => {
    // a held key repeats: only a fresh press closes, so queued moments are not skipped unseen
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && !e.repeat && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="level-up-title"
      className={`gc-root gc-level-up gc-level-up--${icon ? 'badge' : 'level'}`}
      data-theme="forum"
    >
      <div className="gc-level-up__body">
        <div className="gc-level-up__moment">
          <span className="gc-level-up__tile"><Icon name={icon ?? 'award'} size={72} /></span>
          <h1 id="level-up-title" className="gc-level-up__title gc-display-l">{title}</h1>
        </div>
        <button type="button" onClick={onClose} autoFocus className="gc-button gc-button--primary gc-label gc-level-up__close">
          {t('level.close')}
        </button>
      </div>
    </div>
  )
}
