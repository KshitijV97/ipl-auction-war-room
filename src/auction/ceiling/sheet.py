"""The ceiling sheet for a coming auction (M6): every team's ceiling for every player.

Built from the target pool through the serving manifest (``data/serving/<year>.json``),
so every component is fitted on the manifest's years and the manifest is
checked against the code and pinned inputs first. Two outputs: a Markdown
sheet to read, and a CSV with one row per team and player.

Each team gets three tiers: tier 1 is its best plan, and tiers 2 and 3 are the
best plans once every earlier tier's targets have gone elsewhere.
``replan`` re-solves one team from its state during the auction.
"""

import csv
import difflib
import io
from dataclasses import dataclass, replace
from pathlib import Path

from ..market.features import DATA, TeamRow, load_target_pool
from ..money import format_cr
from ..rules import RuleSet, load_rules
from ..serving import COMPONENTS, ServingManifest, load_manifest, manifest_path
from .ilp import (
    BAND_ONLY,
    LEGAL,
    MARKET,
    PLAN,
    TIERS,
    Ceiling,
    backup_tiers,
    need,
    team_ceilings,
)
from .inputs import CeilingInput, target_inputs

BOUNDS = {
    PLAN: "plan",
    MARKET: "market cap",
    LEGAL: "legal limit",
    BAND_ONLY: "band only",
}
CSV_FIELDS = (
    "team",
    "tier",
    "list_order",
    "player_id",
    "player",
    "base_lakh",
    "overseas",
    "role",
    "ceiling_lakh",
    "bound",
    "plan_lakh",
    "market_cap_lakh",
    "legal_max_lakh",
    "calibrated",
    "history_status",
    "link_source",
    "points_q10",
    "points_q50",
    "points_q90",
    "fmv_q10_lakh",
    "fmv_q50_lakh",
    "fmv_q90_lakh",
    "band_q10_lakh",
    "band_q50_lakh",
    "band_q90_lakh",
    "p_sold",
)


@dataclass(frozen=True)
class Sheet:
    year: int
    manifest: ServingManifest
    rules: RuleSet
    rows: tuple[CeilingInput, ...]  # in published list order
    teams: tuple[TeamRow, ...]
    ceilings: dict[str, tuple[Ceiling, ...]]  # team -> one per row, same order
    backups: dict[
        str, tuple[tuple[int, Ceiling], ...]
    ]  # team -> (tier, ceiling), tiers 2+

    def choices(self, team: str) -> list[tuple[CeilingInput, Ceiling, int | None]]:
        """Every row with the ceiling that applies to it and its tier.

        A backup's ceiling is the one from its tier's plan; every other row
        keeps its opening ceiling, tier 1 when it is in the opening plan.
        """
        backup = {c.player_id: (t, c) for t, c in self.backups.get(team, ())}
        out = []
        for r, c in zip(self.rows, self.ceilings[team]):
            if r.player_id in backup:
                tier, ceiling = backup[r.player_id]
                out.append((r, ceiling, tier))
            elif c.calibrated and c.price is not None:
                out.append((r, c, 1))
            else:
                out.append((r, c, None))
        return out


def solve(
    rows: tuple[CeilingInput, ...], teams: tuple[TeamRow, ...], rules: RuleSet
) -> tuple[dict, dict]:
    """Opening ceilings for every row, and the backup tiers, for each team."""
    return (
        {t.team: tuple(team_ceilings(rows, t, rules)) for t in teams},
        {t.team: tuple(backup_tiers(rows, t, rules)) for t in teams},
    )


def build(year: int, data_dir: Path = DATA) -> Sheet:
    manifest = load_manifest(year, data_dir)
    rows, teams = target_inputs(year, manifest, data_dir)
    rules = load_rules(year)
    rows = tuple(rows)
    return Sheet(year, manifest, rules, rows, teams, *solve(rows, teams, rules))


def _key(text: str) -> str:
    return " ".join(text.split()).casefold()


