"""What the admin sets (stages, tasks, partners, levels, badges, settings) and the latest push, read once and shared by
every guest's request for a couple of seconds. With 500 guests each tap read these again, a round trip each to Neon,
while holding a database slot. A read here happens in a session of its own, so the rows are detached copies: callers
only read them, never change or add them. An admin save clears everything once it commits (settings.bump marks the
session); there is one container (max_instances 1), so that reaches every request. Admin pages and anything that writes
read the tables directly, never through here."""
import threading
import time
from collections.abc import Callable
from typing import Any

from sqlalchemy import event, select
from sqlalchemy.orm import Session as DbSession

from app.db import SessionLocal
from app.models import Partner, Task

# Tests set it to 0: every read then goes to the caller's own session, as before
SECONDS = 2.0

_lock = threading.Lock()
_loading: dict[str, threading.Lock] = {}
_kept: dict[str, tuple[float, Any]] = {}
# Moves on every clear: a read that started before a clear never stores what it read
_generation = 0


def forget() -> None:
    global _generation
    with _lock:
        _generation += 1
        _kept.clear()


def get(db: DbSession, key: str, load: Callable[[DbSession], Any]) -> Any:
    """The shared answer for key, read with load at most once every SECONDS. With SECONDS at 0, load(db)."""
    if SECONDS <= 0:
        return load(db)
    with _lock:
        hit = _kept.get(key)
        if hit is not None and time.monotonic() - hit[0] < SECONDS:
            return hit[1]
        loading = _loading.setdefault(key, threading.Lock())
    # One read at a time per key: the others wait for it instead of all reading the same rows
    with loading:
        with _lock:
            hit = _kept.get(key)
            if hit is not None and time.monotonic() - hit[0] < SECONDS:
                return hit[1]
            generation = _generation
        with SessionLocal() as own:
            value = load(own)
        with _lock:
            if generation == _generation:
                _kept[key] = (time.monotonic(), value)
        return value


# settings.bump sets this in the session's info; the clear waits for the commit, so no request reads the old rows
# again after it
CHANGED = "shared_changed"


@event.listens_for(SessionLocal, "after_commit")
def _after_commit(session: DbSession) -> None:
    if session.info.pop(CHANGED, False):
        forget()


@event.listens_for(SessionLocal, "after_rollback")
def _after_rollback(session: DbSession) -> None:
    session.info.pop(CHANGED, None)


# The shared copies guests' requests read

def _tasks(db: DbSession) -> dict[int, Task]:
    return {t.id: t for t in db.scalars(select(Task))}


def tasks(db: DbSession) -> dict[int, Task]:
    """Every task by ID, switched off ones too."""
    return get(db, "tasks", _tasks)


def _partners(db: DbSession) -> dict[int, Partner]:
    return {p.id: p for p in db.scalars(select(Partner))}


def partners(db: DbSession) -> dict[int, Partner]:
    return get(db, "partners", _partners)


def task(db: DbSession, task_id: int) -> Task | None:
    """One task from the shared copy; one added since that copy was read comes from the caller's session."""
    return tasks(db).get(task_id) or db.get(Task, task_id)
