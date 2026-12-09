"""Piece 053: TAG hides the coin system and keeps points only, and drops the moderator's bonus and penalty. One admin
switch, «Coins and market», off by default: off, the guest's app shows points only, market tasks leave the feed, the
hall never counts down to the market, the «market is open» push is never sent, and the server refuses the bonus and the
penalty. Turning it on brings all of it back."""
import pytest
from sqlalchemy import delete, select, text

from app import push, settings
from app.db import SessionLocal
from app.models import PushMessage, Setting
from tests.conftest import moderator_headers
from tests.test_hall_screen import day
from tests.test_market import buy, make_guest, market
from tests.test_market import load as load_market
from tests.test_moderation import decide, queue, setup
from tests.test_qr_tasks import ROWS, load, row
from tests.test_rating import hall
from tests.test_submissions import send_photo
from tests.test_tasks import admin, clock, guest  # noqa: F401 (fixtures)

MARKET_ROWS = ROWS + [row("buy1", 1, "Обменять монеты в маркете", method="Маркет")]


def switch(value: int) -> None:
    with SessionLocal() as db:
        db.execute(text("UPDATE settings SET value = :v WHERE key = 'coins_market'"), {"v": value})
        db.commit()


@pytest.fixture
def off():
    """As the app starts: «Coins and market» off."""
    switch(0)


def feed(client, guest) -> dict:
    r = client.get("/api/feed", headers=guest)
    assert r.status_code == 200, r.text
    return r.json()


def test_the_switch_starts_off():
    with SessionLocal() as db:
        db.execute(delete(Setting).where(Setting.key == "coins_market"))
        db.commit()
        settings.ensure(db)
        assert db.scalar(select(Setting.value).where(Setting.key == "coins_market")) == 0
        assert not settings.coins_market(db)


def test_off_the_feed_and_profile_say_so_and_market_tasks_leave_the_feed(client, admin, guest, clock, off):
    load(client, admin, MARKET_ROWS)
    clock("09:30")
    f = feed(client, guest)
    assert f["coins_market"] is False
    assert "Обменять монеты в маркете" not in [t["text"] for t in f["tasks"]]
    assert client.get("/api/profile", headers=guest).json()["coins_market"] is False


def test_on_the_market_task_is_back(client, admin, guest, clock):
    load(client, admin, MARKET_ROWS)
    clock("09:30")
    f = feed(client, guest)
    assert f["coins_market"] is True
    assert "Обменять монеты в маркете" in [t["text"] for t in f["tasks"]]


def test_off_the_hall_never_counts_down_to_the_market(client, clock, off):
    day(market=3)
    clock("12:00")
    # Stage 3 starts at 14:00 and opens the market; with coins off the countdown is the stage's
    assert hall(client)["next"]["kind"] == "stage"


def test_off_no_market_push_is_planned(off):
    day(market=3)
    with SessionLocal() as db:
        push.regenerate(db)
        db.commit()
        kinds = set(db.scalars(select(PushMessage.kind)))
    assert "market" not in kinds and "stage" in kinds


def test_off_moderators_may_only_accept_or_reject(client, admin, guest, clock, off):
    t = setup(client, admin, clock)
    for code in ("photo35", "photo1"):
        send_photo(client, guest, t[code])
    mod = moderator_headers(client)
    q = queue(client, mod)
    assert q["coins_market"] is False
    first, second = (i["id"] for i in q["items"])
    for action in ("bonus", "penalty"):
        r = decide(client, mod, first, action)
        assert (r.status_code, r.json()["detail"]) == (400, "decision_off")
    assert decide(client, mod, first, "accept").json()["result"] == "decided"
    assert decide(client, mod, second, "retake").json()["result"] == "decided"


def test_the_admin_turns_it_on_and_the_bonus_works_again(client, admin, guest, clock, off):
    t = setup(client, admin, clock)
    send_photo(client, guest, t["photo35"])
    mod = moderator_headers(client)
    sid = queue(client, mod)["items"][0]["id"]
    assert decide(client, mod, sid, "bonus").status_code == 400
    rows = {s["key"]: s for s in client.get("/api/admin/settings", headers=admin).json()}
    r = client.put("/api/admin/settings/coins_market", json={"value": 1, "version": rows["coins_market"]["version"]},
                   headers=admin)
    assert r.status_code == 200, r.text
    assert queue(client, mod)["coins_market"] is True
    assert decide(client, mod, sid, "bonus").json()["result"] == "decided"
    assert feed(client, guest)["coins_market"] is True


def test_off_a_buy_sent_straight_to_the_api_is_refused(client, admin, clock, off):
    load_market(client, admin)
    guest = make_guest(client, "R-1", "Иван", coins=100)
    clock("14:30")
    before = client.get("/api/profile", headers=guest).json()
    r = buy(client, guest, market(client, guest), "Термокружка")
    assert (r.status_code, r.json()["detail"]) == (409, "market_off")
    after = client.get("/api/profile", headers=guest).json()
    assert (after["points"], after["coins"]) == (before["points"], before["coins"])
