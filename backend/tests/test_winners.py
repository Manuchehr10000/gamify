"""Piece 055: winners. A guest who does every task (every task switched on except market tasks) holds the next free
place of the first three, in order of their last send, once every send is approved; a rejection drops them back into
the points race, and the points ranking fills the places after them. When the last stage ends, nothing is sent any
more: «Игра окончена». The task upload warns about a task with a limit."""
from sqlalchemy import select

from app import ledger
from app.db import SessionLocal
from app.models import Guest
from tests.conftest import moderator_headers
from tests.test_admin_settings import preview
from tests.test_feed_rotation import task as limited_task
from tests.test_feed_rotation import xlsx as limit_xlsx
from tests.test_market import make_guest
from tests.test_moderation import decide
from tests.test_qr_tasks import load, qr_codes, row, scan
from tests.test_quiz import load as load_quiz
from tests.test_quiz import qr as quiz_qr
from tests.test_quiz import questions, quiz, start
from tests.test_rating import freeze, hall, rating
from tests.test_submissions import claim, ids, new_id, send_photo, send_text, submissions
from tests.test_tasks import admin, clock, guest  # noqa: F401 (fixtures)

ROWS = [
    row("qr1", 1, "QR у стенда", method="QR"),
    row("text1", 1, "Напишите отзыв", points=10, method="Текст"),
    row("photo1", 1, "Селфи у входа", method="Фото"),
    row("buy1", 1, "Обменять монеты в маркете", method="Маркет"),
]


def rich(reg: str, name: str, client, points: int) -> dict:
    """A guest far ahead on points who has done no task."""
    h = make_guest(client, reg, name)
    with SessionLocal() as db:
        g = db.scalar(select(Guest).where(Guest.reg_id == reg))
        ledger.write(db, g.id, f"test_points:{reg}", "bonus", points, 0)
        db.commit()
    return h


def do_all(client, admin, h) -> list[dict]:
    """Every counted task, in order; the answers of the three sends."""
    t = ids(client, admin)
    return [scan(client, h, qr_codes(client, admin)["qr1"]).json(),
            send_text(client, h, t["text1"], "Отлично").json(),
            send_photo(client, h, t["photo1"]).json()]


def approve_all(client) -> None:
    mod = moderator_headers(client)
    for s in submissions():
        if s.status == "":
            assert decide(client, mod, s.id, "accept").status_code == 200


def top(client, h) -> list[tuple[str, int, bool]]:
    return [(p["name"], p["place"], p["finished"]) for p in rating(client, h)["top"]]


