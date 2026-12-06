"""Piece 049: 100 guests queued behind 10 database slots on a quarter of a CPU. These numbers are the fix; lowering
them brings the queue back, so a change to them has to say why."""
import json
import re
from pathlib import Path

from app import db

WRANGLER = Path(__file__).resolve().parents[2] / "deploy" / "wrangler.jsonc"


def test_room_for_100_guests_in_the_gate():
    assert db.IN_FLIGHT >= 30


def test_the_pool_holds_more_than_the_gate_lets_through():
    # A job's second session (and the shared version and hall reads, outside the gate) still find a connection
    assert db.POOL_SIZE + db.MAX_OVERFLOW > db.IN_FLIGHT
    assert db.engine.pool.size() == db.POOL_SIZE


def test_every_container_has_a_whole_cpu():
    text = re.sub(r"^\s*//.*$", "", WRANGLER.read_text(), flags=re.M)
    config = json.loads(re.sub(r",(\s*[}\]])", r"\1", text))
    blocks = [c for env in config["env"].values() for c in env.get("containers", [])]
    assert blocks and all(c["instance_type"] == "standard-2" for c in blocks)
