"""Game settings the admin edits in the form, kept in the settings table. The code holds each key's default, limits
and effect rule; the app's start adds missing keys with their default and refreshes the limits, never the value.
A later piece adds its keys to SETTINGS instead of a new table or environment value."""
import threading
import time
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session as DbSession

from app import shared
from app.db import SessionLocal
from app.models import Setting


@dataclass(frozen=True)
class Spec:
    default: Decimal
    min: Decimal
    max: Decimal
    # Shown beside the field: now (from now on) · recheck (past activity checked again) · locked (refused while
    # running)
    effect: str = "now"
    integer: bool = True
    # Changing it while a stage runs asks for confirmation first
    live: bool = False
    # A text setting: its default text; min and max are then its length
    text: str | None = None
    # A text setting holding a date (YYYY-MM-DD) or blank
    date: bool = False


def _text(default: str) -> Spec:
    return Spec(Decimal(0), Decimal(1), Decimal(200), text=default)


SETTINGS: dict[str, Spec] = {
    # Points for arriving (accepting the terms on the badge link)
    "arrival_points": Spec(Decimal(10), Decimal(0), Decimal(1000)),
    # A partner task's coins when its coins cell is blank: points × this, rounded up
    "partner_coin_multiplier": Spec(Decimal("1.5"), Decimal(1), Decimal(5), integer=False, live=True),
    # A moderator's «Бонус»: this share of the points the submission earned, rounded up
    "moderator_bonus_percent": Spec(Decimal(50), Decimal(0), Decimal(200), live=True),
    # Places in the guests' ranking
    "rating_top": Spec(Decimal(20), Decimal(5), Decimal(100)),
    # The moderation queue's «top guests first» filter
    "moderation_top": Spec(Decimal(20), Decimal(5), Decimal(100)),
    # «Самая старая ждёт» on /admin/live and /moderate turns the warning colour once the oldest wait reaches this
    "moderation_warn_minutes": Spec(Decimal(10), Decimal(1), Decimal(120)),
    # Places on the hall screen and in the host's frozen list
    "hall_top": Spec(Decimal(10), Decimal(3), Decimal(30)),
    # A guest counts as active on /admin/live for this many minutes after doing something
    "active_window_minutes": Spec(Decimal(15), Decimal(1), Decimal(120)),
    # A photo's claim holds the guest's place this many minutes; files that come later are refused
    "claim_minutes": Spec(Decimal(60), Decimal(10), Decimal(240)),
    # Submissions one phone keeps waiting to send; beyond that «Дождитесь загрузки предыдущих фото»
    "upload_queue_size": Spec(Decimal(5), Decimal(1), Decimal(10)),
    # The hall screen: each slide's seconds, «Эфир» this many minutes before the last stage ends, and the smallest
    # text it shows
    "hall_slide_seconds": Spec(Decimal(8), Decimal(4), Decimal(30)),
    "hall_live_minutes": Spec(Decimal(30), Decimal(5), Decimal(120)),
    "hall_min_font_px": Spec(Decimal(40), Decimal(24), Decimal(80)),
    # Each partner package's logo size (1 small, 2 medium, 3 large) and how often it shows (every Nth logo slide)
    "hall_general_size": Spec(Decimal(3), Decimal(1), Decimal(3)),
    "hall_general_every": Spec(Decimal(1), Decimal(1), Decimal(10)),
    "hall_headliner_size": Spec(Decimal(2), Decimal(1), Decimal(3)),
    "hall_headliner_every": Spec(Decimal(1), Decimal(1), Decimal(10)),
    "hall_mf_partner_size": Spec(Decimal(2), Decimal(1), Decimal(3)),
    "hall_mf_partner_every": Spec(Decimal(2), Decimal(1), Decimal(10)),
    "hall_supporters_size": Spec(Decimal(1), Decimal(1), Decimal(3)),
    "hall_supporters_every": Spec(Decimal(3), Decimal(1), Decimal(10)),
    # «Coins and market» (1 on, 0 off): off, guests see points only, the market and its push and countdown are gone,
    # and moderators can only accept or reject
    "coins_market": Spec(Decimal(0), Decimal(0), Decimal(1)),
    # Pushes to phones on (1) or off (0); off, the banner still shows in open apps and on the hall screen
    "push_enabled": Spec(Decimal(1), Decimal(0), Decimal(1)),
    # The push titles per kind, in Russian; the stage push takes the stage's banner instead
    "push_text_quiz_before": _text("Через 5 минут — квиз"),
    "push_text_quiz_open": _text("Квиз открыт: 5 минут"),
    "push_text_market": _text("Маркет открыт — обменяйте монеты на призы"),
    "push_text_one_off": _text("Сообщение организаторов"),
    # The day partners' photo links stop working (and piece 22 deletes the photos); blank: photos.delete_date's
    # default, the last stage's end + 30 days
    "photo_delete_date": Spec(Decimal(0), Decimal(0), Decimal(10), text="", date=True),
}

