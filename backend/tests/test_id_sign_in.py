"""054: printed-card IDs a guest names on first entry, signed in by QR or by typing the ID at /r."""
import csv
import io
import re

from sqlalchemy import select

from app.db import SessionLocal
from app.models import ChangeEvent, Guest
from tests.conftest import open_link, staff_headers
from tests.test_rating import names, rating, score

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def make_blank(client, h, count: int) -> list[dict]:
    r = client.post("/api/admin/guests/blank", json={"count": count}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json() == {"made": count}
    r = client.get("/api/admin/guests/blank/export", headers=h)
    assert r.status_code == 200
    assert r.headers["content-disposition"] == 'attachment; filename="blank-ids.csv"'
    return list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig")), delimiter=";"))


def enter(client, typed: str) -> dict:
    return open_link(client, f"http://api.test/b/{typed}?via=r")


def test_three_blank_ids_give_three_printable_rows(client):
    rows = make_blank(client, staff_headers(client, "admin"), 3)
    assert len(rows) == 3
    for row in rows:
        assert re.fullmatch(f"[{ALPHABET}]{{4}}-[{ALPHABET}]{{4}}", row["ID"]), row
        assert row["QR"] == "https://mktb.pro/game?id=" + row["ID"].replace("-", "")
    assert len({row["ID"] for row in rows}) == 3
    with SessionLocal() as db:
        blank = db.scalars(select(Guest)).all()
        assert [(g.first_name, g.last_name, g.consented_at) for g in blank] == [("", "", None)] * 3
        assert db.scalar(select(ChangeEvent.new_value).where(ChangeEvent.field == "_blank")) == "пустых ID: 3"


def test_blank_ids_need_the_admin_and_a_sane_count(client):
    assert client.post("/api/admin/guests/blank", json={"count": 3}).status_code == 401
    assert client.post("/api/admin/guests/blank", json={"count": 3},
                       headers=staff_headers(client, "desk")).status_code == 401
    assert client.get("/api/admin/guests/blank/export").status_code == 401
    h = staff_headers(client, "admin")
    for bad in (0, -1, 2001):
        assert client.post("/api/admin/guests/blank", json={"count": bad}, headers=h).status_code == 422


def test_qr_asks_the_name_once_then_any_phone_keeps_the_score(client):
    card = make_blank(client, staff_headers(client, "admin"), 1)[0]["ID"]
    phone = enter(client, card.replace("-", ""))
    me = client.get("/api/me", headers=phone).json()
    assert (me["first_name"], me["consented"]) == ("", False)
    # Name and consent in one form
    r = client.post("/api/me/name", json={"first_name": " Нигора ", "last_name": "Каримова", "consent": True},
                    headers=phone)
    assert r.status_code == 200, r.text
    assert r.json()["first_name"] == "Нигора" and r.json()["consented"] is True
    assert r.json()["arrival_points"] == 10
    # The same form again (a resent drop) reads as done; another name is refused
    again = client.post("/api/me/name", json={"first_name": "Нигора", "last_name": "Каримова", "consent": True},
                        headers=phone)
    assert again.status_code == 200 and again.json()["arrival_points"] == 10
    assert client.post("/api/me/name", json={"first_name": "Чужой", "last_name": "Гость", "consent": True},
                       headers=phone).status_code == 409
    # Typed on a second phone in lower case, no dash, with spaces: the same guest and points
    second = enter(client, card.lower().replace("-", " "))
    me = client.get("/api/me", headers=second).json()
    assert (me["first_name"], me["consented"], me["arrival_points"]) == ("Нигора", True, 10)
    assert client.get("/api/me", headers=enter(client, card)).json()["first_name"] == "Нигора"


def test_name_form_needs_both_names_and_the_tick(client):
    card = make_blank(client, staff_headers(client, "admin"), 1)[0]["ID"]
    phone = enter(client, card)
    for body in ({"first_name": "А", "last_name": "", "consent": True},
                 {"first_name": "  ", "last_name": "Б", "consent": True},
                 {"first_name": "А", "last_name": "Б", "consent": False}):
        assert client.post("/api/me/name", json=body, headers=phone).status_code == 422
    assert client.post("/api/me/name", json={"first_name": "А", "last_name": "Б", "consent": True}).status_code == 401
    assert client.get("/api/me", headers=phone).json()["first_name"] == ""


def test_a_made_up_id_goes_back_to_r(client):
    make_blank(client, staff_headers(client, "admin"), 1)
    r = client.get("/b/ZZZZ-ZZZZ?via=r", follow_redirects=False)
    assert r.headers["location"] == "http://app.test/r?error=notfound"
    # A badge link without via=r keeps today's page
    assert client.get("/b/zzzzzzzz", follow_redirects=False).headers["location"] == \
        "http://app.test/app/welcome?error=badge"


def test_old_badge_codes_work_at_r(client):
    from tests.test_badge import first_link
    code = first_link(client).rsplit("/", 1)[1]
    assert len(code) == 10
    assert client.get("/api/me", headers=enter(client, code.upper())).json()["first_name"] == "Иван"


def test_a_guest_with_no_name_yet_isnt_ranked(client):
    h = staff_headers(client, "admin")
    cards = [row["ID"] for row in make_blank(client, h, 2)]
    named = enter(client, cards[0])
    client.post("/api/me/name", json={"first_name": "Анна", "last_name": "Ли", "consent": True}, headers=named)
    enter(client, cards[1])
    with SessionLocal() as db:
        by_code = {g.code: g for g in db.scalars(select(Guest))}
    for card, points in zip(cards, (5, 50)):
        score(by_code[card.replace("-", "").lower()], points, 1)
    assert names(rating(client, named)["top"]) == ["Анна Л."]
