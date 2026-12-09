from dataclasses import dataclass
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DbSession

from app.auth import current_guest
from app.db import get_db
from app.models import FeedRotation, Guest, Partner, Stage, Submission, Task
from app import badges, ledger, levels, places, progress, push, settings, shared, stages, winners
from app.places import SUBMIT_METHODS
from app.stages import EVENT_TZ
from app.task_file import PACKAGES

router = APIRouter()

PACKAGE_ORDER = list(PACKAGES)


def task_reason(task_id: int) -> str:
    """The score_events reason for doing a task: one award per task per guest."""
    return f"task:{task_id}"


class StageOut(BaseModel):
    number: int
    name: str
    starts_at: datetime
    ends_at: datetime
    message: str
    # Points multiplier: the cards and the day bar show «×2» when it isn't 1
    multiplier: float


class TaskOut(BaseModel):
    id: int
    type: str
    text: str
    points: int
    coins: int
    partner_name: str
    window_end: datetime | None
    done: bool
    # The card's label: available «Доступно» · review «На проверке» (sent, the moderator hasn't decided; paid
    # already) · done «Выполнено» · full «Временно недоступно» (all its places are taken)
    state: str
    # qr, link, market, photo, text, photo_text, quiz, poll or "" (not doable yet)
    method: str
    link: str
    # A quiz's countdown in seconds; None without one
    timer_seconds: int | None = None
    # A quiz with «Требует» whose hall QR the guest hasn't scanned yet
    locked: bool = False
    # A moderator's word on the guest's submission: retake (send again) · penalty (rejected, task closed) ·
    # withdrawn (the guest deleted the photo before a decision: task closed, its points taken back) · ""
    review: str = ""
    # The guest's latest submission that still has a photo, for «Удалить фото»; None without one
    photo_id: int | None = None
    # That submission waits for a moderator: deleting its photo withdraws it (the confirmation says so)
    photo_undecided: bool = False
    # The task's «Сообщение после выполнения», on the task page only, once the task counts (a photo or text once a
    # moderator accepted it); "" otherwise
    message: str = ""


class FeedPush(BaseModel):
    id: int
    # stage · market · quiz_before · quiz_open · one_off; a stage push is the stage banner the app already shows
    kind: str
    title: str
    text: str
    # Where tapping it leads: a quiz's task page, or the feed
    url: str


class NewBadge(BaseModel):
    code: str
    # The admin's name for it
    name: str
    # Its rule type: the icon for a badge without one of its own
    rule: str


class Feed(BaseModel):
    points: int
    coins: int
    # The level the current points reach and the points to the next one (None at the top or with no levels)
    level: str
    to_next: int | None
    # Set once, when the guest has just climbed past the level they last saw: the full-screen moment
    new_level: str | None
    # Badges just earned and not seen before, in the order guests see them: a full-screen moment each, after the level's
    new_badges: list[NewBadge]
    # How many photos and texts the phone may keep waiting to send (the admin's setting)
    queue_size: int
    # The latest push still inside its 10-minute life: the banner for anyone with the app open, push or not
    push: FeedPush | None
    # The guest has earned task points: the app may ask (once per phone, which the phone itself remembers)
    ask_push: bool
    # «Coins and market» is on: off, the app shows points only and no way to the market
    coins_market: bool
    state: str
    stage_count: int
    starts_at: datetime | None
    stage: StageOut | None
    tasks: list[TaskOut]


def stage_out(s: Stage) -> StageOut:
    return StageOut(number=s.number, name=s.name, starts_at=s.starts_at.astimezone(EVENT_TZ),
                    ends_at=s.ends_at.astimezone(EVENT_TZ), message=s.message,
                    multiplier=float(s.multiplier))


def _done(db: DbSession, guest: Guest) -> set[str]:
    return ledger.done(db, guest.id)


# What the guest is told about a decision or their own withdrawal; accepted and bonus need no word
REVIEWS = {"retake", "penalty", "withdrawn"}


def _submitted(sent: list[progress.Sent]) -> tuple[dict[int, str], dict[int, tuple[int, bool]]]:
    """Each task's latest submission status (a new submission after a retake replaces the old word), and what
    photos() gives, from the guest's submissions oldest first."""
    reviews: dict[int, str] = {}
    kept: dict[int, tuple[int, bool]] = {}
    for x in sent:
        reviews[x.task_id] = x.status
        if x.has_photo:
            kept[x.task_id] = (x.id, x.status == "")
    return reviews, kept