def resolve_names(names: dict[str, str], wanted: list[str]) -> dict[str, str]:
    """Player id -> listed name for each entry of ``wanted``.

    ``names`` maps every pool player id to his listed name. An entry may be a
    player id, a full name, or a last name that only one player has; case and
    spacing do not matter. Anything else is an error that lists every problem
    at once, with the closest names, so a typo costs one retry, not one per name.
    """
    by_key: dict[str, str] = {}
    last: dict[str, list[str]] = {}
    for pid, name in names.items():
        by_key[_key(pid)] = pid
        by_key.setdefault(_key(name), pid)
        last.setdefault(_key(name).split()[-1], []).append(pid)
    found, problems = {}, []
    for entry in wanted:
        key = _key(entry)
        if not key:
            continue
        if key in by_key:
            pid = by_key[key]
        elif len(last.get(key, ())) == 1:
            pid = last[key][0]
        elif key in last:
            options = ", ".join(sorted(names[p] for p in last[key]))
            problems.append(f"{entry.strip()} could be any of: {options}")
            continue
        else:
            close = difflib.get_close_matches(
                key, [_key(n) for n in names.values()], n=3, cutoff=0.7
            )
            listed = {_key(n): n for n in names.values()}
            hint = (
                f" (did you mean {' or '.join(listed[c] for c in close)}?)"
                if close
                else ""
            )
            problems.append(f"{entry.strip()} is not in the pool{hint}")
            continue
        found[pid] = names[pid]
    if problems:
        raise ValueError("; ".join(problems))
    return found


def _resolve(rows: tuple[CeilingInput, ...], names: list[str]) -> set[str]:
    """Player ids for ``names`` among ``rows`` (see ``resolve_names``)."""
    return set(resolve_names({r.player_id: r.name for r in rows}, names))


def check_state(team: TeamRow, opening: tuple[TeamRow, ...], rules: RuleSet) -> TeamRow:
    """``team`` with its listed code, or a ValueError naming what cannot be right.

    A team's state during the auction can only move one way from its opening
    state: purse and open slots fall. Anything else is a typing slip, as is a
    purse too small to fill the squad's remaining minimum slots.
    """
    by_code = {t.team.casefold(): t for t in opening}
    start = by_code.get(team.team.strip().casefold())
    if start is None:
        codes = ", ".join(t.team for t in opening)
        raise ValueError(f"unknown team {team.team!r}; use one of {codes}")
    team = replace(team, team=start.team)
    problems = []
    if not 0 <= team.purse <= start.purse:
        problems.append(
            f"purse {team.purse} lakh is outside 0 to {start.purse} lakh, "
            f"{start.team}'s purse before the auction"
        )
    if not 0 <= team.open_slots <= start.open_slots:
        problems.append(
            f"open slots {team.open_slots} is outside 0 to {start.open_slots}, "
            f"{start.team}'s open slots before the auction"
        )
    if not 0 <= team.open_overseas_slots <= start.open_overseas_slots:
        problems.append(
            f"open overseas slots {team.open_overseas_slots} is outside 0 to "
            f"{start.open_overseas_slots}, {start.team}'s before the auction"
        )
    if not problems:
        reserve = need(team, rules) * rules.min_base_price_lakh
        if team.purse < reserve:
            problems.append(
                f"purse {team.purse} lakh cannot cover the {reserve} lakh reserve for "
                f"the {need(team, rules)} players {start.team} must still buy"
            )
    if problems:
        raise ValueError("; ".join(problems))
    return team


def replan(
    year: int,
    team: TeamRow,
    gone: list[str],
    data_dir: Path = DATA,
) -> str:
    """One team's three tiers from its state during the auction.

    ``team`` is the team's current purse and open slots; ``gone`` lists the
    players already sold or withdrawn (ids or names). Fits the served models
    as ``build`` does, then plans from the players still to come.
    """
    # Check the typed state and names before the slow part (fitting, ~30 s).
    rules = load_rules(year)
    pool = load_target_pool(year, data_dir)
    team = check_state(team, pool.teams, rules)
    drop = resolve_names(pool.names, gone)
    manifest = load_manifest(year, data_dir)
    rows, _ = target_inputs(year, manifest, data_dir)
    rest = tuple(r for r in rows if r.player_id not in drop)
    sheet = Sheet(year, manifest, rules, rest, (team,), *solve(rest, (team,), rules))
    lines = [
        f"# {year} re-plan for {team.team}",
        "",
        (
            f"{len(drop)} players gone; {len(rest)} still to come. Same models and "
            "limits as the published sheet (untested; a walk-away guide, not a "
            "forecast)."
        ),
        "",
    ]
    if drop:
        lines += [f"Read as gone: {', '.join(sorted(drop.values()))}.", ""]
    return "\n".join(lines + _team_section(sheet, team, player_table=False))


