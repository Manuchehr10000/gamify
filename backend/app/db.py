import asyncio
import time
from collections.abc import AsyncIterator
from weakref import WeakKeyDictionary

from sqlalchemy import create_engine, event, exc
from sqlalchemy.orm import Session, sessionmaker

from app import config

POOL_SIZE, MAX_OVERFLOW = 25, 15
# Requests that use the database at once. FastAPI runs a request's sign-in check, its endpoint and the check of its
# answer in separate pool threads, and the request keeps its connection in between: in a burst, requests holding a
# connection wait for a thread while the threads wait for a connection, and all stall until the pool's 30 s timeout.
# Waiting here, on the event loop, holds neither. Below the pool's 40, so a job's second session still finds one.
# A request spends most of its slot waiting on Neon (round trips of about 16 ms each), not on the CPU: at 10, 100 guests
# queued 3–15 s behind the slots (measured 2026-12-06, piece 049)
IN_FLIGHT = 30

engine = create_engine(config.DATABASE_URL, pool_size=POOL_SIZE, max_overflow=MAX_OVERFLOW)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

# A connection back in the pool for longer than this is checked with SELECT 1 before a request gets it: Neon may have
# closed it while it sat (its compute sleeps). One in use moments ago is handed out as it is. Checking every one, as
# pool_pre_ping does, cost each request a round trip, and more after each commit
IDLE_PING_SECONDS = 30.0
_RETURNED = "returned_at"


def ping(dbapi_connection) -> None:
    """One round trip: outside a transaction, so psycopg sends no BEGIN for it."""
    dbapi_connection.autocommit = True
    try:
        dbapi_connection.execute("SELECT 1")
    finally:
        dbapi_connection.autocommit = False


@event.listens_for(engine, "checkin")
def _returned(_dbapi_connection, record) -> None:
    record.info[_RETURNED] = time.monotonic()


@event.listens_for(engine, "checkout")
def _check_idle(dbapi_connection, record, _proxy) -> None:
    returned = record.info.get(_RETURNED)
    if returned is None or time.monotonic() - returned < IDLE_PING_SECONDS:
        return
    try:
        ping(dbapi_connection)
    except Exception as e:
        # The pool drops this connection and hands out another (a new one if need be)
        raise exc.DisconnectionError() from e


# One gate per event loop (each test client runs its own)
_gates: WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Semaphore] = WeakKeyDictionary()


def _gate() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    gate = _gates.get(loop)
    if gate is None:
        gate = _gates[loop] = asyncio.Semaphore(IN_FLIGHT)
    return gate


async def get_db() -> AsyncIterator[Session]:
    async with _gate():
        with SessionLocal() as db:
            yield db
