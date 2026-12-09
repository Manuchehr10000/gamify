import time
from collections import deque
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app import config, ledger, push, settings
from app.auth import client_address, current_guest, start_session
from app.db import get_db
from app.guests import normalize
from app.models import Guest, ScoreEvent

router = APIRouter()

ARRIVAL = "forum_arrival"


class Me(BaseModel):
    first_name: str
    consented: bool
    arrival_points: int
    # The app's web push key; empty when pushes aren't set up, and then the app never asks
    vapid_public_key: str


def _me(db: DbSession, guest: Guest) -> Me:
    points = db.scalar(select(ScoreEvent.points).where(
        ScoreEvent.guest_id == guest.id, ScoreEvent.reason == ARRIVAL))
    return Me(first_name=guest.first_name, consented=guest.consented_at is not None,
              arrival_points=points or 0, vapid_public_key=config.VAPID_PUBLIC_KEY if push.ready() else "")


# Wrong IDs one address may try in a minute: a printed card's ID is the guest's only key, so a script guessing IDs
# is cut off, while a hall of guests behind one Wi-Fi mistyping now and then never reaches it. Kept in memory: one
# container runs the backend (max_instances 1)
MISSES_PER_MINUTE = 30
_misses: dict[str, deque[float]] = {}


def _recent_misses(address: str, now: float) -> deque[float]:
    # Addresses quiet for a minute are dropped now and then, so guesses spread over many addresses can't grow it
    if len(_misses) > 10_000:
        for old in [a for a, m in _misses.items() if not m or m[-1] <= now - 60]:
            del _misses[old]
    misses = _misses.setdefault(address, deque())
    while misses and misses[0] <= now - 60:
        misses.popleft()
    return misses


@router.get("/b/{code}")
def open_badge(request: Request, code: str, via: str = "",
               db: DbSession = Depends(get_db)) -> RedirectResponse:
    address, now = client_address(request), time.monotonic()
    misses = _recent_misses(address, now)
    if len(misses) >= MISSES_PER_MINUTE:
        raise HTTPException(429, "too_many_tries")
    guest = db.scalar(select(Guest).where(Guest.code == normalize(code)))
    if not guest:
        misses.append(now)
        # A typed or scanned ID goes back to /r, which says «ID не найден»; a badge link to the welcome page
        missing = "/r?error=notfound" if via == "r" else "/app/welcome?error=badge"
        return RedirectResponse(f"{config.FRONTEND_URL}{missing}", status_code=302)
    token = start_session(db, guest_id=guest.id)
    # The fragment never reaches a server log; the app moves the token to its storage
    return RedirectResponse(f"{config.FRONTEND_URL}/app/welcome#token={token}", status_code=302)


@router.get("/api/me")
def me(guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Me:
    return _me(db, guest)


@router.post("/api/consent")
def consent(guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Me:
    if guest.consented_at is None:
        guest.consented_at = datetime.now(timezone.utc)
    ledger.write(db, guest.id, ARRIVAL, "arrival", settings.number(db, "arrival_points"), 0)
    db.commit()
    return _me(db, guest)


class Name(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    # The form's consent tick: the name can't be sent without it
    consent: bool


@router.post("/api/me/name")
def set_name(body: Name, guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Me:
    """A blank ID's first entry: the name ties the ID to this guest. Once set, only the help desk changes it."""
    first, last = body.first_name.strip(), body.last_name.strip()
    if not first or not last or not body.consent:
        raise HTTPException(422, "name_and_consent")
    # Locked, so two phones sending the form at once can't both name the ID
    db.refresh(guest, with_for_update=True)
    if guest.first_name:
        # The same form sent again (the Worker resends a dropped one) reads as done; another name is refused
        if (guest.first_name, guest.last_name) == (first, last):
            return _me(db, guest)
        raise HTTPException(409, "named")
    guest.first_name, guest.last_name = first, last
    # The tick is the consent: the arrival points come with it, committed together with the name
    return consent(guest, db)
