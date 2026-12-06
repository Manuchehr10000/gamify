import asyncio
from collections.abc import AsyncIterator
from weakref import WeakKeyDictionary

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import config

POOL_SIZE, MAX_OVERFLOW = 25, 15
# Requests that use the database at once. FastAPI runs a request's sign-in check, its endpoint and the check of its
# answer in separate pool threads, and the request keeps its connection in between: in a burst, requests holding a
# connection wait for a thread while the threads wait for a connection, and all stall until the pool's 30 s timeout.
# Waiting here, on the event loop, holds neither. Below the pool's 40, so a job's second session still finds one.
# A request spends most of its slot waiting on Neon (about 30 round trips of about 16 ms each for a scan or a photo),
# not on the CPU: at 10, 100 guests queued 3–15 s behind the slots (measured 2026-12-06, piece 049)
IN_FLIGHT = 30

engine = create_engine(config.DATABASE_URL, pool_pre_ping=True, pool_size=POOL_SIZE, max_overflow=MAX_OVERFLOW)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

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