def _cr(lakh: int | None) -> str:
    return "—" if lakh is None else format_cr(int(lakh))


def _lakh(value: float) -> int:
    return round(value)


def _interval(values: tuple[float, float, float]) -> str:
    return " / ".join(str(_lakh(v)) for v in values)


def csv_text(sheet: Sheet) -> str:
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(CSV_FIELDS)
    for team in sheet.teams:
        for i, (r, c, tier) in enumerate(sheet.choices(team.team), 1):
            writer.writerow(
                [
                    team.team,
                    "" if tier is None else tier,
                    i,
                    r.player_id,
                    r.name,
                    r.player.base_price,
                    int(r.player.overseas),
                    r.player.role,
                    "" if c.price is None else c.price,
                    c.bound or "",
                    "" if c.plan_price is None else c.plan_price,
                    c.market_cap,
                    "" if c.legal_max is None else c.legal_max,
                    int(c.calibrated),
                    r.history_status,
                    r.link_source,
                    *(round(v, 1) for v in r.season_points),
                    *(_lakh(v) for v in r.fmv_lakh),
                    *(_lakh(v) for v in r.price_lakh),
                    "" if r.p_sold is None else round(r.p_sold, 3),
                ]
            )
    return out.getvalue()


TABLE = (
    "| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |",
    "|---|---:|---:|---|---:|---:|---|---|",
)


def _table(picked: list[tuple[CeilingInput, Ceiling, int | None]]) -> list[str]:
    picked = sorted(picked, key=lambda rc: (-rc[1].price, rc[0].name))
    return [*TABLE] + [
        f"| {r.name} | {_cr(r.player.base_price)} | **{_cr(c.price)}** | "
        f"{BOUNDS[c.bound]} | {_cr(c.plan_price)} | {_cr(c.market_cap)} | "
        f"{r.history_status} | {r.link_source} |"
        for r, c, _ in picked
    ]


def _team_section(sheet: Sheet, team: TeamRow, player_table: bool = True) -> list[str]:
    rules = sheet.rules
    size = rules.squad_max - team.open_slots
    rows = sheet.choices(team.team)
    tiers = {t: [x for x in rows if x[2] == t] for t in range(1, TIERS + 1)}
    band_only = sum(1 for _, c, _ in rows if not c.calibrated and c.price is not None)
    lines = [
        f"### {team.team}",
        "",
        (
            f"Purse {_cr(team.purse)}; squad {size}, so {team.open_slots} open slots "
            f"({team.open_overseas_slots} overseas); must still buy {need(team, rules)}."
        ),
        "",
    ]
    if tiers[1]:
        lines += ["Tier 1, the best plan:", "", *_table(tiers[1])]
    else:
        lines.append("No calibrated player is worth a bid to this team's plan.")
    for tier in range(2, TIERS + 1):
        if tiers[tier]:
            lines += [
                "",
                (
                    f"Tier {tier}, if every tier 1{' and 2' if tier == 3 else ''} "
                    "target goes elsewhere:"
                ),
                "",
                *_table(tiers[tier]),
            ]
    where = (
        "see the player table"
        if player_table
        else "the published sheet's player table lists them; this team's legal "
        "limit now caps each"
    )
    lines += [
        "",
        f"Band-only ceilings: {band_only} uncalibrated players ({where}).",
        "",
    ]
    return lines


