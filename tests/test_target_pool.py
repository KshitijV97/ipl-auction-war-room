"""The 2027 pre-auction pool: official inputs, no outcomes, ready for serving."""

import csv
import json
from pathlib import Path

import pytest

from auction.market.features import load_target_pool
from auction.rules import load_rules

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def pool():
    return load_target_pool(2027)


def test_the_pool_is_the_official_282_player_list(pool):
    assert len(pool.players) == 282
    assert sum(p.overseas for p in pool.players) == 74
    assert len({p.player_id for p in pool.players}) == 282
    meta = json.loads((DATA / "2027" / "meta.json").read_text(encoding="utf-8"))
    assert meta["shortlist_source"]["counts"]["listed"] == 282


def test_the_pool_carries_no_outcome_columns():
    with open(DATA / "2027" / "pool.csv", newline="", encoding="utf-8") as f:
        columns = set(next(csv.reader(f)))
    assert not columns & {"status", "buyer", "price_lakh"}


def test_every_base_price_is_a_legal_slab(pool):
    floor = load_rules(2027).min_base_price_lakh
    assert all(p.base_price >= floor for p in pool.players)


def test_teams_fit_the_2027_rules(pool):
    rules = load_rules(2027)
    assert len(pool.teams) == 10
    for t in pool.teams:
        assert 0 < t.purse <= rules.purse_lakh
        assert 0 < t.open_slots <= rules.squad_max
        assert 0 <= t.open_overseas_slots <= rules.overseas_cap
        # every team can fill its squad minimum at the lowest base price
        must_buy = max(0, rules.squad_min - (rules.squad_max - t.open_slots))
        assert t.purse >= must_buy * rules.min_base_price_lakh


def test_a_recorded_auction_is_not_a_target_pool():
    with pytest.raises(ValueError, match="recorded auction"):
        load_target_pool(2026)
