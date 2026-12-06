"""Piece 048: under 100 guests the polls queued for database slots. The version and the hall answer are shared for a
couple of seconds, and settling quizzes locks only an attempt whose time is up."""
from contextlib import contextmanager

from sqlalchemy import event

from app.db import engine
from app.routers import rating as hall_route
from tests.test_quiz import at, card, load, questions, quiz, start  # noqa: F401 (fixtures)
from tests.test_tasks import admin, clock, guest  # noqa: F401 (fixtures)


@contextmanager
def statements():
    seen: list[str] = []

    def keep(_conn, _cursor, statement, *_args):
        seen.append(statement)

    event.listen(engine, "before_cursor_execute", keep)
    try:
        yield seen
    finally:
        event.remove(engine, "before_cursor_execute", keep)


def test_version_polls_share_one_read_and_a_save_shows_at_once(client, admin):
    first = client.get("/api/version").json()["version"]
    with statements() as seen:
        for _ in range(5):
            assert client.get("/api/version").json()["version"] == first
    assert seen == []
    s = next(s for s in client.get("/api/admin/settings", headers=admin).json() if s["key"] == "hall_top")
    r = client.put("/api/admin/settings/hall_top", json={"value": 12, "version": s["version"]}, headers=admin)
    assert r.status_code == 200, r.text
    assert client.get("/api/version").json()["version"] > first


def test_hall_screens_share_one_answer(client, monkeypatch):
    monkeypatch.setattr(hall_route, "HALL_SECONDS", 2.0)
    client.get("/api/hall")
    with statements() as seen:
        for _ in range(5):
            assert client.get("/api/hall").status_code == 200
    assert seen == []


def test_a_rating_poll_locks_no_quiz_still_running(client, admin, guest, at):
    load(client, admin, [quiz(f"B{i}", f"Блиц {i}", timer=60) for i in range(1, 4)],
         [q for i in range(1, 4) for q in questions(f"B{i}", 3)])
    at("09:30:00")
    for i in range(1, 4):
        start(client, guest, card(client, guest, f"Блиц {i}")["id"])
    with statements() as seen:
        assert client.get("/api/rating", headers=guest).status_code == 200
    assert [s for s in seen if "FOR UPDATE" in s] == []