def test_profile_counts_every_task_but_market_ones(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    p = client.get("/api/profile", headers=guest).json()
    assert (p["tasks_done"], p["tasks_total"]) == (0, 3)
    scan(client, guest, qr_codes(client, admin)["qr1"])
    p = client.get("/api/profile", headers=guest).json()
    assert (p["tasks_done"], p["tasks_total"]) == (1, 3)


def test_the_last_send_says_finished_and_approval_locks_first_place(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    rich("R-2", "Пётр", client, 500)
    sent = do_all(client, admin, guest)
    assert [s["finished"] for s in sent] == [False, False, True]
    # Sent, but not approved yet: still the points race
    assert top(client, guest)[0] == ("Пётр", 1, False)
    approve_all(client)
    # Fewer points than Пётр, and still first
    assert top(client, guest)[:2] == [("Иван", 1, True), ("Пётр", 2, False)]
    assert [(p["name"], p["finished"]) for p in hall(client)["top"][:2]] == [("Иван", True), ("Пётр", False)]


def test_a_rejection_drops_the_guest_back_into_the_points_race(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    rich("R-2", "Пётр", client, 500)
    do_all(client, admin, guest)
    photo = max(s.id for s in submissions())
    assert decide(client, moderator_headers(client), photo, "retake").status_code == 200
    approve_all(client)
    assert top(client, guest)[:2] == [("Пётр", 1, False), ("Иван", 2, False)]
    p = client.get("/api/profile", headers=guest).json()
    assert (p["tasks_done"], p["tasks_total"]) == (2, 3)
    # Sent again and approved: first again
    assert send_photo(client, guest, ids(client, admin)["photo1"]).json()["finished"] is True
    approve_all(client)
    assert top(client, guest)[0] == ("Иван", 1, True)


def test_a_penalty_also_drops_the_guest_back(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    rich("R-2", "Пётр", client, 500)
    do_all(client, admin, guest)
    mod = moderator_headers(client)
    first, *rest = sorted(submissions(), key=lambda s: s.id)
    assert decide(client, mod, first.id, "penalty").status_code == 200
    for s in rest:
        decide(client, mod, s.id, "accept")
    assert top(client, guest)[0] == ("Пётр", 1, False)


def test_the_earlier_finisher_is_first_and_points_fill_the_places_after(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    rich("R-3", "Пётр", client, 500)
    second = make_guest(client, "R-2", "Анна")
    do_all(client, admin, guest)
    do_all(client, admin, second)
    approve_all(client)
    assert top(client, guest)[:3] == [("Иван", 1, True), ("Анна", 2, True), ("Пётр", 3, False)]


def test_only_three_places_are_locked(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    others = [make_guest(client, f"R-{n}", name) for n, name in ((2, "Анна"), (3, "Борис"), (4, "Вера"))]
    do_all(client, admin, guest)
    for h in others:
        do_all(client, admin, h)
    approve_all(client)
    assert [f for _, _, f in top(client, guest)[:4]] == [True, True, True, False]


def test_the_freeze_keeps_the_locked_places(client, admin, guest, clock):
    load(client, admin, ROWS)
    clock("09:30")
    rich("R-2", "Пётр", client, 500)
    do_all(client, admin, guest)
    approve_all(client)
    r = freeze(client, admin)
    assert r.status_code == 200
    assert [p["first_name"] for p in r.json()["top"][:2]] == ["Иван", "Пётр"]
    assert top(client, guest)[:2] == [("Иван", 1, True), ("Пётр", 2, False)]


def test_after_the_last_stage_the_game_is_over(client, admin, guest, clock):
    load(client, admin, ROWS)
    t = ids(client, admin)
    clock("18:30")
    assert scan(client, guest, qr_codes(client, admin)["qr1"]).json()["result"] == "game_over"
    assert claim(client, guest, t["text1"], new_id(), "Поздно").json()["result"] == "game_over"



def test_a_quiz_counts_once_finished_whatever_the_score_and_closes_at_game_over(client, admin, guest, clock):
    load_quiz(client, admin, [quiz("q1", "Квиз"), quiz_qr("qr1", "QR")], questions("q1", 2, correct=1))
    t = ids(client, admin)
    clock("09:30")
    scan(client, guest, qr_codes(client, admin)["qr1"])
    assert start(client, guest, t["q1"]).status_code == 200
    # Both answers wrong, then finished: it still counts, and it was the last task
    for n in (1, 2):
        client.post(f"/api/quiz/{t['q1']}/answer", json={"question": n, "option": 2}, headers=guest)
    r = client.post(f"/api/quiz/{t['q1']}/finish", headers=guest).json()
    assert (r["result"]["correct"], r["result"]["finished"]) == (0, True)
    assert top(client, guest)[0] == ("Иван", 1, True)
    clock("18:30")
    other = make_guest(client, "R-2", "Анна")
    r = start(client, other, t["q1"])
    assert (r.status_code, r.json()["detail"]) == (409, "game_over")


def test_the_upload_warns_about_a_task_with_a_limit(client, admin):
    body = preview(client, admin, limit_xlsx([limited_task("qr1", "QR", limit=5), limited_task("qr2", "QR 2")]))
    assert body["limited"] == ["qr1"]
    body = preview(client, admin, limit_xlsx([limited_task("qr1", "QR"), limited_task("qr2", "QR 2")]))
    assert body["limited"] == []
