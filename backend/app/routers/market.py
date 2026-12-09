from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from app import badges, ledger, places, settings, stages
from app.auth import current_guest
from app.db import get_db
from app.guests import random_code
from app.models import Guest, Prize, Redemption, Task
from app.routers.feed import partners, task_reason, totals
from app.stages import EVENT_TZ

router = APIRouter(prefix="/api/market")


class PrizeOut(BaseModel):
    id: int
    name: str
    partner: str
    # The partner's logo for its white tile (GET /api/partners/{id}/logo with its version); None with no logo
    partner_logo: str | None
    price: int
    left: int
    # The guest's purchase: the code in their stand QR, and when the stand handed the prize over
    code: str | None
    issued_at: datetime | None


class Market(BaseModel):
    coins: int
    open: bool
    # None: no stage is marked «Маркет» yet
    opens_at: datetime | None
    prizes: list[PrizeOut]


def local(dt: datetime | None) -> datetime | None:
    return dt.astimezone(EVENT_TZ) if dt else None


def _sold_of(db: DbSession, prize_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Redemption).where(Redemption.prize_id == prize_id))


def _sold(db: DbSession) -> dict[int, int]:
    return dict(db.execute(select(Redemption.prize_id, func.count()).group_by(Redemption.prize_id)).all())


def _market(db: DbSession, guest: Guest) -> Market:
    opens_at = stages.market_opens_at(db)
    mine = {r.prize_id: r for r in db.scalars(select(Redemption).where(Redemption.guest_id == guest.id))}
    sold = _sold(db)
    by_id = partners(db)
    # A prize removed from the file stays on the screen of a guest who already bought it
    prizes = [p for p in db.scalars(select(Prize).order_by(Prize.position, Prize.id)) if p.active or p.id in mine]
    return Market(
        coins=totals(db, guest)[1],
        open=opens_at is not None and stages.now() >= opens_at,
        opens_at=local(opens_at),
        prizes=[PrizeOut(id=p.id, name=p.name, partner=by_id[p.partner_id].name,
                         partner_logo=_logo_url(by_id[p.partner_id]), price=p.price,
                         left=max(0, p.quantity - sold.get(p.id, 0)),
                         code=mine[p.id].code if p.id in mine else None,
                         issued_at=local(mine[p.id].issued_at) if p.id in mine else None) for p in prizes],
    )


def _logo_url(partner) -> str | None:
    return f"/api/partners/{partner.id}/logo?v={partner.version}" if partner.logo is not None else None


@router.get("")
def market(guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Market:
    return _market(db, guest)


def _new_code(db: DbSession) -> str:
    while True:
        code = random_code(6)
        if not db.scalar(select(Redemption.id).where(Redemption.code == code)):
            return code


@router.post("/{prize_id}/buy")
def buy(prize_id: int, guest: Guest = Depends(current_guest), db: DbSession = Depends(get_db)) -> Market:
    # With «Coins and market» off there is no market: a buy sent straight to the API is refused too
    if not settings.coins_market(db):
        raise HTTPException(409, "market_off")
    # Lock the guest first: one guest's two taps can't spend the same coins twice. The prize's lock comes last, for
    # the final count and the commit only: held for the whole buy, 100 guests rushing one prize took turns for 20 s
    db.execute(select(Guest.id).where(Guest.id == guest.id).with_for_update())
    prize = db.scalar(select(Prize).where(Prize.id == prize_id))
    if prize is None or not prize.active:
        raise HTTPException(404, "prize_not_found")
    opens_at = stages.market_opens_at(db)
    if opens_at is None or stages.now() < opens_at:
        raise HTTPException(409, "market_closed")
    if db.scalar(select(Redemption.id).where(Redemption.guest_id == guest.id, Redemption.prize_id == prize.id)):
        raise HTTPException(409, "already_bought")
    # Sold out already: answered at once, without waiting in the prize's line
    if _sold_of(db, prize.id) >= prize.quantity:
        raise HTTPException(409, "sold_out")
    # The stored total, read under the guest's lock
    if totals(db, guest)[1] < prize.price:
        raise HTTPException(409, "not_enough_coins")
    db.add(Redemption(guest_id=guest.id, prize_id=prize.id, code=_new_code(db)))
    ledger.write(db, guest.id, f"buy:{prize.id}", "buy", 0, -prize.price)
    # «Выполнение» = Маркет: the first purchase completes the task, once, while it has a place left; the purchase
    # itself goes through either way
    for t in db.scalars(select(Task).where(Task.active, Task.method == "market")):
        if places.take(db, guest.id, t):
            # At the multiplier of the stage running at the purchase
            ledger.write(db, guest.id, task_reason(t.id), "task", t.points, t.coins, multiplier=stages.multiplier(db))
    badges.sync(db, [guest.id], actor=guest.id)
    # Now the prize, read again under its lock: guests after the last item take turns here, and the count includes
    # this purchase, so only as many as the stock keep theirs. FOR NO KEY UPDATE: the purchase row already holds a key
    # share on the prize (its foreign key), and a full FOR UPDATE would deadlock two buyers holding one each
    q = select(Prize.active, Prize.quantity).where(Prize.id == prize.id).with_for_update(key_share=True)
    active, quantity = db.execute(q).one()
    if not active or _sold_of(db, prize.id) > quantity:
        db.rollback()
        raise HTTPException(404 if not active else 409, "prize_not_found" if not active else "sold_out")
    db.commit()
    return _market(db, guest)