# Raised by every admin save; phones and screens poll it and reload when it moves
VERSION = "config_version"


def ensure(db: DbSession) -> None:
    """Run at every start: add missing keys with their default; limits and effect follow the code."""
    rows = [{"key": k, "value": s.default, "min_value": s.min, "max_value": s.max, "effect": s.effect,
             "text_value": s.text} for k, s in SETTINGS.items()]
    rows.append({"key": VERSION, "value": Decimal(1), "min_value": Decimal(0), "max_value": Decimal(10) ** 9,
                 "effect": "", "text_value": None})
    stmt = insert(Setting).values(rows)
    db.execute(stmt.on_conflict_do_update(index_elements=["key"], set_={
        "min_value": stmt.excluded.min_value, "max_value": stmt.excluded.max_value, "effect": stmt.excluded.effect}))
    db.commit()


def get(db: DbSession, key: str) -> Decimal:
    """Read fresh on every request, so a saved change applies at once."""
    return db.scalar(select(Setting.value).where(Setting.key == key))


def number(db: DbSession, key: str) -> int:
    return int(get(db, key))


def text(db: DbSession, key: str) -> str:
    """A text setting's value, read fresh."""
    return db.scalar(select(Setting.text_value).where(Setting.key == key)) or ""


def bump(db: DbSession) -> None:
    """Move the config version in the same transaction as the save. The caller commits; the shared copies of what the
    admin sets (app.shared) are cleared again then."""
    db.execute(update(Setting).where(Setting.key == VERSION).values(value=Setting.value + 1))
    forget_version()
    shared.forget()
    db.info[shared.CHANGED] = True


def _values(db: DbSession) -> dict[str, Decimal]:
    return dict(db.execute(select(Setting.key, Setting.value)).all())


def shared_number(db: DbSession, key: str) -> int:
    """A number setting for a guest's request, from the shared copy (app.shared): an admin save shows at once."""
    return int(shared.get(db, "settings", _values)[key])


def coins_market(db: DbSession) -> bool:
    """The «Coins and market» switch, from the shared copy."""
    return shared_number(db, "coins_market") == 1


def version(db: DbSession) -> int:
    return number(db, VERSION)


# Every open page polls the version every 10 seconds: with 100 guests that was most of the requests, each one waiting
# for a database slot. One read every VERSION_SECONDS serves them all; there is one container (max_instances 1), so
# a save here also clears it at once
VERSION_SECONDS = 2.0
_version_lock = threading.Lock()
_version: tuple[float, int] | None = None


def forget_version() -> None:
    global _version
    _version = None


def shared_version() -> int:
    """The config version, read from the database at most once every VERSION_SECONDS, outside the request gate."""
    global _version
    with _version_lock:
        if _version is None or time.monotonic() - _version[0] >= VERSION_SECONDS:
            with SessionLocal() as db:
                _version = (time.monotonic(), version(db))
        return _version[1]