def photos(db: DbSession, guest_id: int) -> dict[int, tuple[int, bool]]:
    """Each task's latest submission of the guest's that still has a photo: (its ID, undecided). Once that photo is
    deleted, an older one (sent back for a retake) is next."""
    rows = db.execute(select(Submission.task_id, Submission.id, Submission.status)
                      .where(Submission.guest_id == guest_id, Submission.photo.is_not(None)).order_by(Submission.id))
    return {task_id: (sid, status == "") for task_id, sid, status in rows}


def partners(db: DbSession) -> dict[int, Partner]:
    return {p.id: p for p in db.scalars(select(Partner))}


@dataclass
class View:
    """What one guest's cards are worked out from, read once per request."""
    done: set[str]
    # Each task's latest submission status
    reviews: dict[int, str]
    by_id: dict[int, Partner]
    # The stage running now: an undecided submission is «На проверке» only in it, «Выполнено» once it has ended
    stage_id: int | None
    # Tasks whose places are all taken by others
    full: set[int]
    # Each task's photo the guest may delete: (submission ID, undecided)
    photos: dict[int, tuple[int, bool]]

    def done_task(self, t: Task) -> bool:
        return task_reason(t.id) in self.done

    def undecided(self, t: Task) -> bool:
        return t.method in SUBMIT_METHODS and self.reviews.get(t.id) == "" and self.done_task(t)

    def pinned(self, t: Task) -> bool:
        """Undecided in the current stage, or sent back for a retake: above the batch, outside its count."""
        if self.undecided(t):
            return t.stage_id == self.stage_id
        return self.reviews.get(t.id) == "retake" and not self.done_task(t)


def view(db: DbSession, guest: Guest, tasks: list[Task], mine: progress.Progress | None = None) -> View:
    """mine: what the guest has done, when the caller has just read it."""
    d = stages.shared_day(db)
    mine = progress.read(db, guest.id) if mine is None else mine
    reviews, kept = _submitted(mine.sent)
    return View(mine.done, reviews, shared.partners(db), d.current.id if d.current else None,
                places.full(db, guest.id, tasks), kept)


def _state(t: Task, v: View) -> str:
    if v.done_task(t):
        return "review" if v.undecided(t) and t.stage_id == v.stage_id else "done"
    return "full" if t.id in v.full else "available"


def _out(t: Task, v: View) -> TaskOut:
    review = v.reviews.get(t.id, "")
    partner = v.by_id.get(t.partner_id)
    photo_id, photo_undecided = v.photos.get(t.id, (None, False))
    return TaskOut(id=t.id, type=t.type, text=t.text, points=t.points, coins=t.coins,
                   partner_name=partner.name if partner else "", done=v.done_task(t), state=_state(t, v),
                   method=t.method, link=t.link,
                   window_end=t.window_end.astimezone(EVENT_TZ) if t.window_end else None,
                   timer_seconds=t.timer_seconds,
                   locked=t.requires_task_id is not None and task_reason(t.requires_task_id) not in v.done,
                   review=review if review in REVIEWS else "", photo_id=photo_id, photo_undecided=photo_undecided)


def task_out(db: DbSession, guest: Guest, t: Task, mine: progress.Progress | None = None) -> TaskOut:
    v = view(db, guest, [t], mine)
    out = _out(t, v)
    if v.done_task(t) and not v.undecided(t) and v.reviews.get(t.id, "") not in REVIEWS:
        out.message = t.done_message
    return out


def _order(t: Task, by_id: dict[int, Partner]) -> tuple:
    # Tasks with a time window first (soonest to close on top), then partners by package, then the rest
    if t.window_end or t.window_start:
        return (0, t.window_end or t.window_start, t.position, t.id)
    partner = by_id.get(t.partner_id)
    if partner:
        rank = PACKAGE_ORDER.index(partner.package) if partner.package else len(PACKAGE_ORDER)
        return (1, rank, t.position, t.id)
    return (2, 0, t.position, t.id)


def _open(t: Task, at: datetime) -> bool:
    """A time-window task is on only while its window is open."""
    return (t.window_start is None or t.window_start <= at) and (t.window_end is None or at < t.window_end)


def totals(db: DbSession, guest: Guest) -> tuple[int, int]:
    """Points and coins: everything earned, less the coins spent in the market. The stored totals, read fresh."""
    row = db.execute(select(Guest.points, Guest.coins).where(Guest.id == guest.id)).one()
    return row[0], row[1]


