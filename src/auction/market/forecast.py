"""The buyer forecast for a coming auction, one row per listed player (for publishing).

``predict`` already gives, for each player, the chance each team is the buyer
if he sells. This writes it out through the serving manifest, so the published
file comes from the same fitted model as the ceiling sheet. The model knows
only the teams' purses and open slots and the player's base price and
nationality, not who he is, and its edge over an even split was small in the
verdict folds (``reports/market-model-baseline.md``).
"""

import csv
import io
from pathlib import Path

from .features import DATA, load_target_pool
from .predict import predict

FIXED_FIELDS = ("player_id", "player", "base_lakh", "overseas")


def buyer_forecast(year: int, data_dir: Path = DATA) -> str:
    """CSV text: each listed player and, per team, P(team buys | he sells)."""
    from ..serving import load_manifest

    pool = load_target_pool(year, data_dir)
    players = list(pool.players)
    predictions = predict(
        players,
        [True] * len(players),
        pool.teams,
        data_dir=data_dir,
        manifest=load_manifest(year, data_dir),
    )
    return csv_text(pool.names, players, [p.buyer for p in predictions], pool.teams)


def csv_text(names, players, buyers, teams) -> str:
    codes = [t.team for t in teams]
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow((*FIXED_FIELDS, *codes))
    for player, buyer in zip(players, buyers):
        writer.writerow(
            [
                player.player_id,
                names[player.player_id],
                player.base_price,
                int(player.overseas),
                *(round(buyer.get(code, 0.0), 4) for code in codes),
            ]
        )
    return out.getvalue()
