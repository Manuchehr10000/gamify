"""Piece 033 (oldest-wait warning and unique participants): N, the setting that turns «Самая старая ждёт» amber, comes
with the oldest wait on /admin/live and /moderate; the page colours it at N minutes or more. The column counts
different guests, as the partner table does."""
import json
from pathlib import Path

from tests.conftest import moderator_headers
from tests.test_live import live, recent, setup
from tests.test_market import make_guest
from tests.test_moderation import queue
from tests.test_submissions import send_photo
from tests.test_tasks import admin, clock  # noqa: F401 (fixtures)

RU = json.loads((Path(__file__).parents[2] / "frontend" / "src" / "locales" / "ru.json").read_text("utf-8"))


def setting(client, admin):  # noqa: F811
    return next(s for s in client.get("/api/admin/settings", headers=admin).json()
                if s["key"] == "moderation_warn_minutes")


def warned(page: dict) -> bool:
    """What the page decides: amber once the oldest wait reaches N minutes, compared in seconds."""
    return page["oldest_seconds"] is not None and page["oldest_seconds"] >= page["warn_minutes"] * 60


def test_n_is_a_setting_from_1_to_120_default_10_from_now_on(client, admin):  # noqa: F811
    s = setting(client, admin)
    assert (s["value"], s["min"], s["max"], s["effect"]) == (10, 1, 120, "now")
    r = client.put("/api/admin/settings/moderation_warn_minutes", json={"value": 121, "version": s["version"]},
                   headers=admin)
    assert r.status_code == 400
    assert RU["settingsAdmin"]["fields"]["settings"]["moderation_warn_minutes"] == \
        "Модерация: предупреждать, когда самая старая ждёт N мин и дольше"
    assert RU["live"]["long"] == "Долго"


def test_eleven_minutes_is_amber_nine_is_plain_ten_exactly_is_amber(client, admin, clock):  # noqa: F811
    t = setup(client, admin, clock)
    send_photo(client, make_guest(client, "R-1", "Иван"), t["selfie"])
    mod = moderator_headers(client)
    for minutes, amber in ((11, True), (9, False), (10, True)):
        recent(minutes)
        for page in (live(client, admin), queue(client, mod)):
            assert page["warn_minutes"] == 10
            assert warned(page) is amber, (minutes, page["oldest_seconds"])


def test_setting_n_to_3_makes_a_four_minute_wait_amber_and_logs_it(client, admin, clock):  # noqa: F811
    t = setup(client, admin, clock)
    send_photo(client, make_guest(client, "R-1", "Иван"), t["selfie"])
    recent(4)
    assert not warned(live(client, admin))
    s = setting(client, admin)
    r = client.put("/api/admin/settings/moderation_warn_minutes", json={"value": 3, "version": s["version"]},
                   headers=admin)
    assert r.status_code == 200, r.text
    assert warned(live(client, admin)) and warned(queue(client, moderator_headers(client)))
    log = client.get("/api/admin/log", headers=admin).json()
    assert any("moderation_warn_minutes" in json.dumps(e, ensure_ascii=False) and "10" in json.dumps(e)
               and "3" in json.dumps(e) for e in (log if isinstance(log, list) else log.get("items", [])))


def test_two_guests_three_photo_tasks_count_three_completions_two_guests(client, admin, clock):  # noqa: F811
    t = setup(client, admin, clock)
    ivan, anna = make_guest(client, "R-1", "Иван"), make_guest(client, "R-2", "Анна")
    send_photo(client, ivan, t["selfie"])
    send_photo(client, ivan, t["cola"])
    send_photo(client, anna, t["selfie"])
    page = live(client, admin)
    assert page["by_type"] == [{"name": "selfie", "completions": 3, "guests": 2}]
    assert page["by_stage"][0]["guests"] == 2