@router.get("/api/feed")
def feed(guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Feed:
    """The batch on screen: polls, coming back to the screen and returning from a task keep it."""
    return _feed(db, guest, advance=False)


def _windowed(t: Task) -> bool:
    return t.window_start is not None or t.window_end is not None


@dataclass
class Batch:
    tasks: list[Task]
    # The last rotating card in it: where the next batch starts after; None when it has none
    last: Task | None


def _batch(stage: Stage, tasks: list[Task], v: View, after: Task | None) -> Batch:
    """The cards one guest sees in the stage: pinned ones (undecided, or sent back for a retake) above, then B cards:
    open time windows first, then the rotation from the card after `after`, wrapping at the end. Done cards leave
    the batch (a decided one shows «Выполнено» on its page and on the phone's saved copy); full ones stay with
    their label, since places can free up."""
    def order(x: Task) -> tuple:
        return _order(x, v.by_id)

    pinned = sorted((x for x in tasks if v.pinned(x)), key=order)
    rest = [x for x in tasks if not v.pinned(x) and not v.done_task(x)]
    windows = sorted((x for x in rest if _windowed(x)), key=order)[:stage.batch_size]
    rotating = sorted((x for x in rest if not _windowed(x)), key=order)
    if after is not None:
        # By its place in the current order, so a card done, added or switched off since doesn't skip or repeat others
        mark = order(after)
        split = next((i for i, x in enumerate(rotating) if order(x) > mark), len(rotating))
        rotating = rotating[split:] + rotating[:split]
    shown = rotating[:max(0, stage.batch_size - len(windows))]
    return Batch(pinned + windows + shown, shown[-1] if shown else None)


def _further(card: Task, last: Task | None, after: Task | None, v: View) -> bool:
    """Whether `card` comes later than `last` in the rotation that starts after `after`."""
    if last is None:
        return True

    def place(x: Task) -> tuple:
        key = _order(x, v.by_id)
        return (after is not None and key <= _order(after, v.by_id), key)
    return place(card) > place(last)


def _push(db: DbSession) -> FeedPush | None:
    m = push.shared_latest(db)
    return FeedPush(id=m.id, kind=m.kind, title=m.title, text=m.text, url=push.url(m)) if m else None


def _feed(db: DbSession, guest: Guest, advance: bool) -> Feed:
    # The quiz router builds on this one, so it is imported here, not at the top
    from app.routers.quiz import settle
    # The guest as read for this request holds the totals, unless a quiz was paid just now
    points, coins = totals(db, guest) if settle(db, guest.id) else (guest.points, guest.coins)
    d = stages.shared_day(db)
    lv = levels.place(levels.shared_load(db), points)
    mine = {"points": points, "coins": coins, "level": lv.name if lv else "", "to_next": lv.to_next if lv else None,
            "new_level": lv.name if levels.climbed(db, guest, lv) else None,
            "new_badges": [NewBadge(code=b.code, name=b.name, rule=b.rule) for b in badges.fresh(db, guest.id)],
            "queue_size": settings.shared_number(db, "upload_queue_size"),
            "push": _push(db), "ask_push": push.should_ask(db, guest.id), "coins_market": settings.coins_market(db)}
    first = d.stages[0].starts_at.astimezone(EVENT_TZ) if d.stages else None
    if d.current is None:
        out = Feed(**mine, state=d.state, stage_count=len(d.stages), starts_at=first, stage=None, tasks=[])
        db.commit()
        return out
    t = stages.now()
    every = shared.tasks(db)
    # With the market off, a task done by a market purchase is not shown
    tasks = [x for x in every.values() if x.active and x.stage_id == d.current.id and _open(x, t)
             and (mine["coins_market"] or x.method != "market")]
    v = view(db, guest, tasks)
    rotation = db.get(FeedRotation, (guest.id, d.current.id))
    # The first page load in a stage shows the top of the rotation; each later one the cards after the last shown
    mark = (rotation.last_task_id if advance else rotation.after_task_id) if rotation else None
    after = every.get(mark) if mark else None
    batch = _batch(d.current, tasks, v, after)
    if advance:
        last = batch.last or after
        stmt = insert(FeedRotation).values(guest_id=guest.id, stage_id=d.current.id,
                                           after_task_id=after.id if after else None,
                                           last_task_id=last.id if last else None)
        db.execute(stmt.on_conflict_do_update(index_elements=["guest_id", "stage_id"], set_={
            "after_task_id": stmt.excluded.after_task_id, "last_task_id": stmt.excluded.last_task_id}))
    elif rotation and batch.last is not None and _further(batch.last, every.get(rotation.last_task_id)
                                                          if rotation.last_task_id else None, after, v):
        # A card done since the page load let the batch fill from the next one: that card has been shown now, so
        # the next page load starts after it. Only the last card shown moves; this batch stays as it is
        db.execute(update(FeedRotation).where(
            FeedRotation.guest_id == guest.id, FeedRotation.stage_id == d.current.id,
            FeedRotation.after_task_id.is_not_distinct_from(after.id if after else None),
        ).values(last_task_id=batch.last.id))
    out = Feed(**mine, state=d.state, stage_count=len(d.stages), starts_at=first, stage=stage_out(d.current),
               tasks=[_out(x, v) for x in batch.tasks])
    # Once: the level and badge moments marked seen, the rotation moved
    db.commit()
    return out


@router.post("/api/feed/next")
def feed_next(guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Feed:
    """A page load of /app (opening the app or a reload): the next batch of the rotation."""
    return _feed(db, guest, advance=True)


@router.get("/api/tasks/{task_id}")
def task(task_id: int, guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> TaskOut:
    t = shared.task(db, task_id)
    if t is None or not t.active:
        raise HTTPException(404, "task_not_found")
    return task_out(db, guest, t)


class Award(BaseModel):
    # awarded: points added now · already: done before, nothing added · unavailable: not on at this moment ·
    # limit: all its places are taken («Лимит исчерпан»), nothing added · game_over: the last stage has ended
    result: str
    task: TaskOut
    # This was the guest's last task (app.winners): «Вы всё выполнили!»
    finished: bool = False


def available(db: DbSession, t: Task, d: stages.Day | None = None) -> bool:
    """A task can be done now: its stage is the current one and its window is open. d: the day, when the caller has
    it."""
    d = stages.day(db) if d is None else d
    return t.active and d.current is not None and t.stage_id == d.current.id and _open(t, stages.now())


def _award(db: DbSession, guest: Guest, t: Task) -> Award:
    """Award a QR or link task once per guest, only while it is on: its stage is the current one and its window is
    open."""
    reason = task_reason(t.id)
    # Two phones of the same guest scanning at once still award once: what is done is read under the guest's lock,
    # so the ledger needn't read it again
    ledger.lock(db, guest.id)
    mine = progress.read(db, guest.id)
    if reason in mine.done:
        return Award(result="already", task=task_out(db, guest, t, mine))
    d = stages.shared_day(db)
    if d.state == "over":
        return Award(result="game_over", task=task_out(db, guest, t, mine))
    if not available(db, t, d):
        return Award(result="unavailable", task=task_out(db, guest, t, mine))
    # The place is checked and taken under the task's lock, so two guests can't both take the last one
    if not places.take(db, guest.id, t):
        db.rollback()
        return Award(result="limit", task=task_out(db, guest, t))
    # Points × the running stage's multiplier (available() made it this task's stage); coins as they are
    ledger.write(db, guest.id, reason, "task", t.points, t.coins, multiplier=d.current.multiplier,
                 stage_id=d.current.id, new=True)
    mine.add(reason)
    badges.sync(db, [guest.id], actor=guest.id, rules=badges.TASK_RULES, mine=mine)
    # The answer is worked out in the same transaction, before the commit hands the connection back
    out = Award(result="awarded", task=task_out(db, guest, t, mine),
                finished=winners.finished(mine.done, winners.task_ids(db)))
    db.commit()
    return out


class Scan(BaseModel):
    code: str


@router.post("/api/scan")
def scan(body: Scan, guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Award:
    code = body.code.strip()
    t = next((x for x in shared.tasks(db).values() if x.qr_code == code and x.method == "qr"), None) or db.scalar(
        select(Task).where(Task.qr_code == code, Task.method == "qr"))
    if t is None:
        raise HTTPException(404, "qr_not_found")
    return _award(db, guest, t)


@router.post("/api/tasks/{task_id}/complete")
def complete(task_id: int, guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Award:
    t = shared.task(db, task_id)
    if t is None or not t.active:
        raise HTTPException(404, "task_not_found")
    # Only link tasks are confirmed by the guest; QR tasks need the code from the venue
    if t.method != "link":
        raise HTTPException(400, "not_a_link_task")
    return _award(db, guest, t)
