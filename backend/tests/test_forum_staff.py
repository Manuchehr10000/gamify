"""Piece 044: /desk, /stand/:code and /moderate in the forum look: the top bar with the role and «Выйти», bands, big
yellow numbers over a short caption."""
import re
from pathlib import Path

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
PAGES = FRONTEND / "pages"
CSS = (FRONTEND / "components" / "console" / "console.css").read_text("utf-8")
UI = (FRONTEND / "components" / "console" / "ui.tsx").read_text("utf-8")


def test_each_staff_screen_has_the_top_bar_with_its_role_and_logout():
    for name, role in (("Desk.tsx", "desk"), ("Stand.tsx", "stand"), ("Moderate.tsx", "moderator")):
        page = (PAGES / name).read_text("utf-8")
        assert "<StaffPage role={t('staff." in page and f'<LogoutButton role="{role}"' in page, name
        assert "<Band tone=" in page and "<Screen" not in page and "<PageHeader" not in page, name
    staff = UI[UI.index("export function StaffPage("):UI.index("export function TopBar(")]
    assert "<TopBar>" in staff and "gc-top-bar__role" in staff


def test_the_login_card_sits_under_the_same_top_bar():
    login = (FRONTEND / "components" / "StaffLogin.tsx").read_text("utf-8")
    assert "<StaffPage>" in login and '<Band tone="pale">' in login


def test_counts_and_waits_are_big_yellow_numbers_on_the_royal_band():
    moderate = (PAGES / "Moderate.tsx").read_text("utf-8")
    royal = moderate[moderate.index('<Band tone="royal"'):moderate.index('<Band tone="white">')]
    # The moderator sees only the queue counters: no hall switch, no «Топ-20» filter (058)
    assert "<StatTile" in royal and "<HallSwitch" not in moderate and "<Checkbox" not in moderate
    num = re.search(r"^\.gc-band \.gc-stat-tile__num \{[^}]*\}", CSS, re.M).group(0)
    assert "font-family: var(--font-score)" in num and "color: var(--pill)" in num
    # The moderation grid keeps its wide column
    assert ".gc-page--wide .gc-band__col { max-width: var(--admin-max); }" in CSS


def test_the_moderator_card_has_only_accept_and_reject():
    # Bonus and penalty never show to the moderator, whatever «Coins and market» says (058)
    moderate = (PAGES / "Moderate.tsx").read_text("utf-8")
    assert "decide('accept')" in moderate and "decide('retake')" in moderate
    assert "'bonus'" not in moderate and "'penalty'" not in moderate