def render(sheet: Sheet) -> str:
    m = sheet.manifest
    rows = sheet.rows
    calibrated = sum(r.fmv_calibrated for r in rows)
    by_status: dict[str, int] = {}
    for r in rows:
        by_status[r.history_status] = by_status.get(r.history_status, 0) + 1
    where = manifest_path(sheet.year).relative_to(manifest_path(sheet.year).parents[2])
    lines = [
        f"# {sheet.year} bid ceilings",
        "",
        (
            f"Bid ceilings for the {sheet.year} auction ({m.cutoff_date}), for each of the "
            f"{len(sheet.teams)} teams and each of the {len(rows)} listed players, from the "
            "pre-auction state. **Untested:** no part of the pipeline that produced this "
            "sheet has an independent test, and the 2026 ceiling replay "
            "(`reports/ceiling-replay-2026.md`) is a retrospective sanity check. Treat the "
            "ceilings as a walk-away guide, not a forecast."
        ),
        "",
        "## Inputs",
        "",
        (
            f"Served through `{where.as_posix()}`, checked against the code, the verdicts "
            f"and the pinned inputs before fitting. History cutoff {m.cutoff_date}."
        ),
        "",
        "| Component | Training years | Predictor |",
        "|---|---|---|",
    ]
    for name in COMPONENTS:
        c = m.components[name]
        lines.append(
            f"| {name} | {', '.join(map(str, c.train_years))} | {c.predictor} |"
        )
    curve = m.fmv_curve
    lines += [
        "",
        f"FMV curve: `{curve['form']}`, a = {curve['a']}, b = {curve['b']}.",
        "",
        "## How to read a ceiling",
        "",
        (
            "A team's ceiling for a player is the lowest of three limits; **Set by** names "
            "the one that binds:"
        ),
        "",
        (
            "- **plan**: the highest price at which buying him still leaves the team's best "
            "squad plan (most predicted season points under the auction rules, at expected "
            "costs) at least as good as passing;"
        ),
        (
            "- **market cap**: the larger of the price band's 90th percentile (the top "
            "of what players at his base price have sold for) and the FMV median (the "
            "going rate for his predicted points);"
        ),
        (
            "- **legal limit**: the highest bid the rules allow, keeping the reserve for the "
            "squad's open minimum slots."
        ),
        "",
        (
            "Players with no usable history (`thin_history` or `no_record`) have only a role "
            "prior for value. They are left out of every plan and get a **band-only** "
            "ceiling: the price band's 90th percentile, or the legal limit if lower. It "
            "says how far the market has gone for players at that base price, not what "
            "he is worth. No FMV sets their ceiling."
        ),
        "",
        (
            "A team's **tier 1** is the calibrated players in its best plan, at most one "
            "per open slot. Every team values players the same way, so the ten plans "
            "overlap and most teams will lose most of their tier 1 targets. **Tier 2** is "
            "the best plan once every tier 1 target has gone elsewhere, and **tier 3** "
            "once every tier 1 and tier 2 target has, each with ceilings from its own "
            "plan. A player in no tier has no ceiling for that team. During the auction, "
            "`python -m auction replan` re-solves a team from its current purse and slots "
            "and the players still to come."
        ),
        "",
        "## Pool",
        "",
        f"{len(rows)} players: {calibrated} calibrated, "
        + ", ".join(f"{n} {s}" for s, n in sorted(by_status.items()))
        + ".",
        "",
        "## Ceilings by team",
        "",
    ]
    for team in sheet.teams:
        lines += _team_section(sheet, team)
    lines += [
        "## Players",
        "",
        (
            "In published list order. Season points and FMV are 10th / 50th / 90th "
            "percentiles; the price band is given a sale. FMV is not shown where it is a "
            "role prior. The band-only ceiling is before each team's legal limit."
        ),
        "",
        (
            "| # | Player | Base | O/S | Role | History | Link | Points | FMV (L) | "
            "Band (L) | P(sold) | Band-only ceiling |"
        ),
        "|---:|---|---:|---|---|---|---|---|---|---|---:|---:|",
    ]
    for i, r in enumerate(rows, 1):
        band_only = (
            _cr(next(iter(sheet.ceilings.values()))[i - 1].market_cap)
            if not r.fmv_calibrated
            else ""
        )
        lines.append(
            f"| {i} | {r.name} | {_cr(r.player.base_price)} | "
            f"{'yes' if r.player.overseas else ''} | {r.player.role} | "
            f"{r.history_status} | {r.link_source} | {_interval(r.season_points)} | "
            f"{_interval(r.fmv_lakh) if r.fmv_calibrated else '—'} | "
            f"{_interval(r.price_lakh)} | "
            f"{'' if r.p_sold is None else f'{r.p_sold:.2f}'} | {band_only} |"
        )
    lines.append("")
    return "\n".join(lines)
