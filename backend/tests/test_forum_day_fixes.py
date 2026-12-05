"""The six breaks the forum-day simulation found (046): a burst of guests, a re-uploaded file after a stage started by
hand, a double click on the next stage, huge ids, a NUL character in a text, and % or _ at the desk."""
import asyncio
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import uvicorn
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Submission
from tests.conftest import staff_headers
from tests.test_claims import setup
from tests.test_guest_list import LIST
from tests.test_guest_list import upload as upload_guests
from tests.test_market import MARKET_STAGES, load, make_guest, market, market_file
from tests.test_submissions import claim, new_id
from tests.test_tasks import admin, clock, guest  # noqa: F401 (fixtures)


# A burst of guests at once

def test_a_burst_of_feed_loads_all_answer_quickly(client):
    guests = [make_guest(client, f"R-{i}", f"Гость {i}") for i in range(10)]
    # A real server: the stall came from its thread pool and the database pool waiting on each other
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="warning", lifespan="off"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    try:
        # More at once than the pool has connections and the server has threads
        n = 120
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=25,
                          limits=httpx.Limits(max_connections=n)) as http:
            def one(i: int) -> int | str:
                try:
                    return http.get("/api/feed", headers=guests[i % 10]).status_code
                except httpx.HTTPError as e:
                    return type(e).__name__
            t0 = time.monotonic()
            with ThreadPoolExecutor(n) as pool:
                codes = list(pool.map(one, range(n)))
        assert codes == [200] * n
        assert time.monotonic() - t0 < 10
    finally:
        server.should_exit = True
        thread.join()


# A re-uploaded file keeps the times of stages already on or over

def test_reuploading_the_file_after_starting_the_market_by_hand_keeps_it_open(client, admin, clock):  # noqa: F811
    load(client, admin)
    clock("11:00")
    guest = make_guest(client, "R-1", "Иван", coins=100)
    assert client.post("/api/admin/stages/advance?confirm=true&from_stage=2", headers=admin).json()["current"] == 3
    assert market(client, guest)["open"] is True
    # The same file again: the preview says the stages on and over keep their times
    files = {"file": ("tasks.xlsx", market_file(), "application/octet-stream")}
    preview = client.post("/api/admin/tasks/import/preview", files=files, headers=admin).json()
    assert preview["kept"] == [{"number": 2, "state": "over"}, {"number": 3, "state": "running"}]
    body = load(client, admin)
    assert body["stages_changed"] == 0
    assert client.get("/api/admin/stages", headers=admin).json()["current"] == 3
    assert market(client, guest)["open"] is True


def test_a_stage_not_started_yet_still_takes_the_files_times(client, admin, clock):  # noqa: F811
    load(client, admin)
    clock("11:00")
    later = [r[:2] + ["13.12.2026 16:45", "13.12.2026 18:00"] + r[4:] if r[0] == 4 else r for r in MARKET_STAGES]
    body = load(client, admin, stages=later)
    assert (body["stages_changed"], body["kept"]) == (1, [])
    stages = client.get("/api/admin/stages", headers=admin).json()["stages"]
    assert stages[3]["starts_at"] == "2026-12-13T16:45:00+05:00"


def test_the_preview_names_a_running_stage_in_words(client):
    from tests.test_console_admin import RU
    assert RU["tasksAdmin"]["preview"]["kept"]["running"] == "Этап {{number}} уже идёт — время не меняется"
    from tests.test_console_admin import PAGES
    # The yes names the stage the question was about
    assert "advance?confirm=true&from_stage=${movingFrom}" in PAGES["AdminTasks"]


# One yes moves the game one stage

def test_two_confirmed_clicks_at_once_move_one_stage(client, admin, clock):  # noqa: F811
    load(client, admin)
    clock("11:00")
    url = "/api/admin/stages/advance?confirm=true&from_stage=2"
    with ThreadPoolExecutor(2) as pool:
        replies = list(pool.map(lambda _: client.post(url, headers=admin), range(2)))
    assert sorted(r.status_code for r in replies) == [200, 409]
    refused = next(r for r in replies if r.status_code == 409).json()["detail"]
    assert refused == {"code": "stage_moved", "current": 3}
    assert client.get("/api/admin/stages", headers=admin).json()["current"] == 3


def test_a_yes_without_the_stage_it_moves_from_changes_nothing(client, admin, clock):  # noqa: F811
    load(client, admin)
    clock("11:00")
    r = client.post("/api/admin/stages/advance?confirm=true", headers=admin)
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "stage_moved")
    assert client.get("/api/admin/stages", headers=admin).json()["current"] == 2


# Huge ids are «not found»

