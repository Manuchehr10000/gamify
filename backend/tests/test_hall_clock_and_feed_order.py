"""Piece 034 (hall clock and feed order): the event time beside «Топ-10» on /hall, and /app's new order."""
import re
from pathlib import Path

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
HALL = (FRONTEND / "pages" / "Hall.tsx").read_text("utf-8")
FEED = (FRONTEND / "pages" / "Feed.tsx").read_text("utf-8")
FEED_TS = (FRONTEND / "feed.ts").read_text("utf-8")
CSS = (FRONTEND / "components" / "console" / "console.css").read_text("utf-8")


def test_the_hall_clock_is_dushanbe_hh_mm_beside_top_10():
    # HH:MM in Dushanbe time, whatever zone the screen is set to; no seconds, no date
    assert "hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Dushanbe'" in FEED_TS
    assert "second" not in re.search(r"const clock = new Intl[^\n]*", FEED_TS).group(0)
    top = HALL[HALL.index("function Top("):]
    row = top[top.index('gc-hall-board__title-row'):top.index("</div>")]
    assert "t('hall.title')" in row and "gc-hall-board__clock gc-num" in row
    assert "hhmm(new Date(now).toISOString())" in row


def test_the_clock_follows_the_server_and_keeps_running_offline():
    # now = the screen's own clock ticking each second, plus the last skew the server gave
    assert "const now = clock + skew" in HALL
    assert "setInterval(() => setClock(Date.now()), 1000)" in HALL
    # Only the top-10 and «Эфир» slides draw Top; the countdown, logo and push slides have no clock
    assert HALL.count("<Top hall={hall} now={now} />") == 2
    assert "(view === 'air' || view === 'top') && <Top" in HALL


def test_the_clock_is_in_the_number_font_and_never_below_the_minimum_size():
    rule = re.search(r"^\.gc-hall-board__clock \{[^}]*\}", CSS, re.M).group(0)
    assert "font-family: var(--font-score)" in rule
    assert "font-size: max(var(--hall-min-font)" in rule
    # On the wide screen it grows with «Топ-10», within the height the ten rows leave
    assert ".gc-hall-board__title, .gc-hall-board__clock { font-size: max(var(--hall-min-font)" in CSS


def test_app_shows_wallet_then_stage_and_tasks_then_market_then_rating():
    body = FEED[FEED.index("<GuestPage top={<Wallet feed={feed} />}>"):]
    order = [body.index(s) for s in ("<Wallet", "<StageBanner", "<PushAsk", "<Body feed", 'to="/market"', 'to="/app/rating"')]
    assert order == sorted(order)
    # The wallet sits in the top bar (piece 041); banners and prompts open the royal band, above the stage and tasks
    # The stage bar, the empty-stage text and «Игра начнётся в …» / «Игра завершена» all stay in Body
    b = FEED[FEED.index("function Body("):FEED.index("const minutesLeft")]
    assert all(s in b for s in ("<StageBar", "t('feed.empty')", "t('feed.over')", "t('feed.before'"))
