"""Piece 045: /admin/live, /admin/tasks, /admin/tasks/qr and /admin/guests in the forum look: the top bar with
«Администратор» and «Выйти», the menu as pills, big yellow numbers, the stage schedule as the site's timeline."""
import re
from pathlib import Path

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
CSS = (FRONTEND / "components" / "console" / "console.css").read_text("utf-8")
ADMIN = (FRONTEND / "components" / "console" / "admin.tsx").read_text("utf-8")
PAGES = {n: (FRONTEND / "pages" / f"{n}.tsx").read_text("utf-8") for n in ("AdminLive", "AdminTasks")}


def test_every_admin_page_has_the_top_bar_with_the_role_and_logout():
    shell = ADMIN[ADMIN.index("export function AdminShell("):ADMIN.index("type Column")]
    assert "<StaffPage role={t('staff.adminTitle')}" in shell and '<LogoutButton role="admin"' in shell
    # The page itself sits on a white band under the royal one
    assert '<Band tone="white">' in shell


def test_the_live_numbers_are_big_yellow_numbers_on_the_royal_band():
    live = PAGES["AdminLive"]
    start = live.index("head={(")
    head = live[start:live.index("\n    >\n", start)]
    assert head.count("<StatTile") == 11 and "<HallSwitch" in head
    num = re.search(r"^\.gc-band \.gc-stat-tile__num \{[^}]*\}", CSS, re.M).group(0)
    assert "font-family: var(--font-score)" in num and "color: var(--pill)" in num


def test_the_stage_schedule_is_a_timeline_of_yellow_dots_with_times_the_current_one_filled():
    tasks = PAGES["AdminTasks"]
    start = tasks.index("head={(")
    assert "<StageSchedule" in tasks[start:tasks.index("\n    >\n", start)]
    assert '<span className="gc-timeline__dot" aria-hidden />' in ADMIN
    current = re.search(r"^\.gc-stage-schedule__row--current \.gc-timeline__dot \{[^}]*\}", CSS, re.M).group(0)
    assert "background: var(--pill)" in current
    assert "color: var(--pill)" in re.search(r"^\.gc-stage-schedule__time \{[^}]*\}", CSS, re.M).group(0)
