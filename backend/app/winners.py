"""Winners (piece 55). A guest who has done every task holds one of the first PLACES places, in order of their finish
time (their last send), once every task they sent is approved; the points ranking fills the places after them. A
retake reopens the task and a penalty or a withdrawal closes it unapproved: either drops the guest back into the points
race."""
from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session as DbSession

from app import ledger, shared, stages
from app.models import Guest, ScoreEvent, Submission

PLACES = 3
# «All tasks»: every task switched on in a stage that is on, except market tasks (and a task with no way to do it yet)
COUNTED = ("qr", "link", "photo", "text", "photo_text", "quiz", "poll")
# A moderator's decisions that approve a send
APPROVED = ("accepted", "bonus")


def task_ids(db: DbSession) -> list[int]:
    """The tasks a guest must do to finish, from the shared copies."""
    on = {s.id for s in stages.shared_day(db).stages}
    return sorted(t.id for t in shared.tasks(db).values() if t.active and t.method in COUNTED and t.stage_id in on)


def reasons(ids: list[int]) -> list[str]:
    return [f"task:{i}" for i in ids]


def done_count(done: set[str], ids: list[int]) -> int:
    """How many of the tasks the guest has done; done: the reasons of their standing rows."""
    return sum(1 for r in reasons(ids) if r in done)


def finished(done: set[str], ids: list[int]) -> bool:
    return bool(ids) and done_count(done, ids) == len(ids)


def locked(db: DbSession) -> list[int]:
    """The guests holding the locked places, first finisher first: every task done, every send approved, ranked and
    named. Ties in finish time go to the lower guest id."""
    ids = task_ids(db)
    if not ids:
        return []
    unapproved = select(Submission.guest_id).where(Submission.task_id.in_(ids),
                                                    Submission.status.not_in((*APPROVED, "retake")))
    return list(db.scalars(
        select(ScoreEvent.guest_id).join(Guest, Guest.id == ScoreEvent.guest_id)
        .where(ScoreEvent.reason.in_(reasons(ids)), ledger.standing(), Guest.in_rating, Guest.first_name != "",
               ScoreEvent.guest_id.not_in(unapproved))
        .group_by(ScoreEvent.guest_id).having(func.count(distinct(ScoreEvent.reason)) == len(ids))
        .order_by(func.max(ScoreEvent.created_at), ScoreEvent.guest_id).limit(PLACES)))
