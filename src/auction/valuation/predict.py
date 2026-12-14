"""One call that values an auction pool (R12, KTD19, KTD20)."""

import json
from dataclasses import dataclass
from pathlib import Path

from .baseline import make_model
from .evaluate import VERDICT_SEASONS
from .fmv import FmvCurve, auction_liquidity
from .history import DATA, history, load_table, sold_player_ids
from .holdout import HELD_OUT_YEAR, auction_date, check_training_years
from .identity import (
    OVERRIDES,
    PEOPLE,
    TABLE,
    PoolPlayer,
    active_ids,
    carried_links,
    link_year,
    load_overrides,
    load_people,
    load_pool,
    match_players,
    years_before,
)
from .model import PlayerInput, SeasonData, build_season

VERDICT = DATA / "valuation" / "verdict.json"


@dataclass(frozen=True)
class Entry:
    player_id: str
    name: str
    cricsheet_id: str | None
    role: str
    overseas: bool
    base_price: int | None
    link_source: str = "none"  # Link.source: how cricsheet_id was found


@dataclass(frozen=True)
class ValueRow:
    player_id: str
    name: str
    cricsheet_id: str | None
    expected_matches: float
    points_per_match: float
    season_points: tuple[float, float, float]
    fmv_lakh: tuple[float, float, float]
    no_history: bool
    source: str
    link_source: str = (
        "none"  # Link.source: override, exact, alias, initial, carried or none
    )


def train_years_for(year: int) -> tuple[int, ...]:
    """KTD20: leave out a past pool's own season, fit on all three otherwise.

    Covers the recorded auctions only. A future auction is served through its
    manifest (auction.serving), which states its training seasons explicitly.
    """
    if year in VERDICT_SEASONS:
        return tuple(other for other in VERDICT_SEASONS if other != year)
    if year > HELD_OUT_YEAR:
        raise ValueError(
            f"{year} has no implicit training seasons; serve it through "
            f"data/serving/{year}.json (pass manifest=)"
        )
    return VERDICT_SEASONS


def choose(verdict: dict) -> tuple[str, FmvCurve]:
    """U7/KTD19: read the committed verdict and the FMV curve it serves.

    The verdict's ``fmv_curve`` (remediation F2) is served when present;
    otherwise the source's single M2 rate, as a linear curve.
    """
    source = verdict.get("served") or (
        "model" if verdict.get("verdict") == "usable" else "baseline"
    )
    if "fmv_curve" in verdict:
        return source, FmvCurve.from_json(verdict["fmv_curve"])
    return source, FmvCurve.linear(float(verdict["fmv_rate"][source]))


def value_entries(
    entries: list[Entry],
    train: list[SeasonData],
    history_rows,
    cutoff,
    year: int,
    source: str,
    curve: FmvCurve,
    liquidity: float | None = None,
) -> list[ValueRow]:
    model = make_model(source, train)
    predictions = model.predict(
        [
            PlayerInput(e.cricsheet_id, e.role, e.overseas, e.base_price)
            for e in entries
        ],
        history_rows,
        cutoff,
        year,
    )
    return [
        ValueRow(
            entry.player_id,
            entry.name,
            prediction.cricsheet_id,
            prediction.expected_matches,
            prediction.points_per_match,
            prediction.season_points,
            curve.interval(prediction.season_points, liquidity),
            prediction.no_history,
            source,
            entry.link_source,
        )
        for entry, prediction in zip(entries, predictions)
    ]


def _entries(pool: list[PoolPlayer], links) -> list[Entry]:
    return [
        Entry(
            link.player_id,
            link.name,
            link.cricsheet_id,
            p.role,
            p.overseas,
            p.base_price,
            link.source,
        )
        for link, p in zip(links.links, pool)
    ]


def _link(
    pool: list[PoolPlayer],
    cutoff,
    table_path: Path,
    people_path: Path,
    overrides_path: Path,
    data_dir: Path = DATA,
):
    return match_players(
        pool,
        load_people(people_path),
        active_ids(table_path, years_before(cutoff, 2), cutoff),
        load_overrides(overrides_path),
        carried=carried_links(
            cutoff, people_path, table_path, overrides_path, data_dir
        ),
    )


def value_pool(
    year: int,
    players: list[PoolPlayer] | None = None,
    *,
    verdict: dict | None = None,
    verdict_path: Path = VERDICT,
    rows=None,
    train: list[SeasonData] | None = None,
    history_rows=None,
    data_dir: Path = DATA,
    table_path: Path = TABLE,
    people_path: Path = PEOPLE,
    overrides_path: Path = OVERRIDES,
    liquidity: float | None = None,
    manifest=None,
) -> list[ValueRow]:
    """Value every player in a pool, cutting history at that auction's date.

    ``players`` carries the pool directly, so a 2027 call needs no
    ``data/2027``. The committed verdict picks the model or its baseline.
    ``liquidity`` is lakh per open squad slot going into the auction; it is
    read from ``data/<year>/teams.csv`` when not given and the curve needs it.
    ``manifest`` (auction.serving) is checked first and then supplies the
    training seasons, the points source and the FMV curve.
    """
    verdict = (
        verdict
        if verdict is not None
        else json.loads(verdict_path.read_text(encoding="utf-8"))
    )
    source, curve = choose(verdict)
    train_years = None
    if manifest is not None:
        from ..serving import check

        if manifest.target_auction != year:
            raise ValueError(f"manifest is for {manifest.target_auction}, not {year}")
        check(manifest, data_dir)
        source = manifest.components["points"].predictor
        curve = FmvCurve.from_json(manifest.fmv_curve)
        train_years = manifest.years("points")
        check_training_years(train_years)
    if curve.needs_liquidity and liquidity is None:
        if not (data_dir / str(year) / "teams.csv").exists():
            raise ValueError(
                f"the FMV curve needs {year}'s liquidity; pass liquidity= or add "
                f"data/{year}/teams.csv"
            )
        liquidity = auction_liquidity(year, data_dir)
    cutoff = auction_date(year)
    rows = load_table() if rows is None else rows
    if train is None:
        train = []
        for training_year in train_years or train_years_for(year):
            link = link_year(
                training_year, auction_date(training_year), data_dir=data_dir
            )
            train.append(
                build_season(
                    training_year,
                    rows,
                    link.matched,
                    sold_player_ids(training_year, data_dir),
                    data_dir,
                )
            )
    if history_rows is None:
        history_rows = history(rows, year)
    pool = players if players is not None else load_pool(year, data_dir)
    entries = _entries(
        pool, _link(pool, cutoff, table_path, people_path, overrides_path, data_dir)
    )
    return value_entries(
        entries, train, history_rows, cutoff, year, source, curve, liquidity
    )
