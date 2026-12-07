import asyncio
import hashlib
import secrets
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app import accounts
from app.db import SessionLocal, get_db
from app.models import Guest, Session, Staff


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db: DbSession, account: Staff | None = None, guest_id: int | None = None) -> str:
    """A guest's session (guest_id) or a staff account's, which records who is acting."""
    token = secrets.token_urlsafe(32)
    if account is None:
        db.add(Session(token_hash=_hash(token), role="guest", guest_id=guest_id))
    else:
        db.add(Session(token_hash=_hash(token), role=account.role, staff_id=account.id, staff_name=account.name))
    db.commit()
    return token


STAFF_ROLES = ("admin", "moderator", "desk", "stand")
# Each bcrypt check is slow on purpose, so logins run in threads of their own, outside the database gate (app.db) and
# the endpoints' threads: a flood of wrong passwords queues here instead of holding up the guests. Each login screen
# has its own two, so a flood at one (say the moderators') doesn't keep the admin, desk or stands out. A login holds
# a connection only to read the accounts and to start the session, never during the check
_logins = {role: ThreadPoolExecutor(max_workers=2, thread_name_prefix=f"login-{role}") for role in STAFF_ROLES}
# A phone that logged in before sends its device key and is checked here, apart from the line a flood of wrong
# passwords fills: a flood can't get a key without the right secret. A made-up key costs one lookup, no bcrypt
_known = {role: ThreadPoolExecutor(max_workers=2, thread_name_prefix=f"known-{role}") for role in STAFF_ROLES}
# A device key is kept as a sessions row with this role: it marks the phone as known and never signs anyone in.
# Switching the account off, or changing its secret, deletes its rows with its sessions, so its keys stop working
DEVICE = "device"


# Staff logins one device or IP may have under way at once; more are refused at once, so a flood of wrong PINs from
# one place queues at most this many checks ahead of a real login. No lockout: the next try works once these end
LOGINS_PER_CLIENT = 5
_in_flight: dict[str, int] = {}


def client_address(request: Request) -> str:
    """Who is logging in: Cloudflare puts the caller's address in CF-Connecting-IP (the Worker passes the request on
    as it came); without it, as in local runs, the connection's own address."""
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "")


async def staff_login(request: Request, role: str, secret: str, device: str = "") -> tuple[Staff, str, str]:
    """The account whose secret this is, a new session token for it and the phone's device key (the one it sent, or
    a new one); 401 for a wrong secret, 429 when this device already has LOGINS_PER_CLIENT logins under way."""
    client = client_address(request)
    if _in_flight.get(client, 0) >= LOGINS_PER_CLIENT:
        raise HTTPException(429, "too_many_tries")
    _in_flight[client] = _in_flight.get(client, 0) + 1
    try:
        loop = asyncio.get_running_loop()
        found = await loop.run_in_executor(_known[role], _check_known, role, secret, device) if device else None
        # An unknown or old key, or another account's secret on a shared tablet, takes the usual line
        if found is None:
            found = await loop.run_in_executor(_logins[role], _check, role, secret)
        if found is None:
            raise HTTPException(401, "wrong_secret")
        return found
    finally:
        _in_flight[client] -= 1
        if not _in_flight[client]:
            del _in_flight[client]


def _check(role: str, secret: str) -> tuple[Staff, str, str] | None:
    with SessionLocal() as db:
        candidates = accounts.active(db, role)
    account = accounts.match(candidates, secret)
    if account is None:
        return None
    with SessionLocal() as db:
        device = secrets.token_urlsafe(32)
        db.add(Session(token_hash=_hash(device), role=DEVICE, staff_id=account.id, staff_name=account.name))
        return account, start_session(db, account), device


def _check_known(role: str, secret: str, device: str) -> tuple[Staff, str, str] | None:
    """The login of a phone whose device key names an account of this role: only that account's secret is checked."""
    with SessionLocal() as db:
        row = db.scalar(select(Session).where(Session.token_hash == _hash(device), Session.role == DEVICE))
        account = db.get(Staff, row.staff_id) if row is not None and row.staff_id is not None else None
    if account is None or not account.active or account.role != role or accounts.match([account], secret) is None:
        return None
    with SessionLocal() as db:
        return account, start_session(db, account), device


def _session(db: DbSession, authorization: str | None) -> Session | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    # A device key only marks a known phone: it never signs anyone in
    return db.scalar(select(Session).where(Session.token_hash == _hash(authorization[7:]), Session.role != DEVICE))


def end_staff_session(db: DbSession, authorization: str | None) -> None:
    """Ends the staff session of this token. A guest's token, or one already gone, is left as it is."""
    s = _session(db, authorization)
    if s is not None and s.role != "guest":
        db.delete(s)
        db.commit()


def current_guest(
    authorization: str | None = Header(default=None), db: DbSession = Depends(get_db)
) -> Guest:
    # The session and its guest in one read: every guest request starts here
    guest = None
    if authorization and authorization.startswith("Bearer "):
        guest = db.scalar(select(Guest).join(Session, Session.guest_id == Guest.id).where(
            Session.token_hash == _hash(authorization[7:]), Session.role == "guest"))
    if guest is None:
        raise HTTPException(401, "not_logged_in")
    return guest


def _staff(db: DbSession, authorization: str | None, roles: tuple[str, ...]) -> Staff:
    """The staff account acting, checked on the server against the roles the endpoint allows."""
    s = _session(db, authorization)
    account = db.get(Staff, s.staff_id) if s and s.staff_id is not None else None
    # A switched-off account's sessions were ended; this also refuses one still in a phone's storage
    if account is None or not account.active or account.role not in roles:
        raise HTTPException(401, "not_logged_in")
    return account


def require_role(*roles: str) -> Callable[..., Staff]:
    """A dependency that lets in only the given roles, e.g. require_role("admin", "moderator")."""
    def check(authorization: str | None = Header(default=None), db: DbSession = Depends(get_db)) -> Staff:
        return _staff(db, authorization, roles)

    return check


def current_moderator(authorization: str | None = Header(default=None), db: DbSession = Depends(get_db)) -> str:
    """The logged-in moderator's name."""
    return _staff(db, authorization, ("moderator",)).name
