"""The M5 input row: value, cost and provenance for one player (P1-5).

A row joins the pool, the served valuation (``value_pool``) and the served
market model (``market.predict``). Value is the median of the season-points
interval; cost is what the team expects to pay, given P(sold) and the price
band. Each row says where its history came from, and a row without usable
history is marked uncalibrated so no FMV median sets its ceiling.
"""

from dataclasses import dataclass
from pathlib import Path

from ..market.features import DATA, PlayerRow, TeamRow, load_target_pool
from ..market.predict import Prediction, predict
from ..valuation.identity import PoolPlayer
from ..valuation.predict import ValueRow, value_pool

LINKED, THIN_HISTORY, NO_RECORD = "linked", "thin_history", "no_record"


@dataclass(frozen=True)
class CeilingInput:
    player: PlayerRow
    name: str
    value: float  # season points, median of the served interval
    season_points: tuple[float, float, float]
    fmv_lakh: tuple[float, float, float]
    price_lakh: tuple[float, float, float]  # served band q10, q50, q90, given a sale
    p_sold: float | None
    history_status: str  # linked, thin_history or no_record
    link_source: str  # Link.source: override, exact, alias, initial, carried or none
    fmv_calibrated: bool
    cricsheet_id: str | None = None

    @property
    def player_id(self) -> str:
        return self.player.player_id

    @property
    def market_price(self) -> float:
        """What a sale is expected to cost: the band median, or the FMV median if higher.

        The served band knows only base price, so on its own it prices a
        350-point player like any other at his base. FMV prices the points.
        An uncalibrated row's FMV is a role prior and is never used (P1-5).
        """
        price = max(float(self.price_lakh[1]), self.player.base_price)
        if self.fmv_calibrated:
            price = max(price, float(self.fmv_lakh[1]))
        return price

    @property
    def expected_cost(self) -> float:
        """P(sold) times the market price, plus base price when he goes unsold."""
        if self.p_sold is None:
            return self.market_price
        base = self.player.base_price
        return self.p_sold * self.market_price + (1 - self.p_sold) * base


def history_status(value: ValueRow) -> str:
    if value.cricsheet_id is None:
        return NO_RECORD
    return THIN_HISTORY if value.no_history else LINKED


def join(
    players: list[PlayerRow],
    names: dict[str, str],
    values: list[ValueRow],
    predictions: list[Prediction],
) -> list[CeilingInput]:
    by_value = {v.player_id: v for v in values}
    by_market = {p.player_id: p for p in predictions}
    rows = []
    for player in players:
        value = by_value[player.player_id]
        market = by_market[player.player_id]
        rows.append(
            CeilingInput(
                player,
                names.get(player.player_id, value.name),
                float(value.season_points[1]),
                tuple(float(v) for v in value.season_points),
                tuple(float(v) for v in value.fmv_lakh),
                market.price_lakh,
                market.p_sold,
                history_status(value),
                value.link_source,
                not value.no_history,
                value.cricsheet_id,
            )
        )
    return rows


def _pool_players(players: list[PlayerRow], names: dict[str, str]):
    return [
        PoolPlayer(p.player_id, names[p.player_id], p.role, p.overseas, p.base_price)
        for p in players
    ]


def target_inputs(
    year: int, manifest, data_dir: Path = DATA
) -> tuple[list[CeilingInput], tuple[TeamRow, ...]]:
    """Rows and opening team states for an auction not yet held, served through its manifest."""
    pool = load_target_pool(year, data_dir)
    players = list(pool.players)
    values = value_pool(
        year,
        players=_pool_players(players, pool.names),
        manifest=manifest,
        data_dir=data_dir,
    )
    predictions = predict(
        players, [True] * len(players), pool.teams, data_dir=data_dir, manifest=manifest
    )
    return join(players, pool.names, values, predictions), pool.teams


def recorded_inputs(
    year: int,
    train_years: tuple[int, ...],
    verdict: dict,
    data_dir: Path = DATA,
    rows=None,
) -> list[CeilingInput]:
    """Rows for a recorded auction, from models fitted only on ``train_years``.

    Used by the replay check. The valuation fits on the seasons ``value_pool``
    serves for that year (``train_years_for``), all before the auction;
    ``verdict`` supplies the points source and an FMV curve fitted without
    the year's own prices.
    """
    from ..market.features import load_market_year

    market = load_market_year(year, data_dir)
    players = [e.player for e in market.examples]
    values = value_pool(year, verdict=verdict, rows=rows, data_dir=data_dir)
    names = {v.player_id: v.name for v in values}
    predictions = predict(
        players,
        [True] * len(players),
        market.teams,
        train_years=train_years,
        data_dir=data_dir,
    )
    return join(players, names, values, predictions)
