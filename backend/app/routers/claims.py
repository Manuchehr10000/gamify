import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Path, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session as DbSession

from app import badges, claims, ledger, levels, photos, places, progress, settings, shared, stages, winners
from app.auth import current_guest
from app.db import get_db
from app.models import Claim, Guest, Submission, Task
from app.places import SUBMIT_METHODS
from app.routers.feed import TaskOut, _open, task_out, task_reason

# Sending a photo or text in two steps, so a phone that drops the network or is closed loses nothing: first a small
# claim with the phone's submission ID, which the server checks and times; then the files. Points are paid when the
# files arrive (a text-only claim pays at once), so a claim that lapses pays nothing
router = APIRouter()

TEXT_MAX = 500
# Made on the phone and repeated on every retry of that send; it becomes a path segment, so letters, digits, - and _
CLAIM_ID = r"^[A-Za-z0-9_-]{1,64}$"
PHOTO_METHODS = {"photo", "photo_text"}


class ClaimIn(BaseModel):
    id: str = Field(pattern=CLAIM_ID)
    # Checked below, after line breaks are counted as the guest's counter counts them
    text: str = Field(default="", max_length=4 * TEXT_MAX)


class ClaimOut(BaseModel):
    # claimed: place held, the photo comes next · awarded: points added · already: done before, nothing added ·
    # stage_closed: its stage isn't on · time_up: its window has closed · limit: all its places are taken ·
    # game_over: the last stage has ended, nothing is sent any more
    result: str
    task: TaskOut
    # This send did the guest's last task (app.winners): «Вы всё выполнили!»
    finished: bool = False


def _result(db: DbSession, guest: Guest, t: Task, result: str, mine: progress.Progress | None = None) -> ClaimOut:
    # Only a send that counted can be the last one; a repeat of one reads what the guest has done
    done = (mine.done if mine else ledger.done(db, guest.id)) if result == "awarded" else set()
    return ClaimOut(result=result, task=task_out(db, guest, t, mine),
                    finished=result == "awarded" and winners.finished(done, winners.task_ids(db)))


def _repeat(db: DbSession, guest: Guest, t: Task, c: Claim) -> ClaimOut:
    """A claim or files upload the server has seen before: the first result again, nothing paid twice."""
    if claims.expired(c):
        c.state = "lapsed"
        db.commit()
        raise HTTPException(410, "claim_lapsed")
    if c.state == "open":
        return _result(db, guest, t, "claimed")
    s = db.scalar(select(Submission).where(Submission.guest_id == guest.id, Submission.upload == c.id)
                  .order_by(Submission.id.desc()).limit(1))
    # A late retry of a send a moderator already sent back is not a new send, even with the same photo or text
    if s is not None and s.status == "retake":
        raise HTTPException(409, "sent_back")
    return _result(db, guest, t, "awarded" if s is not None else "already")


def _pay(db: DbSession, guest: Guest, t: Task, c: Claim, mine: progress.Progress, photo: bytes | None = None,
         thumb: bytes | None = None) -> ClaimOut:
    """Pay the task once, for the claim's stage and at its multiplier even if either has changed since, and keep what
    the guest sent. mine: what the guest has done, read under the guest's lock."""
    reason = task_reason(t.id)
    # Set first: a claim made in this request is then written once, already done
    c.state = "done"
    added = reason not in mine.done
    if added:
        ledger.write(db, guest.id, reason, "task", t.points, t.coins, multiplier=c.multiplier, stage_id=c.stage_id,
                     new=True)
        s = Submission(guest_id=guest.id, task_id=t.id, photo=photo, thumb=thumb, text=c.text, upload=c.id,
                       photo_token=secrets.token_urlsafe(24) if photo is not None else None)
        db.add(s)
        db.flush()
        # Undecided: a moderator hasn't seen it yet
        mine.add(reason, progress.Sent(t.id, s.id, "", photo is not None))
        badges.sync(db, [guest.id], actor=guest.id, rules=badges.TASK_RULES, mine=mine)
    # The answer is worked out in the same transaction, before the commit hands the connection back
    out = _result(db, guest, t, "awarded" if added else "already", mine)
    db.commit()
    return out


