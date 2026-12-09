"""Piece 036: polls (any answer counts), «Пояснение» after a quiz or poll, and «Сообщение после выполнения»."""
import io

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from app.db import SessionLocal
from app.models import BadgeAward, Partner
from tests.conftest import moderator_headers
from tests.test_market import make_guest
from tests.test_moderation import decide, submissions
from tests.test_qr_tasks import HEAD as QR_HEAD, totals
from tests.test_quiz import QUESTION_HEAD, answer, at, card, play, questions, start  # noqa: F401 (fixture)
from tests.test_submissions import ids, send_photo
from tests.test_tasks import STAGE_HEAD, STAGES, admin, clock, guest, upload  # noqa: F401 (fixtures)

HEAD = QR_HEAD + ["Таймер, сек", "Требует", "Лимит", "Блиц", "Сообщение после выполнения"]
Q_HEAD = QUESTION_HEAD + ["Пояснение"]
COLORIT = "Вы познакомились с Colorit: краски для всего дома."
FREEDOM = "Спасибо, Freedom учтёт ваш голос."


def row(code, text, method, points=10, coins=None, partner=None, timer=None, blitz=None, message=None):
    return [code, 1, "Действие", text, points, coins, partner, None, None, None, method, None, timer, None, None,
            blitz, message]


def poll(code="POLL", text="Какой дизайн карты лучше?", message=FREEDOM, **kw):
    return row(code, text, "Опрос", points=25, coins=38, partner="Freedom", message=message, **kw)


def designs(code="POLL", explanation=None):
    return [[code, 1, "Выберите дизайн", "Дизайн 1", "Дизайн 2", "Дизайн 3", None, None, explanation]]


