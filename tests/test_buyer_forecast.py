"""The published 2027 buyer forecast: its shape, and that it says little per player."""

import csv
from pathlib import Path

import pytest

from auction.market.features import PlayerRow, TeamRow
from auction.market.forecast import FIXED_FIELDS, csv_text

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "reports" / "buyer-forecast-2027.csv"


def test_csv_text_writes_one_row_per_player_and_zero_for_teams_that_cannot_buy():
    players = [PlayerRow("p1", 30, "Batter", False, True, False)]
    teams = (TeamRow("AAA", 100, 2, 1), TeamRow("BBB", 100, 0, 0))
    text = csv_text({"p1": "Player One"}, players, [{"AAA": 1.0}], teams)
    assert text.splitlines() == [
        "player_id,player,base_lakh,overseas,AAA,BBB",
        "p1,Player One,30,0,1.0,0.0",
    ]


def test_the_committed_forecast_covers_the_pool_and_each_row_sums_to_one():
    with open(COMMITTED, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 282
    teams = [c for c in rows[0] if c not in FIXED_FIELDS]
    assert len(teams) == 10
    for r in rows:
        assert sum(float(r[t]) for t in teams) == pytest.approx(1.0, abs=1e-3)
        # Close to an even split: the model does not know who the player is.
        assert max(float(r[t]) for t in teams) < 0.2
