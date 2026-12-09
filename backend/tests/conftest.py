import os

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://localhost/gamify_test")
os.environ["PUBLIC_BASE_URL"] = "http://api.test"
os.environ["FRONTEND_URL"] = "http://app.test"
os.environ["DESK_PIN"] = "1234"
os.environ["ADMIN_PASSWORD"] = "admin-pass"
os.environ["STAND_PIN"] = "5678"
os.environ["MODERATORS"] = "Модератор 1:1111;Модератор 2:2222;Модератор 3:3333"
os.environ["JOBS_SECRET"] = "jobs-secret"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import insert, text  # noqa: E402

from app import accounts, settings, shared  # noqa: E402
from app.db import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import badge as badge_route  # noqa: E402
from app.routers import rating as hall_route  # noqa: E402
from app.models import Badge  # noqa: E402

BADGES = Badge.__table__
# As the migration inserts them
TAG_BADGES = [
    {"code": "photo_hunter", "name": "Фотоохотник", "rule": "tasks", "count": 5, "kinds": "Фото, Фото+текст",
     "any_partner": False, "position": 0},
    {"code": "networker", "name": "Нетворкер", "rule": "all_of_type", "count": None, "kinds": "Нетворкинг",
     "any_partner": False, "position": 1},
    {"code": "erudite", "name": "Эрудит", "rule": "quiz_streak", "count": 5, "kinds": "", "any_partner": False,
     "position": 2},
    {"code": "brand_friend", "name": "Друг бренда", "rule": "tasks", "count": 3, "kinds": "", "any_partner": True,
     "position": 3},
    {"code": "forum_spirit", "name": "Дух форума", "rule": "bonuses", "count": 1, "kinds": "Крейзи",
     "any_partner": False, "position": 4},
]


@pytest.fixture(scope="session", autouse=True)
def schema():
    command.upgrade(Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini")), "head")
    # What the app's start does (TestClient without `with` skips it)
    with SessionLocal() as db:
        accounts.seed_if_empty(db)
        SECRETS.update(db.execute(text("SELECT name, secret_hash FROM staff")).all())


# The seeded accounts' hashes, put back after a test that resets a PIN
SECRETS: dict[str, str] = {}
# The staff accounts the app's start seeds from the values above; tests that add or switch off accounts are undone
SEEDED = ("Администратор", "Стойка регистрации", "Стенды партнёров", "Модератор 1", "Модератор 2", "Модератор 3")


@pytest.fixture(autouse=True)
def clean():
    with engine.begin() as c:
        # staff stays: the app's start seeded it once from the values above
        c.execute(text("TRUNCATE guests, sessions, score_events, tasks, stages, prizes, partners, redemptions, submissions, claims, feed_rotations, questions, quiz_attempts, levels, badge_awards, badges, job_runs, change_events, settings, hall_state, logo_shows, push_subscriptions, push_messages RESTART IDENTITY CASCADE"))
        c.execute(text("DELETE FROM staff WHERE name <> ALL(:names)"), {"names": list(SEEDED)})
        c.execute(text("UPDATE staff SET active = true"))
        for name, secret_hash in SECRETS.items():
            c.execute(text("UPDATE staff SET secret_hash = :h WHERE name = :n"), {"h": secret_hash, "n": name})
        # The levels the migration starts with: TAG's five
        c.execute(text("INSERT INTO levels (name, min_points) VALUES ('Новичок форума', 0), ('Участник', 50), "
                       "('Актив', 150), ('Эксперт форума', 300), ('Легенда MF', 500)"))
        # The badges the migration starts with: TAG's five
        c.execute(insert(BADGES), TAG_BADGES)
    # The settings' defaults, as the app's start fills them
    with SessionLocal() as db:
        settings.ensure(db)
        # The tests written before piece 053 cover coins, the market, the bonus and the penalty: they run with
        # «Coins and market» on; test_points_only turns it off as the app starts
        db.execute(text("UPDATE settings SET value = 1 WHERE key = 'coins_market'"))
        db.commit()
    # Shared answers from the last test belong to a database it truncated. The hall is built fresh on every poll here,
    # so a test sees its own change at once; test_shared_answers holds it for its seconds
    settings.forget_version()
    hall_route.forget_hall()
    hall_route.HALL_SECONDS = 0
    # What the admin sets is read fresh in each request here, so a test's direct change shows at once;
    # test_fewer_trips shares it as the app does
    shared.forget()
    shared.SECONDS = 0
    # Wrong ID guesses from the last test don't count against this one
    badge_route._misses.clear()


@pytest.fixture
def client():
    return TestClient(app)


def staff_headers(client: TestClient, role: str) -> dict:
    secret = {"desk": "1234", "admin": "admin-pass", "stand": "5678"}[role]
    token = client.post("/api/staff/login", json={"role": role, "secret": secret}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def open_link(client: TestClient, link: str) -> dict:
    """Open a badge link like a phone would; returns the guest's auth header."""
    r = client.get(link.replace("http://api.test", ""), follow_redirects=False)
    assert r.status_code == 302
    location = r.headers["location"]
    assert location.startswith("http://app.test/app/welcome#token=")
    return {"Authorization": f"Bearer {location.split('#token=')[1]}"}


def moderator_headers(client: TestClient, pin: str = "1111") -> dict:
    token = client.post("/api/moderator/login", json={"secret": pin}).json()["token"]
    return {"Authorization": f"Bearer {token}"}
