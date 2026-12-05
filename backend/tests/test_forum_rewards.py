import re
from pathlib import Path

# Piece 042: market, rating and profile in the Marketing Forum look

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
CONSOLE = FRONTEND / "components" / "console"
CSS = (CONSOLE / "console.css").read_text("utf-8")
GAME = (CONSOLE / "game.tsx").read_text("utf-8")
PAGES = {p: (FRONTEND / "pages" / f"{p}.tsx").read_text("utf-8") for p in ("Market", "Rating", "Profile")}


def rule(selector: str) -> str:
    return re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", CSS, re.M).group(1)


def test_each_screen_is_the_top_bar_and_bands_opening_with_an_eyebrow():
    for name, page in PAGES.items():
        assert "<GuestPage" in page and "<Screen" not in page and "<PageHeader" not in page, name
        assert re.search(r'<Band tone="royal" top back=\{\{ to: \'/app\'[^>]*eyebrow=\{t\(\'common.title\'\)\}', page), name
    assert re.findall(r'<Band tone="(\w+)"', PAGES["Profile"][PAGES["Profile"].index("const { profile } = state"):]) == ["royal", "white", "pale"]


def test_an_affordable_prize_is_the_all_yellow_card_with_its_partners_logo_on_a_white_tile():
    market = PAGES["Market"]
    assert "${canBuy ? 'gc-prize-card--affordable' : ''}" in market
    assert "background: var(--pill)" in rule("[data-theme].gc-band .gc-prize-card--affordable")
    assert '<img src={`${API_URL}${prize.partner_logo}`} alt={prize.partner} className="gc-logo-tile__img" />' in market
    tile = rule(".gc-logo-tile")
    assert "background: #ffffff" in tile and "border: 1px solid" in tile and "border-radius: 14px" in tile
    name = rule(".gc-band .gc-prize-card__name")
    assert "font-family: var(--font-display)" in name and "font-weight: 800" in name


def test_points_rank_and_level_are_big_yellow():
    num = rule(".gc-stat-num")
    assert "font-family: var(--font-score)" in num and "color: var(--pill)" in num
    assert '<span className="gc-stat-num gc-num">{num}</span>' in PAGES["Rating"]
    assert "<MyPlace text=" in PAGES["Rating"]
    assert "color: var(--pill)" in rule(".gc-band .gc-profile-head__level")
    assert '<Amount kind="points" count={profile.points} size="l" />' in PAGES["Profile"]
    assert "color: var(--pill)" in rule('[data-theme="forum"].gc-band .gc-amount--points')


def test_the_level_up_moment_is_a_full_screen_royal_band_with_one_pill():
    level_up = GAME[GAME.index("export function LevelUp"):]
    assert 'data-theme="forum"' in level_up and level_up.count("<button") == 1
    assert "background: #1e20b6" in rule('.gc-level-up[data-theme="forum"]')
    assert "background: var(--pill)" in rule('.gc-level-up[data-theme="forum"] .gc-level-up__close')
