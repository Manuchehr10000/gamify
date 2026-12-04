import pytest
from sqlalchemy import event

from app.db import engine


def test_health_answers_ok_with_no_login(client):
    r = client.get("/api/health")
    assert (r.status_code, r.json()) == (200, {"ok": True})


def test_health_answers_ok_when_the_database_is_unreachable(client):
    def unreachable(*_args, **_kwargs):
        raise ConnectionError("database unreachable")

    # Any query fails while the route answers
    event.listen(engine, "before_cursor_execute", unreachable)
    try:
        r = client.get("/api/health")
        # A route that reads the database does fail meanwhile
        with pytest.raises(ConnectionError):
            client.get("/api/version")
    finally:
        event.remove(engine, "before_cursor_execute", unreachable)
    assert (r.status_code, r.json()) == (200, {"ok": True})
