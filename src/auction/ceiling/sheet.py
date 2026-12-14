"""The ceiling sheet for a coming auction (M6): every team's ceiling for every player.

Built from the target pool through the serving manifest (``data/serving/<year>.json``),
so every component is fitted on the manifest's years and the manifest is
checked against the code and pinned inputs first. Two outputs: a Markdown
sheet to read, and a CSV with one row per team and player.
"""

import csv
import io
from dataclasses import dataclass
from pathlib import Path

from ..market.features import DATA, TeamRow
from ..money import format_cr
from ..rules import RuleSet, load_rules
from ..serving import COMPONENTS, ServingManifest, load_manifest, manifest_path
from .ilp import BAND_ONLY, LEGAL, MARKET, PLAN, Ceiling, need, team_ceilings
from .inputs import CeilingInput, target_inputs

BOUNDS = {
    PLAN: "plan",
    MARKET: "market cap",
    LEGAL: "legal limit",
    BAND_ONLY: "band only",
}
CSV_FIELDS = (
    "team",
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


def build(year: int, data_dir: Path = DATA) -> Sheet:
    manifest = load_manifest(year, data_dir)
    rows, teams = target_inputs(year, manifest, data_dir)
    rules = load_rules(year)
    return Sheet(
        year,
        manifest,
        rules,
        tuple(rows),
        teams,
        {t.team: tuple(team_ceilings(rows, t, rules)) for t in teams},
    )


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
        for i, (r, c) in enumerate(zip(sheet.rows, sheet.ceilings[team.team]), 1):
            writer.writerow(
                [
                    team.team,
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


def _team_section(sheet: Sheet, team: TeamRow) -> list[str]:
    rules = sheet.rules
    size = rules.squad_max - team.open_slots
    pairs = list(zip(sheet.rows, sheet.ceilings[team.team]))
    planned = sorted(
        ((r, c) for r, c in pairs if c.calibrated and c.price is not None),
        key=lambda rc: (-rc[1].price, rc[0].name),
    )
    band_only = sum(1 for _, c in pairs if not c.calibrated and c.price is not None)
    lines = [
        f"### {team.team}",
        "",
        (
            f"Purse {_cr(team.purse)}; squad {size}, so {team.open_slots} open slots "
            f"({team.open_overseas_slots} overseas); must still buy {need(team, rules)}."
        ),
        "",
    ]
    if planned:
        lines += [
            "| Player | Base | Ceiling | Set by | Plan | Market cap | History | Link |",
            "|---|---:|---:|---|---:|---:|---|---|",
        ]
        for r, c in planned:
            lines.append(
                f"| {r.name} | {_cr(r.player.base_price)} | **{_cr(c.price)}** | "
                f"{BOUNDS[c.bound]} | {_cr(c.plan_price)} | {_cr(c.market_cap)} | "
                f"{r.history_status} | {r.link_source} |"
            )
    else:
        lines.append("No calibrated player is worth a bid to this team's plan.")
    lines += [
        "",
        f"Band-only ceilings: {band_only} uncalibrated players (see the player table).",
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
            "- **market cap**: the top of the market's range for him, the larger of the "
            "price band's 90th percentile and the FMV's;"
        ),
        (
            "- **legal limit**: the highest bid the rules allow, keeping the reserve for the "
            "squad's open minimum slots."
        ),
        "",
        (
            "Players with no usable history (`thin_history` or `no_record`) have only a role "
            "prior for value. They are left out of every plan and get a **band-only** "
            "ceiling: the price band's 90th percentile, or the legal limit if lower. No FMV "
            "sets their ceiling."
        ),
        "",
        (
            "A team lists only the calibrated players in its single best plan, one per open "
            "slot. A player outside it has no ceiling for that team: the plan prefers its "
            "targets. If a target goes elsewhere, re-plan; this sheet does not list backups."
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