def test_ids_past_postgres_integer_are_not_found(client, admin, guest):  # noqa: F811
    huge = 99999999999
    for method, path in [("get", f"/api/tasks/{huge}"), ("post", f"/api/quiz/{huge}/start"),
                         ("post", f"/api/market/{huge}/buy"), ("delete", f"/api/submissions/{huge}/photo"),
                         ("get", f"/api/tasks/-{huge}")]:
        r = getattr(client, method)(path, headers=guest)
        assert r.status_code == 404, (path, r.status_code, r.text)
    # Other digit characters and very long numbers are refused, never a server error
    for odd in ("%C2%B2", "9" * 5000, "0" * 20 + "7"):
        assert client.get(f"/api/tasks/{odd}", headers=guest).status_code in (404, 422), odd
    # The connection stays usable afterwards
    assert client.get("/api/feed", headers=guest).status_code == 200


# A NUL character in a text answer

def test_a_nul_character_in_a_text_answer_is_dropped(client, admin, guest, clock):  # noqa: F811
    ids = setup(client, admin, clock)
    r = claim(client, guest, ids["text1"], new_id(), text="Отличный\x00 форум")
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "awarded"
    with SessionLocal() as db:
        assert db.scalar(select(Submission.text)) == "Отличный форум"


def test_a_text_answer_of_only_nul_characters_is_refused_as_empty(client, admin, guest, clock):  # noqa: F811
    ids = setup(client, admin, clock)
    r = claim(client, guest, ids["text1"], new_id(), text="\x00\x00")
    assert (r.status_code, r.json()["detail"]) == (400, "text_required")


# % and _ at the desk

def test_desk_search_reads_percent_and_underscore_as_typed(client):
    upload_guests(client, staff_headers(client, "admin"), LIST)
    desk = staff_headers(client, "desk")
    for q in ("%%", "___", "%_"):
        assert client.get("/api/desk/guests", params={"q": q}, headers=desk).json() == [], q
    assert [g["first_name"] for g in client.get("/api/desk/guests", params={"q": "анна"}, headers=desk).json()] \
        == ["Анна"]


# At most 5 staff logins at once from one device or IP

def test_more_than_five_staff_logins_at_once_from_one_place_are_refused_at_once(client):
    flood = {"CF-Connecting-IP": "203.0.113.7"}
    with ThreadPoolExecutor(12) as pool:
        codes = list(pool.map(lambda i: client.post("/api/moderator/login", json={"secret": f"bad{i}"},
                                                     headers=flood).status_code, range(12)))
    assert set(codes) == {401, 429} and codes.count(401) >= 5
    assert client.post("/api/moderator/login", json={"secret": "bad"}, headers=flood).json()["detail"] == \
        "wrong_secret"  # the cap counts logins under way, not past ones: no lockout
    # Another place logs in as usual
    r = client.post("/api/staff/login", json={"role": "admin", "secret": "admin-pass"},
                    headers={"CF-Connecting-IP": "198.51.100.2"})
    assert r.status_code == 200


def test_the_login_screen_says_too_many_tries(client):
    from tests.test_console_admin import RU
    assert RU["staff"]["tooMany"].startswith("Слишком много попыток")


# A staff phone that logged in before skips the waiting line

def test_a_known_phone_logs_in_during_a_wrong_password_flood_from_many_addresses(client):
    device = client.post("/api/staff/login", json={"role": "admin", "secret": "admin-pass"}).json()["device"]

    async def post(c, secret, n, key=""):
        return await c.post("/api/staff/login", json={"role": "admin", "secret": secret, "device": key},
                            headers={"CF-Connecting-IP": f"2001:db8::{n}"})

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://api.test") as c:
            flood = [asyncio.create_task(post(c, f"bad{i}", i)) for i in range(200)]
            await asyncio.sleep(0.3)
            t0 = time.monotonic()
            r = await post(c, "admin-pass", 9999, device)
            took = time.monotonic() - t0
            await asyncio.gather(*flood)
            return r, took

    r, took = asyncio.run(run())
    assert r.status_code == 200 and r.json()["device"] == device
    assert took < 2


def test_a_device_key_never_signs_anyone_in(client):
    device = client.post("/api/staff/login", json={"role": "admin", "secret": "admin-pass"}).json()["device"]
    assert client.get("/api/admin/stages", headers={"Authorization": f"Bearer {device}"}).status_code == 401
    # Nor does it stand in for the secret
    r = client.post("/api/staff/login", json={"role": "admin", "secret": "wrong", "device": device})
    assert r.status_code == 401


def test_another_moderator_on_a_shared_tablet_logs_in_as_themself(client):
    device = client.post("/api/moderator/login", json={"secret": "1111"}).json()["device"]
    r = client.post("/api/moderator/login", json={"secret": "2222", "device": device}).json()
    assert r["name"] == "Модератор 2"
    # A made-up key is just a phone not known yet
    assert client.post("/api/moderator/login", json={"secret": "1111", "device": "x" * 40}).status_code == 200


def test_the_login_card_keeps_the_device_key_through_logout(client):
    from tests.test_console_admin import FRONTEND
    login = (FRONTEND / "components" / "StaffLogin.tsx").read_text("utf-8")
    assert "localStorage.setItem(`${role}_device`, answer.device)" in login
