from sqlalchemy import text

from app import settings
from app.db import SessionLocal
from tests.conftest import client  # noqa: F401
from tests.test_market import buy, load, make_guest, market, stand  # noqa: F401
from tests.test_tasks import admin, clock  # noqa: F401


def test_buy_is_refused_when_coins_and_market_is_off(client, admin, clock):
    load(client, admin)
    with SessionLocal() as db:
        db.execute(text("UPDATE settings SET value = 0 WHERE key = 'coins_market'"))
        db.commit()
    settings.forget_version()
    guest = make_guest(client, "R-1", "Иван", coins=100)
    clock("14:30")
    m = market(client, guest)
    before = client.get("/api/profile", headers=guest).json()
    r = buy(client, guest, m, "Термокружка")
    assert r.status_code in (403, 404, 409), r.text
    after = client.get("/api/profile", headers=guest).json()
    assert after["points"] == before["points"]