@router.post("/api/tasks/{task_id}/claim")
def claim(task_id: int, body: ClaimIn, guest: Guest = Depends(current_guest),
          db: DbSession = Depends(get_db)) -> ClaimOut:
    t = shared.task(db, task_id)
    if t is None:
        raise HTTPException(404, "task_not_found")
    if t.method not in SUBMIT_METHODS:
        raise HTTPException(400, "wrong_method")
    # The guest's claims go one after another: a retry racing its first try, or a second phone, finds the first
    ledger.lock(db, guest.id)
    # In one read: this claim, if the server has seen it, and the guest's open claim for the task, if any
    found = list(db.scalars(select(Claim).where(or_(
        Claim.id == body.id, and_(Claim.guest_id == guest.id, Claim.task_id == t.id, Claim.state == "open")))))
    c = next((x for x in found if x.id == body.id), None)
    if c is not None:
        if c.guest_id != guest.id or c.task_id != t.id:
            raise HTTPException(409, "claim_taken")
        return _repeat(db, guest, t, c)
    # Browsers may send line breaks as \r\n; the guest's counter saw one character each
    # A hidden NUL character can't be stored in Postgres text: it is dropped, as the guest never saw it
    text = body.text.replace("\r\n", "\n").replace("\x00", "").strip() if t.method != "photo" else ""
    if len(text) > TEXT_MAX:
        raise HTTPException(400, "text_too_long")
    if t.method != "photo" and not text:
        raise HTTPException(400, "text_required")
    mine = progress.read(db, guest.id)
    if task_reason(t.id) in mine.done:
        return _result(db, guest, t, "already", mine)
    # The claim's server time sets the stage
    d, now = stages.shared_day(db), stages.now()
    if d.state == "over":
        return _result(db, guest, t, "game_over", mine)
    if not t.active or d.current is None or t.stage_id != d.current.id:
        return _result(db, guest, t, "stage_closed", mine)
    if not _open(t, now):
        return _result(db, guest, t, "time_up" if t.window_end and now >= t.window_end else "stage_closed", mine)
    # One place per task: a claim from another phone still waiting for its photo holds it, unless it has lapsed
    held = next((x for x in found if x.guest_id == guest.id and x.task_id == t.id and x.state == "open"), None)
    if held is not None:
        if not claims.expired(held):
            raise HTTPException(409, "claim_open")
        held.state = "lapsed"
    # The place is checked and taken in one locked step: of two guests after the last place, one gets it. A guest
    # sent back for a retake still holds theirs, so their claim passes even when the task is full
    if not places.take(db, guest.id, t):
        db.rollback()
        return _result(db, guest, t, "limit")
    c = Claim(id=body.id, guest_id=guest.id, task_id=t.id, text=text, created_at=now, stage_id=d.current.id,
              multiplier=d.current.multiplier,
              expires_at=now + timedelta(minutes=settings.shared_number(db, "claim_minutes")), state="open")
    db.add(c)
    # A text-only task has no files step: it counts now
    if t.method not in PHOTO_METHODS:
        return _pay(db, guest, t, c, mine)
    out = _result(db, guest, t, "claimed", mine)
    db.commit()
    return out


def _read(upload: UploadFile, max_bytes: int, max_side: int, too_large: str) -> bytes:
    """The upload as a JPEG (checked by its content) within the limits, its metadata segments dropped."""
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, too_large)
    size = photos.jpeg_size(data)
    if size is None:
        raise HTTPException(400, "not_a_jpeg")
    if max(size) > max_side:
        raise HTTPException(400, too_large)
    # The phone's redraw already drops GPS and camera data; this keeps an old cached app version from storing it
    return photos.strip_metadata(data)


@router.post("/api/claims/{claim_id}/files")
def files(claim_id: str = Path(pattern=CLAIM_ID), photo: UploadFile = File(), thumb: UploadFile = File(),
          guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> ClaimOut:
    # A plain def runs in the thread pool, so reading the spooled upload and the database don't stall other guests
    photo_data = _read(photo, photos.MAX_BYTES, photos.MAX_SIDE, "photo_too_large")
    thumb_data = _read(thumb, photos.THUMB_MAX_BYTES, photos.THUMB_SIDE, "thumb_too_large")
    ledger.lock(db, guest.id)
    c = db.get(Claim, claim_id)
    # Another guest's claim ID is unknown here, as if it didn't exist
    if c is None or c.guest_id != guest.id:
        raise HTTPException(404, "claim_not_found")
    t = shared.task(db, c.task_id)
    if t.method not in PHOTO_METHODS:
        raise HTTPException(400, "wrong_method")
    if c.state != "open" or claims.expired(c):
        return _repeat(db, guest, t, c)
    return _pay(db, guest, t, c, progress.read(db, guest.id), photo_data, thumb_data)


class Deleted(BaseModel):
    # deleted: the photo is gone, points and coins stay as the moderator left them · withdrawn: it was undecided, so
    # the submission is withdrawn, its points and coins taken back and its place in the task's limit freed
    result: str
    task: TaskOut


@router.delete("/api/submissions/{submission_id}/photo")
def delete_photo(submission_id: int, guest: Guest = Depends(current_guest),
                 db: DbSession = Depends(get_db)) -> Deleted:
    """The guest deletes their own photo. Checked under the submission's lock, as a moderator's decision is: a
    decision made while the guest was confirming is never lost, and decides which of the two this is."""
    s = db.scalar(select(Submission).where(Submission.id == submission_id).with_for_update())
    # Another guest's submission is unknown here, as if it didn't exist
    if s is None or s.guest_id != guest.id or not db.scalar(
            select(Submission.photo.is_not(None)).where(Submission.id == s.id)):
        raise HTTPException(404, "photo_not_found")
    result = "deleted"
    if s.status == "":
        result = "withdrawn"
        # Guests a withdrawal may move in or out of a «Первые N» badge are locked first, in id order, as a rejection
        touched = sorted({s.guest_id, *badges.first_n_guests(db, s.task_id)})
        db.execute(select(Guest.id).where(Guest.id.in_(touched)).order_by(Guest.id).with_for_update())
        award = ledger.award(db, s.guest_id, task_reason(s.task_id))
        if award:
            # As a penalty: the award stays, so the task stays closed; this takes its points and coins back. Coins
            # may go below zero if they were spent
            ledger.take_back(db, award, f"withdraw:{s.id}", "withdraw", reverse=False)
        s.status = "withdrawn"
        db.flush()
        levels.dropped(db, s.guest_id)
        badges.sync(db, touched, actor=s.guest_id)
    # The photo and its thumbnail go; the text, the submission and its points rows stay. Its partner link goes too
    s.photo, s.thumb, s.photo_token = None, None, None
    db.commit()
    return Deleted(result=result, task=task_out(db, guest, db.get(Task, s.task_id)))
