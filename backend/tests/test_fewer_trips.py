"""Piece 052: with 500 guests on dev each tap made 24–33 round trips to Neon while holding one of the 30 database slots,
so dev topped out near 70 requests a second while Neon sat idle. A tap now makes at most 12: what the admin sets is
shared for a couple of seconds, a guest's done tasks and submissions are read once, a connection is pinged only after it
sat idle, and the answer is worked out before the commit."""
from contextlib import contextmanager

import pytest
from sqlalchemy import event

from app import db as database, push, shared
from app.db import engine
from tests.test_admin_settings import card, find, save
from tests.test_qr_tasks import ROWS as QR_ROWS, load, qr_codes, row
from tests.test_submissions import ROWS, claim, ids, new_id, send_files
from tests.test_tasks import admin, clock, guest  # noqa: F401 (fixtures)

MOST = 12


@contextmanager
def trips(monkeypatch):
    """Every round trip to the database: statements, BEGIN, COMMIT, ROLLBACK and connection pings."""
    seen: list[str] = []

    def statement(_conn, _cursor, text, *_args):
        seen.append(" ".join(text.split()))

    def counted_ping(dbapi_connection):
        seen.append("PING")
        real_ping(dbapi_connection)

    real_ping = database.ping
    monkeypatch.setattr(database, "ping", counted_ping)
    hooks = [("before_cursor_execute", statement), ("begin", lambda _c: seen.append("BEGIN")),
             ("commit", lambda _c: seen.append("COMMIT")), ("rollback", lambda _c: seen.append("ROLLBACK"))]
    for name, fn in hooks:
        event.listen(engine, name, fn)
    try:
        yield seen
    finally:
        for name, fn in hooks:
            event.remove(engine, name, fn)


@pytest.fixture
def live(monkeypatch):
    """As on dev: the shared copies on, and pushes set up (the feed then asks whether to offer them)."""
    monkeypatch.setattr(shared, "SECONDS", 2.0)
    monkeypatch.setattr(push, "ready", lambda: True)


def test_a_feed_scan_claim_and_photo_each_take_at_most_12_trips(client, admin, guest, clock, live, monkeypatch):
    load(client, admin, ROWS + [row("qr2", 1, "Второй QR", method="QR")])
    clock("09:30")
    task = ids(client, admin)
    codes = qr_codes(client, admin)
    client.get("/api/feed", headers=guest)
    with trips(monkeypatch) as feed:
        assert client.get("/api/feed", headers=guest).status_code == 200
    with trips(monkeypatch) as scan:
        r = client.post("/api/scan", json={"code": codes["qr1"]}, headers=guest)
        assert r.json()["result"] == "awarded"
    claim_id = new_id()
    with trips(monkeypatch) as claimed:
        assert claim(client, guest, task["photo1"], claim_id).json()["result"] == "claimed"
    with trips(monkeypatch) as photo:
        assert send_files(client, guest, claim_id).json()["result"] == "awarded"
    with trips(monkeypatch) as text:
        r = claim(client, guest, task["text1"], new_id(), "Отличный форум")
        assert r.json()["result"] == "awarded"
    counts = {"feed": len(feed), "scan": len(scan), "claim": len(claimed), "photo": len(photo), "text": len(text)}
    assert max(counts.values()) <= MOST, counts


def test_the_admins_rows_are_read_once_for_many_taps(client, admin, guest, clock, live, monkeypatch):
    load(client, admin, ROWS)
    clock("09:30")
    client.get("/api/feed", headers=guest)
    with trips(monkeypatch) as seen:
        for _ in range(3):
            client.get("/api/feed", headers=guest)
    assert [s for s in seen if " FROM stages" in s or " FROM tasks" in s or " FROM settings" in s] == []


def test_an_admin_save_reaches_the_next_tap_at_once(client, admin, guest, clock, live):
    load(client, admin, QR_ROWS)
    clock("09:30")
    assert card(client, guest, "Сфотографировать небо")["points"] == 10
    r = save(client, admin, "tasks", find(client, admin, "tasks", "code", "plain"), points=25)
    assert r.status_code == 200, r.text
    assert card(client, guest, "Сфотографировать небо")["points"] == 25


def test_a_connection_is_pinged_only_after_it_sat_idle(client, admin, guest, monkeypatch):
    with trips(monkeypatch) as busy:
        client.get("/api/feed", headers=guest)
    assert "PING" not in busy
    monkeypatch.setattr(database, "IDLE_PING_SECONDS", 0.0)
    with trips(monkeypatch) as idle:
        assert client.get("/api/feed", headers=guest).status_code == 200
    assert idle[0] == "PING"
