import re
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app import config
from app.models import Guest

# No 0/o, 1/l/i: a code read aloud at the desk can't be mistaken
CODE_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def random_code(length: int = 10) -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))


def new_code(db: DbSession) -> str:
    while True:
        code = random_code()
        if not db.scalar(select(Guest.id).where(Guest.code == code)):
            return code


# The printed cards' IDs are shorter than badge codes, so they're easy to type
BLANK_LENGTH = 8
# The QR on a printed card; the domain's owner sends it on, query kept, to this app's /r?id=…
GAME_LINK = "https://mktb.pro/game?id="


def new_codes(db: DbSession, count: int, length: int = BLANK_LENGTH) -> list[str]:
    """count distinct codes no guest has, checked against the table in one query per round."""
    codes: set[str] = set()
    while len(codes) < count:
        batch = {random_code(length) for _ in range(count - len(codes))} - codes
        taken = set(db.scalars(select(Guest.code).where(Guest.code.in_(batch))))
        codes |= batch - taken
    return sorted(codes)


def normalize(typed: str) -> str:
    """A code as a guest types or scans it: case, spaces and the dash don't matter."""
    return re.sub(r"[\s-]", "", typed or "").lower()


def printed(code: str) -> str:
    """A blank ID as the card shows it: capitals, XXXX-XXXX."""
    upper = code.upper()
    return f"{upper[:4]}-{upper[4:]}" if len(upper) == BLANK_LENGTH else upper


def game_link(code: str) -> str:
    return GAME_LINK + code.upper()


def link(guest: Guest) -> str:
    return f"{config.PUBLIC_BASE_URL}/b/{guest.code}"


def clean_phone(raw: str) -> str:
    return re.sub(r"\D", "", raw or "")
