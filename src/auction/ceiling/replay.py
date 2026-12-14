"""The 2026 replay check for the ceiling engine (M5 exit check).

Retrospective, not a holdout: the 2026 auction was scored once by the frozen
M4 pipeline (``reports/backtest-2026.md``), and nothing here changes that.

Each team is replayed on its own, through ``sales.csv`` in row order, which is
not true lot order, so the results are estimates. Rivals are not re-simulated:
a player the team passes on goes as he really went, and a player it buys
leaves the real buyer's squad untouched. At each sold lot the team may buy the
player at his real price, if the rules allow. Unsold players are left out:
nobody signed them, so they have no realised season to score, and a strategy
that picked them up would be scored zero for them.

Strategies:

- ``ceilings``: buy when the price is within the market cap and the team's
  best plan over the players still to come prefers buying (``V_with >= V_without``).
  It never buys an uncalibrated player, whose value is only a role prior;
- ``band_median``: buy when the price is at most the price band's median;
- ``fmv_median``: buy when the price is at most the FMV median.

Squads short of the minimum at the end are filled with filler at the lowest
base price, scoring nothing. Each squad is scored by the realised 2026 IPL
season points of the players it bought.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from ..checks import PASS, final_squad_check
from ..market.features import DATA, TeamRow, load_market_year
from ..market.live import can_buy, team_state
from ..rules import RuleSet, load_rules
from .ilp import after_buying, best_plan, market_cap, worth_buying
from .inputs import CeilingInput, recorded_inputs

YEAR = 2026
TRAIN_YEARS = (2023, 2024, 2025)  # market model years before 2026
FMV_YEARS = (2023, 2024)  # the mini auctions before 2026: no 2026 price in the curve
STRATEGIES = ("ceilings", "band_median", "fmv_median")


@dataclass(frozen=True)
class Lot:
    row: CeilingInput
    price: int  # the real sale price
    buyer: str

    @property
    def ask(self) -> int:
        return self.price


@dataclass(frozen=True)
class Buy:
    player_id: str
    name: str
    price: int
    points: int | None  # realised season points; None when the player is unlinked


@dataclass(frozen=True)
class TeamRun:
    team: str
    strategy: str
    buys: tuple[Buy, ...]
    filler: int
    purse_left: int  # after filler
    squad_size: int  # after filler
    overseas: int
    legal: bool

    @property
    def points(self) -> int:
        return sum(b.points or 0 for b in self.buys)

    @property
    def spend(self) -> int:
        return sum(b.price for b in self.buys)

    @property
    def unlinked(self) -> int:
        return sum(b.points is None for b in self.buys)


Decide = Callable[[Lot, Sequence[CeilingInput], TeamRow, RuleSet], bool]


def decide_ceilings(lot, remaining, team, rules) -> bool:
    if lot.ask > market_cap(lot.row, rules):
        return False
    return worth_buying(
        lot.row, lot.ask, remaining, team, rules, best_plan(remaining, team, rules)
    )


def decide_band_median(lot, remaining, team, rules) -> bool:
    return lot.ask <= lot.row.price_lakh[1]


def decide_fmv_median(lot, remaining, team, rules) -> bool:
    return lot.ask <= lot.row.fmv_lakh[1]


DECIDERS: dict[str, Decide] = {
    "ceilings": decide_ceilings,
    "band_median": decide_band_median,
    "fmv_median": decide_fmv_median,
}


def finish(
    team: TeamRow,
    strategy: str,
    buys: list[Buy],
    rules: RuleSet,
) -> TeamRun:
    """Fill the squad to the minimum with filler and check the end state."""
    state = team_state(team, rules)
    filler = max(0, rules.squad_min - state.squad_size)
    size = state.squad_size + filler
    purse_left = team.purse - filler * rules.min_base_price_lakh
    squad_ok = final_squad_check(
        team_state(TeamRow(team.team, purse_left, team.open_slots - filler, 0), rules),
        rules,
    )
    legal = (
        squad_ok.status == PASS
        and purse_left >= 0
        and size <= rules.squad_max
        and state.overseas_count <= rules.overseas_cap
    )
    return TeamRun(
        team.team,
        strategy,
        tuple(buys),
        filler,
        purse_left,
        size,
        state.overseas_count,
        legal,
    )


def run_team(
    strategy: str,
    team: TeamRow,
    lots: Sequence[Lot],
    rules: RuleSet,
    realised: dict[str, int],
) -> TeamRun:
    """Replay one team through the lots with one strategy."""
    decide = DECIDERS[strategy]
    buys = []
    for i, lot in enumerate(lots):
        if not can_buy(lot.row.player, team, rules, lot.ask):
            continue
        remaining = [later.row for later in lots[i + 1 :]]
        if decide(lot, remaining, team, rules):
            team = after_buying(team, lot.row, lot.ask)
            cid = lot.row.cricsheet_id
            buys.append(
                Buy(
                    lot.row.player_id,
                    lot.row.name,
                    lot.ask,
                    realised.get(cid, 0) if cid else None,
                )
            )
    return finish(team, strategy, buys, rules)


def actual_run(
    team: TeamRow, lots: Sequence[Lot], rules: RuleSet, realised: dict[str, int]
) -> TeamRun:
    """What the team really bought, scored the same way."""
    buys = []
    for lot in lots:
        if lot.buyer == team.team:
            team = after_buying(team, lot.row, lot.price)
            cid = lot.row.cricsheet_id
            buys.append(
                Buy(
                    lot.row.player_id,
                    lot.row.name,
                    lot.price,
                    realised.get(cid, 0) if cid else None,
                )
            )
    return finish(team, "actual", buys, rules)


def replay_verdict(rows, data_dir: Path = DATA) -> dict:
    """The committed points source with an FMV curve fitted on 2023 and 2024 only."""
    import json

    from ..valuation.evaluate import sale_pairs
    from ..valuation.fmv import auction_liquidity, fit_curve
    from ..valuation.predict import VERDICT, choose

    committed = json.loads(VERDICT.read_text(encoding="utf-8"))
    source, served = choose(committed)
    pairs = [
        (price, points, auction_liquidity(year, data_dir))
        for year in FMV_YEARS
        for price, points, no_history in sale_pairs(rows, year, source, data_dir)
        if not no_history
    ]
    curve = fit_curve(served.form, pairs, FMV_YEARS)
    return {"served": source, "fmv_curve": curve.to_json()}


def realised_points(rows, inputs: Sequence[CeilingInput], year: int = YEAR):
    from ..valuation.history import season_targets

    links = {r.player_id: r.cricsheet_id for r in inputs}
    sold = {r.player_id for r in inputs if r.cricsheet_id}
    return season_targets(rows, year, links, sold).points


@dataclass(frozen=True)
class ReplayCheck:
    runs: dict[str, dict[str, TeamRun]]  # team -> strategy (and "actual") -> run
    fmv_curve: dict
    lots: int  # sold lots replayed


def run(data_dir: Path = DATA, rows=None) -> ReplayCheck:
    from ..valuation.history import load_table

    rows = load_table() if rows is None else rows
    verdict = replay_verdict(rows, data_dir)
    inputs = recorded_inputs(YEAR, TRAIN_YEARS, verdict, data_dir, rows)
    market = load_market_year(YEAR, data_dir)
    by_id = {r.player_id: r for r in inputs}
    lots = [
        Lot(by_id[e.player.player_id], e.outcome.price, e.outcome.buyer)
        for e in market.sold()
    ]
    realised = realised_points(rows, inputs)
    rules = load_rules(YEAR)
    runs = {}
    for team in market.teams:
        runs[team.team] = {
            s: run_team(s, team, lots, rules, realised) for s in STRATEGIES
        }
        runs[team.team]["actual"] = actual_run(team, lots, rules, realised)
    return ReplayCheck(runs, verdict["fmv_curve"], len(lots))
