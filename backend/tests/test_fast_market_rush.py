"""Piece 050: in a 100-guest rush every buy held the prize's lock for its whole run, so buyers took turns for 20 s and
sold-out buyers waited in the same line. The lock now comes last, and a sold-out prize answers without it."""
import threading
from contextlib import contextmanager

from sqlalchemy import event

from app.db import engine
from tests.test_market import buy, load, make_guest, market, prize  # noqa: F401
from tests.test_tasks import admin, clock  # noqa: F401 (fixtures)


@contextmanager
def statements():
    seen: list[str] = []

    def keep(_conn, _cursor, statement, *_args):
        seen.append(" ".join(statement.split()))

    event.listen(engine, "before_cursor_execute", keep)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", keep)


def _prize_locks(seen: list[str]) -> list[int]:
    return [i for i, s in enumerate(seen) if s.startswith("SELECT prizes.") and " FOR " in s]


def test_the_prize_is_locked_only_after_the_purchase_is_written(client, admin, clock):
    load(client, admin)
    guest = make_guest(client, "R-1", "Иван", coins=100)
    clock("14:30")
    m = market(client, guest)
    with statements() as seen:
        assert buy(client, guest, m, "Термокружка").status_code == 200
    locks = _prize_locks(seen)
    written = [i for i, s in enumerate(seen) if s.startswith("INSERT INTO redemptions")]
    assert len(locks) == 1 and written and locks[0] > written[0]


def test_a_sold_out_prize_answers_without_waiting_for_its_lock(client, admin, clock):
    load(client, admin)
    first = make_guest(client, "R-1", "Иван", coins=100)
    second = make_guest(client, "R-2", "Мария", coins=100)
    clock("14:30")
    assert buy(client, first, market(client, first), "Футболка").status_code == 200
    m = market(client, second)
    with statements() as seen:
        r = buy(client, second, m, "Футболка")
    assert (r.status_code, r.json()["detail"]) == (409, "sold_out")
    assert _prize_locks(seen) == []


def test_a_rush_on_the_last_items_sells_exactly_the_stock(client, admin, clock):
    # Термокружка: 5 in stock, 12 guests at once; nobody deadlocks, the losers keep their coins
    load(client, admin)
    guests = [make_guest(client, f"R-{i}", f"Гость {i}", coins=100) for i in range(12)]
    clock("14:30")
    mug = prize(market(client, guests[0]), "Термокружка")["id"]
    start = threading.Barrier(len(guests))
    results = [None] * len(guests)

    def go(i):
        start.wait()
        results[i] = client.post(f"/api/market/{mug}/buy", headers=guests[i])

    threads = [threading.Thread(target=go, args=(i,)) for i in range(len(guests))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    codes = [r.status_code for r in results]
    assert sorted(codes) == [200] * 5 + [409] * 7
    assert all(r.json()["detail"] == "sold_out" for r in results if r.status_code == 409)
    assert prize(market(client, guests[0]), "Термокружка")["left"] == 0
    for g, r in zip(guests, results):
        if r.status_code == 409:
            assert market(client, g)["coins"] == 100
