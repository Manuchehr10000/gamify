"""What one guest has done, read in one round trip: the reasons of their standing score rows and their submissions. A
tap reads it once, under the guest's lock when it will write, and the task card and the badges are worked out from it
instead of each reading the same rows again."""
from dataclasses import dataclass

from sqlalchemy import Boolean, Integer, String, cast, literal, null, select, union_all
from sqlalchemy.orm import Session as DbSession

from app import ledger
from app.models import ScoreEvent, Submission


@dataclass
class Sent:
    task_id: int
    id: int
    status: str
    has_photo: bool


@dataclass
class Progress:
    # The reasons of the guest's standing rows: task:{id} in it means the task is done
    done: set[str]
    # The guest's submissions, oldest first
    sent: list[Sent]

    def add(self, reason: str, sent: Sent | None = None) -> None:
        """What this request has just written, so the reads above stay true without a second look."""
        self.done.add(reason)
        if sent is not None:
            self.sent.append(sent)


def read(db: DbSession, guest_id: int) -> Progress:
    reasons = select(literal("r"), ScoreEvent.reason, cast(null(), Integer), cast(null(), Integer),
                     cast(null(), String), cast(null(), Boolean)).where(ScoreEvent.guest_id == guest_id,
                                                                         ledger.standing())
    sent = select(literal("s"), cast(null(), String), Submission.task_id, Submission.id, Submission.status,
                  Submission.photo.is_not(None)).where(Submission.guest_id == guest_id)
    out = Progress(set(), [])
    for kind, reason, task_id, sid, status, has_photo in db.execute(union_all(reasons, sent)):
        if kind == "r":
            out.done.add(reason)
        else:
            out.sent.append(Sent(task_id, sid, status, has_photo))
    out.sent.sort(key=lambda s: s.id)
    return out
