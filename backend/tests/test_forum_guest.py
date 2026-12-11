import re
from pathlib import Path

# Piece 041: guest arrival and tasks in the Marketing Forum look

FRONTEND = Path(__file__).parents[2] / "frontend" / "src"
CONSOLE = FRONTEND / "components" / "console"
CSS = (CONSOLE / "console.css").read_text("utf-8")
GAME = (CONSOLE / "game.tsx").read_text("utf-8")
PAGES = {p: (FRONTEND / "pages" / f"{p}.tsx").read_text("utf-8") for p in ("Welcome", "Feed", "TaskDetail", "Quiz", "Scan")}


def rule(selector: str) -> str:
    return re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", CSS, re.M).group(1)


def test_every_guest_screen_is_the_top_bar_and_bands():
    for name, page in PAGES.items():
        assert "<GuestPage" in page and "<Band tone=" in page, name
        assert "<Screen" not in page and "<PageHeader" not in page, name
    # Royal and white or pale bands alternate on the feed; the wallet is in the top bar
    feed = PAGES["Feed"]
    assert "<GuestPage top={<Wallet feed={feed} />}>" in feed
    tones = re.findall(r'<Band\s+tone="(\w+)"', feed[feed.index("const { feed, offline } = state"):])
    assert tones == ["royal", "white", "pale"]
    assert "eyebrow={feed.state === 'running' && feed.stage ? t('feed.stageOf'" in feed


def test_the_wallet_in_the_top_bar_is_big_yellow_unbounded():
    assert "color: var(--pill)" in rule(".gc-top-bar .gc-amount")
    num = rule(".gc-top-bar .gc-amount__num")
    assert "font-family: var(--font-score)" in num and "font-size: 20px" in num


def test_task_cards_are_pale_with_a_pill_tag_and_a_boosted_one_all_yellow():
    assert "background: var(--pale)" in rule('[data-theme="forum-light"].gc-band :is(.gc-task-card, .gc-quiz-question, .gc-nav-row, .gc-message-card, .gc-result-card)')
    assert "border-radius: 20px" in rule(".gc-band :is(.gc-task-card, .gc-quiz-question, .gc-nav-row, .gc-message-card, .gc-result-card)")
    assert "border-radius: 999px" in rule(".gc-band .gc-task-type-tag__type")
    assert "background: var(--pill)" in rule("[data-theme].gc-band .gc-task-card--boosted")


def test_task_names_are_montserrat_800_in_one_face():
    # Montserrat carries every Tajik letter (its Cyrillic Extended file ships); Unbounded never sets a task's name
    name = rule(".gc-band .gc-task-card__text")
    assert "font-family: var(--font-display)" in name and "font-weight: 800" in name
    heading = rule(".gc-tag-heading")
    assert "font-family: var(--font-display)" in heading and "font-weight: 800" in heading
    assert '<h1 className="gc-tag-heading">{task.text}</h1>' in PAGES["TaskDetail"]
    assert "montserrat-cyrillic-ext-800-normal" in (CONSOLE / "fonts.css").read_text("utf-8")


def test_the_stage_bar_is_the_timeline_with_the_current_dot_filled():
    bar = GAME[GAME.index("export function StageBar"):GAME.index("// The «×2» in a task card")]
    assert 'className="gc-timeline"' in bar and "gc-timeline__step--${when}" in bar
    assert "when === 'current' && <span className=\"gc-timeline__time" in bar
    assert "border: 3px solid var(--pill)" in rule(".gc-timeline__dot")
    assert "background: var(--pill)" in rule(".gc-timeline__step--current .gc-timeline__dot")


def test_quiz_timer_and_scores_are_yellow_and_answers_are_pills():
    assert "color: var(--pill)" in rule('[data-theme="forum"] .gc-countdown-timer__time, [data-theme="forum"] .gc-result-card__score')
    assert "border-radius: 999px" in rule(".gc-band .gc-quiz-question__option")
    assert "background: var(--pill)" in rule(".gc-band .gc-quiz-question__option--selected")
    # The timer and the result sit on the royal band, the question on the white one
    quiz = PAGES["Quiz"]
    assert quiz.index("<CountdownTimer") < quiz.index('<Band tone="white">') and quiz.index("<Result quiz") < quiz.index('<Band tone="white">')


def test_welcome_is_the_sites_hero_and_nothing_scrolls_sideways():
    welcome = PAGES["Welcome"]
    assert 'gc-welcome-hero__hello gc-display-xl' in welcome and '<Button to="/app" size="lg">' in welcome
    page = rule(".gc-page")
    assert "overflow-x: clip" in page
    assert "max-width: var(--content-max)" in rule(".gc-page .gc-band__col")


def test_the_id_typed_again_skips_the_welcome_points():
    # The +10 shows once, after the name form or the consent tick; a guest already in goes straight to the tasks
    welcome = PAGES["Welcome"]
    assert "if (me.consented && !state.fresh) return <Navigate to=\"/app\" replace />" in welcome
    assert welcome.count("fresh: true") == 2