def xlsx(task_rows, question_rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Этапы"
    ws.append(STAGE_HEAD)
    for r in STAGES:
        ws.append(r)
    wt = wb.create_sheet("Задания")
    wt.append(HEAD)
    for r in task_rows:
        wt.append(r)
    wq = wb.create_sheet("Вопросы")
    wq.append(Q_HEAD)
    for r in question_rows:
        wq.append(r)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def load(client, admin, task_rows, question_rows) -> dict:
    r = upload(client, admin, xlsx(task_rows, question_rows))
    assert r.status_code == 200, r.text
    return r.json()


def vote(client, guest, task_id, option):
    state = start(client, guest, task_id).json()
    assert state["poll"] is True
    return answer(client, guest, task_id, state["question"]["number"], option).json()


def test_any_answer_pays_the_poll_in_full_and_thanks_the_guest(client, admin, guest, at):
    body = load(client, admin, [poll()], designs())
    assert (body["added"], body["failed"]) == (1, [])
    assert body["items"][0]["change"] == "added"
    at("09:30:00")
    task = card(client, guest, "Какой дизайн карты лучше?")
    assert task["method"] == "poll"
    base = totals(client, guest)
    state = vote(client, guest, task["id"], 2)
    assert state["poll"] is True
    assert state["result"] == {"correct": 1, "total": 1, "points": 25, "coins": 38, "speed": None,
                               "explanations": [], "message": FREEDOM, "finished": True}
    assert totals(client, guest) == (base[0] + 25, base[1] + 38)
    # One vote per guest: the poll is done and a second answer changes nothing
    assert client.get(f"/api/tasks/{task['id']}", headers=guest).json()["done"] is True
    assert answer(client, guest, task["id"], 1, 1).json()["result"]["points"] == 25
    assert totals(client, guest) == (base[0] + 25, base[1] + 38)


def test_every_option_counts_for_a_poll(client, admin, at):
    load(client, admin, [poll()], designs())
    at("09:30:00")
    for n, option in enumerate((1, 3), start=1):
        g = make_guest(client, f"R-{n}", f"Гость {n}")
        assert vote(client, g, card(client, g, "Какой дизайн карты лучше?")["id"], option)["result"]["points"] == 25


def test_quiz_result_shows_each_explanation_right_or_wrong(client, admin, guest, at):
    qs = [["GEO", 1, "Сколько стран?", "1", "2", None, None, 2, "GEOMOTIVE работает в двух странах."],
          ["GEO", 2, "Год основания?", "2010", "2015", None, None, 1, None]]
    load(client, admin, [row("GEO", "Квиз GEOMOTIVE", "Квиз", points=20)], qs)
    at("09:30:00")
    task = card(client, guest, "Квиз GEOMOTIVE")
    # Both answered with option 1: the first wrong, the second right
    state = play(client, guest, task["id"], right=2)
    assert state["poll"] is False
    assert (state["result"]["correct"], state["result"]["total"]) == (1, 2)
    assert state["result"]["explanations"] == [
        {"number": 1, "question": "Сколько стран?", "text": "GEOMOTIVE работает в двух странах."}]
    # Not before the end: a running quiz has no result
    other = make_guest(client, "R-2", "Гость 2")
    assert start(client, other, task["id"]).json()["result"] is None


def test_a_photo_shows_its_message_only_after_approval(client, admin, guest, clock):
    load(client, admin, [row("COL", "Селфи у стенда Colorit", "Фото", message=COLORIT)], [])
    clock("09:30")
    task_id = ids(client, admin)["COL"]
    send_photo(client, guest, task_id)
    waiting = client.get(f"/api/tasks/{task_id}", headers=guest).json()
    assert (waiting["done"], waiting["message"]) == (True, "")
    # Nor in the feed's cards
    assert all(t["message"] == "" for t in client.get("/api/feed", headers=guest).json()["tasks"])
    assert decide(client, moderator_headers(client), submissions()[0].id, "accept").status_code == 200
    assert client.get(f"/api/tasks/{task_id}", headers=guest).json()["message"] == COLORIT


def test_a_rejected_photo_never_shows_the_message(client, admin, guest, clock):
    load(client, admin, [row("COL", "Селфи у стенда Colorit", "Фото", message=COLORIT)], [])
    clock("09:30")
    task_id = ids(client, admin)["COL"]
    send_photo(client, guest, task_id)
    decide(client, moderator_headers(client), submissions()[0].id, "penalty")
    assert client.get(f"/api/tasks/{task_id}", headers=guest).json()["message"] == ""


def test_a_link_task_shows_its_message_once_confirmed(client, admin, guest, clock):
    r = row("REG", "Зарегистрируйтесь", "Ссылка", message="Добро пожаловать!")
    r[11] = "https://example.com"
    load(client, admin, [r], [])
    clock("09:30")
    task_id = ids(client, admin)["REG"]
    assert client.get(f"/api/tasks/{task_id}", headers=guest).json()["message"] == ""
    award = client.post(f"/api/tasks/{task_id}/complete", headers=guest).json()
    assert (award["result"], award["task"]["message"]) == ("awarded", "Добро пожаловать!")


@pytest.mark.parametrize("task_row, question_rows, sheet, reason", [
    (poll(blitz="да"), designs(), "Задания", "poll_timer"),
    (poll(timer=60), designs(), "Задания", "poll_timer"),
    (poll(), [["POLL", 1, "Выберите", "Дизайн 1", "Дизайн 2", None, None, 1, None]], "Вопросы", "poll_correct"),
    (row("Q1", "Квиз", "Квиз"), [["Q1", 1, "Вопрос", "А", "Б", None, None, None, None]], "Вопросы", "bad_correct"),
])
def test_bad_poll_and_quiz_rows_refuse_the_file(client, admin, task_row, question_rows, sheet, reason):
    body = load(client, admin, [task_row], question_rows)
    assert body["added"] == 0
    assert (sheet, 2, reason) in [(f["sheet"], f["row"], f["reason"]) for f in body["failed"]]


def test_explanation_and_message_are_limited_to_500(client, admin):
    body = load(client, admin, [poll(), row("COL", "Селфи", "Фото", message="я" * 501)],
                designs(explanation="я" * 501))
    too_long = [(f["sheet"], f["column"], f["max"]) for f in body["failed"] if f["reason"] == "too_long"]
    assert sorted(too_long) == [("Вопросы", "Пояснение", 500), ("Задания", "Сообщение после выполнения", 500)]


def test_polls_and_messages_round_trip_through_the_file(client, admin):
    qs = designs(explanation="Голоса уйдут в отчёт банку.")
    load(client, admin, [poll(), row("COL", "Селфи", "Фото", message=COLORIT)], qs)
    raw = client.get("/api/admin/tasks/export", headers=admin).content
    wb = load_workbook(io.BytesIO(raw))
    tasks = {r[0].value: [c.value for c in r] for r in wb["Задания"].iter_rows(min_row=2)}
    assert (tasks["POLL"][10], tasks["POLL"][-1], tasks["COL"][-1]) == ("Опрос", FREEDOM, COLORIT)
    assert [[c.value for c in r] for r in wb["Вопросы"].iter_rows(min_row=2)] == qs
    # Uploading the downloaded file changes nothing
    body = upload(client, admin, raw).json()
    assert (body["added"], body["changed"], body["failed"], body["items"]) == (0, 0, [], [])


def test_a_file_without_the_new_columns_keeps_them(client, admin):
    load(client, admin, [poll()], designs(explanation="Пояснение"))
    old = xlsx([poll()], designs())
    wb = load_workbook(io.BytesIO(old))
    wb["Задания"].delete_cols(len(HEAD))
    wb["Вопросы"].delete_cols(len(Q_HEAD))
    out = io.BytesIO()
    wb.save(out)
    body = upload(client, admin, out.getvalue()).json()
    assert (body["changed"], body["failed"]) == (0, [])
    wb = load_workbook(io.BytesIO(client.get("/api/admin/tasks/export", headers=admin).content))
    assert [c.value for c in wb["Задания"][2]][-1] == FREEDOM
    assert [c.value for c in wb["Вопросы"][2]][-1] == "Пояснение"


def test_a_poll_neither_counts_toward_nor_breaks_quizzes_in_a_row(client, admin, guest, at):
    quizzes = [row(f"Q{i}", f"Квиз {i}", "Квиз") for i in range(1, 6)]
    load(client, admin, quizzes + [poll()], [q for i in range(1, 6) for q in questions(f"Q{i}", 1)] + designs())
    at("09:30:00")

    def erudite() -> bool:
        with SessionLocal() as db:
            return db.scalar(select(BadgeAward.id).where(BadgeAward.badge == "erudite")) is not None

    for i in range(1, 5):
        play(client, guest, card(client, guest, f"Квиз {i}")["id"], right=1)
    vote(client, guest, card(client, guest, "Какой дизайн карты лучше?")["id"], 1)
    # Four perfect quizzes and a poll: not five quizzes
    assert not erudite()
    play(client, guest, card(client, guest, "Квиз 5")["id"], right=1)
    # The poll between them didn't reset the run
    assert erudite()


def test_partner_report_counts_each_option_without_names(client, admin, at):
    load(client, admin, [poll()], designs())
    at("09:30:00")
    for n, option in enumerate((1, 2, 1), start=1):
        g = make_guest(client, f"R-{n}", f"Гость {n}")
        vote(client, g, card(client, g, "Какой дизайн карты лучше?")["id"], option)
    with SessionLocal() as db:
        pid = db.scalar(select(Partner.id).where(Partner.name == "Freedom"))
    r = client.get(f"/api/admin/partners/{pid}/report", headers=admin)
    assert r.status_code == 200, r.text
    rows = [[c.value for c in r_] for r_ in load_workbook(io.BytesIO(r.content))["Сводка"].iter_rows()]
    start_ = rows.index(["Опрос", "Вопрос", "Вариант", "Голосов", None])
    assert [r_[2:4] for r_ in rows[start_ + 1:start_ + 4]] == [["Дизайн 1", 2], ["Дизайн 2", 1], ["Дизайн 3", 0]]
    assert not any("Гость" in str(c) for r_ in rows for c in r_)


def test_the_admin_lists_still_open_with_a_poll_loaded(client, admin):
    load(client, admin, [poll()], designs(explanation="Пояснение"))
    r = client.get("/api/admin/lists/questions", headers=admin)
    assert r.status_code == 200, r.text
    assert [q["values"]["correct"] for q in r.json()["rows"]] == [None]
    assert client.get("/api/admin/lists/tasks", headers=admin).status_code == 200
