"""Which stage of the day is on now. The schedule lives in the stages table (uploaded by the admin)."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app import shared
from app.models import Stage

# Dushanbe is UTC+5 all year (no daylight saving). Times in the admin's file are read in this zone.
EVENT_TZ = timezone(timedelta(hours=5))


def now() -> datetime:
    """The server clock; tests replace it to stand inside a stage."""
    return datetime.now(timezone.utc)


@dataclass
class Day:
    # none: no schedule uploaded · before: stage 1 not started · running · over: last stage ended
    state: str
    stages: list[Stage]
    current: Stage | None = None


def _active(db: DbSession) -> list[Stage]:
    # A stage the admin switched off is left out of the day
    return list(db.scalars(select(Stage).where(Stage.active).order_by(Stage.number)))


def day(db: DbSession) -> Day:
    return _day(_active(db))


def shared_day(db: DbSession) -> Day:
    """The day for a guest's request, from the shared copy of the schedule (app.shared): read-only stages."""
    return _day(shared.get(db, "stages", _active))


def _day(stages: list[Stage]) -> Day:
    if not stages:
        return Day("none", stages)
    t = now()
    if t < stages[0].starts_at:
        return Day("before", stages)
    if t >= stages[-1].ends_at:
        return Day("over", stages)
    # Between two stages (a gap in the schedule) the earlier one stays on
    current = [s for s in stages if s.starts_at <= t][-1]
    return Day("running", stages, current)


def multiplier(db: DbSession) -> Decimal:
    """The running stage's points multiplier; 1 outside the day's schedule."""
    d = day(db)
    return d.current.multiplier if d.current else Decimal(1)


def market_opens_at(db: DbSession) -> datetime | None:
    """The start of the first stage marked «Маркет»; None when no stage is marked."""
    return db.scalar(select(Stage.starts_at).where(Stage.market, Stage.active).order_by(Stage.number).limit(1))


def advance(db: DbSession) -> bool:
    """Start the next stage now. False when there is no next stage (schedule empty, last stage on, or over).
    The caller commits."""
    d = day(db)
    t = now()
    if d.state == "before":
        d.stages[0].starts_at = t
    elif d.state == "running":
        i = d.stages.index(d.current)
        if i + 1 >= len(d.stages):
            return False
        d.current.ends_at = t
        d.stages[i + 1].starts_at = t
    else:
        return False
    db.flush()
    return True
