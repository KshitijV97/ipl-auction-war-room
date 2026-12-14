"""Link auction-pool players to Cricsheet ids (R2, KTD11).

Register-key check (2026-12-06, ``data/2024/sales.csv`` against the Cricsheet
register): 0 of that auction's 332 registered ``player_id`` values equal
``key_bcci``; 63 equal ``key_pulse`` as strings, but every pair inspected is a
different person (for example ``Mitchell Starc`` -> ``MC Juneja``), because
``key_pulse`` is a small integer namespace that collides with the feed's ids.
Neither key is therefore used. KTD11's "try the register key first" step is
skipped on evidence, and identity relies on names plus the override file.

Cricsheet's register stores scorecard names (``BA Stokes``), while the feed
stores full names (``Ben Stokes``). Matching is:

1. an exact normalised scorecard name, unique among people active in the two
   years before the auction;
2. otherwise an exact normalised alternate name from Cricsheet's names register
   (``Cameron Green`` for ``C Green``), unique among the same people;
3. otherwise the surname plus the first initial, unique among the same people
   and unique within the year's pool (``Ben Stokes`` -> ``BA Stokes``);
4. the hand-checked override file wins over all three; a blank Cricsheet id
   there means "deliberately unlinked";
5. a player still unmatched keeps the link from the latest earlier auction
   under the same feed ``player_id`` (``carried``). A quiet spell or a newly
   active namesake no longer drops a link the pipeline already had, and the
   earlier link used only history from before that earlier auction.

Every tier hands a Cricsheet id to at most one pool player. A name shared by two
active people stays unmatched, and unmatched players get the R10 prior instead
of a guessed link. Before the alternate-name tier the 2026 pool was 42% linked,
and Cameron Green fell through because ``C Green`` and ``CJ Green`` are both
active (see docs/solutions/logic-errors/scorecard-names-need-alternate-names.md).

``match_players`` takes the auction date's consequences (active ids, carried
links) as inputs. ``link_year`` and ``carried_links`` read the auction-date
table to know which recorded auctions came earlier (P1-5, 12 Dec 2026).
"""

import csv
import gzip
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
PEOPLE = DATA / "valuation" / "people.csv"
NAMES = DATA / "valuation" / "names.csv"
TABLE = DATA / "valuation" / "player_matches.csv.gz"
OVERRIDES = DATA / "valuation" / "id_overrides.csv"
ACTIVITY_YEARS = 2


@dataclass(frozen=True)
class Person:
    name: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class PoolPlayer:
    player_id: str
    name: str
    role: str = "Batter"
    overseas: bool = False
    base_price: int | None = None


@dataclass(frozen=True)
class Link:
    year: int | None
    player_id: str
    name: str
    cricsheet_id: str | None
    # override, exact, alias, initial, carried or none: how the id was found
    source: str = "none"


@dataclass(frozen=True)
class MatchReport:
    year: int | None
    links: tuple[Link, ...]

    @property
    def matched(self) -> dict[str, str]:
        return {
            link.player_id: link.cricsheet_id
            for link in self.links
            if link.cricsheet_id
        }

    @property
    def unmatched(self) -> tuple[Link, ...]:
        return tuple(link for link in self.links if not link.cricsheet_id)

    @property
    def rate(self) -> float:
        if not self.links:
            return 0.0
        return len(self.matched) / len(self.links)


