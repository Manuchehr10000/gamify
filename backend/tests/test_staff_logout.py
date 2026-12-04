"""Piece 032 (log out on staff and admin pages): «Выйти» ends this device's staff session on the server."""
import json
from pathlib import Path

from tests.conftest import moderator_headers, staff_headers
from tests.test_tasks import admin, guest  # noqa: F401 (fixtures)

RU = json.loads((Path(__file__).parents[2] / "frontend" / "src" / "locales" / "ru.json").read_text("utf-8"))


def test_logging_out_of_admin_ends_the_session_for_every_admin_page(client):
    headers = staff_headers(client, "admin")
    assert client.get("/api/admin/live", headers=headers).status_code == 200
    assert client.post("/api/staff/logout", headers=headers).status_code == 200
    # Another tab on that session gets the login card on its next request
    assert client.get("/api/admin/live", headers=headers).status_code == 401
    assert client.get("/api/admin/stages", headers=headers).status_code == 401


def test_desk_stand_and_moderator_sessions_end_too(client):
    for headers, probe in (
        (staff_headers(client, "desk"), "/api/desk/guests?q=Ив"),
        (moderator_headers(client), "/api/moderation/queue"),
    ):
        assert client.get(probe, headers=headers).status_code == 200
        assert client.post("/api/staff/logout", headers=headers).status_code == 200
        assert client.get(probe, headers=headers).status_code == 401
    stand = staff_headers(client, "stand")
    assert client.post("/api/staff/logout", headers=stand).status_code == 200


def test_logging_out_ends_only_this_devices_session(client):
    laptop, phone = staff_headers(client, "admin"), staff_headers(client, "admin")
    client.post("/api/staff/logout", headers=laptop)
    assert client.get("/api/admin/live", headers=phone).status_code == 200


def test_logging_out_again_or_with_no_token_is_still_ok(client):
    headers = staff_headers(client, "admin")
    assert client.post("/api/staff/logout", headers=headers).status_code == 200
    assert client.post("/api/staff/logout", headers=headers).status_code == 200
    assert client.post("/api/staff/logout").status_code == 200


def test_a_guest_token_is_left_alone(client, guest):  # noqa: F811
    assert client.post("/api/staff/logout", headers=guest).status_code == 200
    assert client.get("/api/me", headers=guest).status_code == 200


def test_the_button_says_vyiti():
    assert RU["staff"]["logout"] == "Выйти"
    assert RU["staff"]["adminTitle"] == "Администратор"
