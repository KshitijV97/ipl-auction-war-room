"""Markdown report for the 2026 ceiling replay check."""

from ..money import format_cr
from .replay import FMV_YEARS, STRATEGIES, TRAIN_YEARS, YEAR, ReplayCheck

LABELS = {
    "ceilings": "Ceilings",
    "band_median": "Band median",
    "fmv_median": "FMV median",
    "actual": "Real buys",
}


def _years(years) -> str:
    return ", ".join(map(str, years))


def _cell(run) -> str:
    return f"{run.points} ({len(run.buys)}, {format_cr(run.spend)})"


def _wins(check: ReplayCheck, other: str) -> int:
    return sum(
        runs["ceilings"].points > runs[other].points for runs in check.runs.values()
    )


def render(check: ReplayCheck) -> str:
    teams = sorted(check.runs)
    n = len(teams)
    legal = sum(r.legal for runs in check.runs.values() for r in runs.values())
    total_runs = sum(len(runs) for runs in check.runs.values())
    totals = {
        s: sum(check.runs[t][s].points for t in teams) for s in (*STRATEGIES, "actual")
    }
    curve = check.fmv_curve
    lines = [
        f"# Ceiling replay check: {YEAR}",
        "",
        (
            f"A **retrospective check** of the M5 ceiling engine on the {YEAR} auction, not a "
            "holdout. The frozen `m4-freeze` record stays in `data/backtest/2026.json` and "
            "`reports/backtest-2026.md`. These results were inspected after the auction, so "
            "they must not be used to tune the engine."
        ),
        "",
        "## Setup",
        "",
        f"- Market model (price band, P(sold)): fitted on {_years(TRAIN_YEARS)}.",
        f"- Season points: the committed points source, fitted on the seasons before {YEAR}.",
        (
            f"- FMV curve: `{curve['form']}` refitted on the {_years(FMV_YEARS)} auctions only "
            f"(a = {curve['a']}, b = {curve['b']}), because the served curve includes {YEAR} prices."
        ),
        (
            f"- Each team is replayed on its own through the {check.lots} sold lots in "
            "`sales.csv` row order, which is not true lot order. It may buy a player at his "
            "real price if the rules allow. Rivals are not re-simulated."
        ),
        "- Unsold players are left out: they have no realised season to score.",
        (
            "- A squad short of the minimum at the end is filled with filler at the lowest "
            "base price, scoring nothing."
        ),
        (
            f"- Score: realised {YEAR} IPL season points of the players bought. Unlinked "
            "players score nothing."
        ),
        "",
        "Strategies:",
        "",
        (
            "- **Ceilings**: buy when the price is within the market cap and the team's best "
            "plan over the players still to come prefers buying. Never buys an uncalibrated "
            "player."
        ),
        "- **Band median**: buy when the price is at most the price band's median.",
        "- **FMV median**: buy when the price is at most the FMV median.",
        "- **Real buys**: what the team actually bought, for reference.",
        "",
        "## Result",
        "",
        f"- Legal squads: {legal} of {total_runs} runs.",
        (
            f"- Ceilings beat band median for {_wins(check, 'band_median')} of {n} teams, "
            f"and FMV median for {_wins(check, 'fmv_median')} of {n}."
        ),
        "- League total points: "
        + ", ".join(f"{LABELS[s].lower()} {totals[s]}" for s in totals)
        + ".",
        "",
        "Each cell: realised points (players bought, spend).",
        "",
        "| Team | " + " | ".join(LABELS[s] for s in (*STRATEGIES, "actual")) + " |",
        "|---|" + "---:|" * (len(STRATEGIES) + 1),
    ]
    for t in teams:
        runs = check.runs[t]
        lines.append(
            f"| {t} | "
            + " | ".join(_cell(runs[s]) for s in (*STRATEGIES, "actual"))
            + " |"
        )
    illegal = [
        f"{t} {s}" for t in teams for s, r in check.runs[t].items() if not r.legal
    ]
    lines += [
        "",
        "Illegal squads: " + (", ".join(illegal) if illegal else "none") + ".",
        "",
        "## Reading",
        "",
        (
            "One season of realised points is noisy, and a few players decide most cells. "
            "The replay assumes the team could have bought each player at the price he really "
            "went for, and that his season would have been the same in its squad. Treat the "
            "comparison as a sanity check of the engine, not as evidence that its ceilings "
            "are accurate."
        ),
        "",
    ]
    return "\n".join(lines)