def norm(name: str) -> str:
    """Same normalisation as the M3 builder: strip accents, keep letters only."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def _tokens(name: str) -> list[str]:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z ]", " ", s).split()


def surname_key(name: str) -> str:
    tokens = _tokens(name)
    return "".join(tokens[1:]) if len(tokens) > 1 else "".join(tokens)


def first_initial(name: str) -> str:
    tokens = _tokens(name)
    return tokens[0][0] if tokens else ""


def match_players(
    players: list[PoolPlayer],
    people: dict[str, Person],
    active_ids: set[str],
    overrides: dict[str, str],
    year: int | None = None,
    carried: dict[str, str] | None = None,
) -> MatchReport:
    """Match on exact name, then alternate name, then pool-unique surname and initial.

    Overrides win; a blank override leaves the player unlinked. ``carried``
    (player_id -> Cricsheet id from earlier auctions) is used last, only for a
    player no tier matched and only for an id no one else took. The alternate-name and loose tiers only take a Cricsheet id
    that no earlier tier claimed and that exactly one pool player resolves to,
    so two different feed players can never share one id.
    """
    by_name: dict[str, list[str]] = {}
    by_alias: dict[str, set[str]] = {}
    by_surname: dict[tuple[str, str], list[str]] = {}
    for cricsheet_id, person in people.items():
        if cricsheet_id not in active_ids:
            continue
        by_name.setdefault(norm(person.name), []).append(cricsheet_id)
        for alias in (person.name, *person.aliases):
            by_alias.setdefault(norm(alias), set()).add(cricsheet_id)
        by_surname.setdefault(
            (surname_key(person.name), first_initial(person.name)), []
        ).append(cricsheet_id)

    resolved = []
    for player in players:
        cricsheet_id = overrides.get(player.player_id) or None
        kind = "override"
        if player.player_id not in overrides:
            exact = by_name.get(norm(player.name), [])
            if len(exact) == 1:
                cricsheet_id, kind = exact[0], "exact"
            else:
                kind = "ambiguous" if exact else "none"
        resolved.append([player, cricsheet_id, kind])

    exact_claims = Counter(cid for _, cid, kind in resolved if kind == "exact")
    overridden = {cid for _, cid, kind in resolved if kind == "override"}
    for entry in resolved:
        if entry[2] == "exact" and (
            exact_claims[entry[1]] > 1 or entry[1] in overridden
        ):
            entry[1:] = [None, "ambiguous"]  # the id belongs to another pool player

    used = {cid for _, cid, _ in resolved if cid}
    claims: dict[str, list[int]] = {}
    for index, (player, _, kind) in enumerate(resolved):
        if kind == "none":
            candidates = by_alias.get(norm(player.name), set())
            if len(candidates) == 1:
                claims.setdefault(next(iter(candidates)), []).append(index)
    for cricsheet_id, indexes in claims.items():
        if len(indexes) == 1 and cricsheet_id not in used:
            resolved[indexes[0]][1:] = [cricsheet_id, "alias"]
            used.add(cricsheet_id)

    groups: dict[tuple[str, str], list[int]] = {}
    for index, (player, _, kind) in enumerate(resolved):
        if kind == "none":
            key = (surname_key(player.name), first_initial(player.name))
            groups.setdefault(key, []).append(index)
    for key, indexes in groups.items():
        candidates = by_surname.get(key, [])
        if len(indexes) == 1 and len(candidates) == 1 and candidates[0] not in used:
            resolved[indexes[0]][1:] = [candidates[0], "initial"]
            used.add(candidates[0])

    for entry in resolved:
        player, cricsheet_id, kind = entry
        earlier = (carried or {}).get(player.player_id)
        usable = earlier and earlier not in used
        if cricsheet_id is None and kind != "override" and usable:
            entry[1:] = [earlier, "carried"]
            used.add(earlier)

    links = [
        Link(
            year,
            player.player_id,
            player.name,
            cricsheet_id,
            kind if cricsheet_id else "none",
        )
        for player, cricsheet_id, kind in resolved
    ]
    return MatchReport(year, tuple(links))


def load_people(path: Path = PEOPLE, names_path: Path = NAMES) -> dict[str, Person]:
    """Scorecard names, with alternate names attached when the register is present."""
    aliases: dict[str, list[str]] = {}
    if names_path.exists():
        with open(names_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                aliases.setdefault(row["identifier"], []).append(row["name"])
    with open(path, newline="", encoding="utf-8") as f:
        return {
            row["identifier"]: Person(
                row["name"], tuple(aliases.get(row["identifier"], ()))
            )
            for row in csv.DictReader(f)
        }


def load_overrides(path: Path = OVERRIDES) -> dict[str, str]:
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {row["player_id"]: row["cricsheet_id"] for row in csv.DictReader(f)}


def load_pool(year: int, data_dir: Path = DATA) -> list[PoolPlayer]:
    with open(data_dir / str(year) / "sales.csv", newline="", encoding="utf-8") as f:
        return [
            PoolPlayer(
                row["player_id"],
                row["player_name"],
                row["role"],
                row["origin"] == "overseas",
                int(row["base_price_lakh"]) if row["base_price_lakh"] else None,
            )
            for row in csv.DictReader(f)
        ]


def years_before(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year - years)
    except ValueError:  # 29 February
        return day.replace(year=day.year - years, day=28)


def active_ids(table: Path = TABLE, start: date | None = None, end: date | None = None):
    found: set[str] = set()
    with gzip.open(table, "rt", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            day = date.fromisoformat(row["date"])
            if start is not None and day < start:
                continue
            if end is not None and day >= end:
                continue
            found.add(row["cricsheet_id"])
    return found


def carried_links(
    before: date,
    people_path: Path = PEOPLE,
    table_path: Path = TABLE,
    overrides_path: Path = OVERRIDES,
    data_dir: Path = DATA,
) -> dict[str, str]:
    """player_id -> Cricsheet id from every recorded auction held before ``before``.

    Auctions are linked in date order, each with the links carried from the
    ones before it, and the latest link wins. Only auctions with a
    ``sales.csv`` count: a target pool is never a source.
    """
    from .holdout import auction_dates

    people = load_people(people_path)
    overrides = load_overrides(overrides_path)
    carried: dict[str, str] = {}
    for year, day in sorted(auction_dates().items()):
        if day >= before or not (data_dir / str(year) / "sales.csv").is_file():
            continue
        report = match_players(
            load_pool(year, data_dir),
            people,
            active_ids(table_path, years_before(day, ACTIVITY_YEARS), day),
            overrides,
            year,
            dict(carried),
        )
        carried.update(report.matched)
    return carried


def link_year(
    year: int,
    auction_date: date,
    people_path: Path = PEOPLE,
    table_path: Path = TABLE,
    overrides_path: Path = OVERRIDES,
    pool: list[PoolPlayer] | None = None,
    data_dir: Path = DATA,
) -> MatchReport:
    """Link one auction's pool, using activity in the two years before its date.

    Players no tier matches keep their link from an earlier recorded auction.
    """
    players = pool if pool is not None else load_pool(year, data_dir)
    return match_players(
        players,
        load_people(people_path),
        active_ids(
            table_path, years_before(auction_date, ACTIVITY_YEARS), auction_date
        ),
        load_overrides(overrides_path),
        year,
        carried_links(auction_date, people_path, table_path, overrides_path, data_dir),
    )
