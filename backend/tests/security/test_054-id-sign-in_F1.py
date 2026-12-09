"""054 F1: guessing printed-card IDs at /b/{code} must be throttled."""
import random

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def test_repeated_wrong_id_guesses_get_throttled(client):
    rng = random.Random(1)
    codes = []
    for _ in range(200):
        codes.append("".join(rng.choice(ALPHABET) for _ in range(8)))
    statuses = [client.get(f"/b/{c}?via=r", follow_redirects=False).status_code for c in codes]
    assert 429 in statuses
