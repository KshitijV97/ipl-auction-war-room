"""Turn a recorded auction into training rows and prediction inputs.

Inputs carry only facts known before the auction (KTD6). Outcomes live in a
separate dataclass, so no input row can reach a price, buyer or status.
"""

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

from auction.replay_input import load_auction
from auction.rules import load_rules

from . import population

DATA = Path(__file__).resolve().parents[3] / "data"
ROLES = ("All-Rounder", "Batter", "Bowler", "Wicketkeeper")


@dataclass(frozen=True)
class PlayerRow:
    player_id: str
    base_price: int  # lakh
    role: str
    overseas: bool
    capped: bool | None  # None where the year's capped status is unreliable
    mega: bool


@dataclass(frozen=True)
class TeamRow:
    team: str
    purse: int  # lakh, going into the auction
    open_slots: int
    open_overseas_slots: int
    impact_score: float | None = None  # reserved for M2; unused by M3


@dataclass(frozen=True)
class Outcome:
    sold: bool
    price: int | None  # lakh
    buyer: str | None


@dataclass(frozen=True)
class Example:
    player: PlayerRow
    outcome: Outcome
    on_floor: bool | None  # None where the year has no floor list


@dataclass(frozen=True)
class MarketYear:
    year: int
    mega: bool
    floor_available: bool
    capped_reliable: bool
    teams: tuple[TeamRow, ...]
    examples: tuple[Example, ...]
    pool_scope: str | None = (
        None  # "shortlist", "feed_pool" or None (see population.py)
    )
    shortlist_ids: frozenset[str] | None = (
        None  # matched ids when the shortlist is reconciled
    )

    def sold(self) -> list[Example]:
        return [e for e in self.examples if e.outcome.sold]

    @property
    def p_sold_scope(self) -> str | None:
        """What P(sold) conditions on: the floor list, else the pool scope, else nothing."""
        if self.floor_available:
            return "floor"
        return self.pool_scope

    def p_sold_rows(self) -> list[Example]:
        if self.p_sold_scope == "floor":
            return [e for e in self.examples if e.on_floor]
        if self.p_sold_scope == "shortlist":
            return [
                e for e in self.examples if e.player.player_id in self.shortlist_ids
            ]
        if self.p_sold_scope == "feed_pool":
            return list(self.examples)
        return []


def load_market_year(year: int, data_dir: Path = DATA) -> MarketYear:
    directory = data_dir / str(year)
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    auction = load_auction(directory)
    rules = load_rules(year)
    mega = meta.get("auction_type") == "mega"
    floor_available = bool(meta.get("floor_available", False))
    capped_reliable = bool(meta.get("capped_reliable", False))
    pool_scope, reconciliation = population.load(
        directory, [s.player_id for s in auction.sales]
    )
    shortlist_ids = reconciliation.matched_ids if reconciliation else None

    floor_ids: set[str] = set()
    if floor_available:
        with open(directory / "floor.csv", newline="", encoding="utf-8") as f:
            floor_ids = {r["player_id"] for r in csv.DictReader(f)}

    teams = tuple(
        TeamRow(
            t.code,
            t.starting_purse,
            rules.squad_max - t.retained_count,
            rules.overseas_cap - t.retained_overseas,
        )
        for t in auction.teams.values()
    )
    examples = []
    for s in auction.sales:
        sold = s.status == "SOLD"
        player = PlayerRow(
            s.player_id,
            s.base_price,
            s.role,
            s.origin == "overseas",
            (s.capped == "capped") if capped_reliable else None,
            mega,
        )
        on_floor = (sold or s.player_id in floor_ids) if floor_available else None
        examples.append(
            Example(player, Outcome(sold, s.price, s.buyer if sold else None), on_floor)
        )
    return MarketYear(
        year,
        mega,
        floor_available,
        capped_reliable,
        teams,
        tuple(examples),
        pool_scope,
        shortlist_ids,
    )


POOL_FILE = "pool.csv"


@dataclass(frozen=True)
class TargetPool:
    """A coming auction's inputs: the listed players and each team's state. No outcomes."""

    year: int
    players: tuple[PlayerRow, ...]
    names: dict[str, str]  # player_id -> listed name, for the valuation link
    teams: tuple[TeamRow, ...]


def load_target_pool(year: int, data_dir: Path = DATA) -> TargetPool:
    """Read ``data/<year>/pool.csv`` and ``teams.csv`` for an auction not yet held."""
    directory = data_dir / str(year)
    meta = json.loads((directory / "meta.json").read_text(encoding="utf-8"))
    if not meta.get("pre_auction"):
        raise ValueError(f"data/{year} is a recorded auction, not a target pool")
    rules = load_rules(year)
    mega = meta.get("auction_type") == "mega"
    capped_reliable = bool(meta.get("capped_reliable", False))
    with open(directory / POOL_FILE, newline="", encoding="utf-8") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r["seq"]))
    with open(directory / "teams.csv", newline="", encoding="utf-8") as f:
        team_rows = list(csv.DictReader(f))
    players = tuple(
        PlayerRow(
            r["player_id"],
            int(r["base_price_lakh"]),
            r["role"],
            r["origin"] == "overseas",
            (r["capped"] == "capped") if capped_reliable else None,
            mega,
        )
        for r in rows
    )
    teams = tuple(
        TeamRow(
            t["team"],
            int(t["starting_purse"]),
            rules.squad_max - int(t["retained_count"]),
            rules.overseas_cap - int(t["retained_overseas"]),
        )
        for t in team_rows
    )
    return TargetPool(
        year, players, {r["player_id"]: r["player_name"] for r in rows}, teams
    )


def capped_usable(years: list[MarketYear]) -> bool:
    """Capped status is a feature only when every year in play has a reliable value."""
    return all(y.capped_reliable for y in years)


def player_vector(p: PlayerRow, use_capped: bool) -> list[float]:
    """Numeric inputs shared by the price and P(sold) models."""
    if use_capped and p.capped is None:
        raise ValueError(
            f"player {p.player_id} has no capped status; the model uses it"
        )
    row = [math.log(p.base_price), float(p.overseas), float(p.mega)]
    row += [float(p.role == r) for r in ROLES]
    if use_capped:
        row.append(float(p.capped))
    return row
