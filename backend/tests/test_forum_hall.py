import re
from pathlib import Path

# Piece 043: the hall screen in the Marketing Forum look

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
CSS = (FRONTEND / "components" / "console" / "console.css").read_text("utf-8")
HALL = (FRONTEND / "pages" / "Hall.tsx").read_text("utf-8")


def rule(selector: str) -> str:
    return re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", CSS, re.M).group(1)


def test_every_slide_is_a_band_royal_or_pale_for_the_logos():
    assert "gc-hall-board__screen--${view === 'logos' ? 'pale' : 'royal'}" in HALL
    assert "data-theme={view === 'logos' ? 'forum-light' : 'forum'}" in HALL
    assert "background: #1e20b6" in rule(".gc-hall-board__screen--royal")
    assert "background: var(--pale)" in rule(".gc-hall-board__screen--pale")
    screen = rule(".gc-hall-board__screen")
    assert "border: 0" in screen and "box-shadow: none" in screen


def test_the_top_10_has_big_yellow_unbounded_places_and_points_and_names_in_montserrat_800():
    for sel in (".gc-hall-board__place, .gc-hall-board__row--top .gc-hall-board__place",
                ".gc-hall-board__points, .gc-hall-board__row--top .gc-hall-board__points"):
        r = rule(sel)
        assert "color: var(--pill)" in r and "font-family: var(--font-score)" in r
    name = rule(".gc-hall-board__name")
    assert "font-family: var(--font-display)" in name and "font-weight: 800" in name
    # The title slide is the site's hero: the heading in Unbounded under the event's lead line
    assert '<h1 className="gc-hall-board__title gc-heading">' in HALL


def test_partner_logos_sit_on_white_tiles():
    assert "className={`gc-logo-tile gc-hall-board__logo gc-hall-board__logo--${lg.size}`}" in HALL
