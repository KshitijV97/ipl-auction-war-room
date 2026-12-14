"""Coverage and error by history status, role and base-price band (P1-5 readiness note).

For each verdict fold (2023 and 2024), the ceiling inputs are rebuilt as the
fold would see them: the market model trained on the fold's years, and the
FMV curve fitted on the other mini auction only. Scored on sold players:

- FMV hit: the sale price falls inside the FMV 10th to 90th percentile;
- FMV error: median absolute log(price / FMV median); 1.0 is a factor of e;
- band hit: the sale price falls inside the served price band (q10 to q90).

An uncalibrated row's FMV comes from a role prior, so its FMV columns show
what the band-only ceiling avoids.

Run: uv run --extra model python scripts/readiness_coverage.py
"""

import math
import statistics
import sys
from collections import defaultdict

from auction.ceiling.inputs import recorded_inputs
from auction.market.features import DATA, load_market_year
from auction.valuation.evaluate import sale_pairs
from auction.valuation.fmv import auction_liquidity, fit_curve
from auction.valuation.history import load_table
from auction.valuation.predict import VERDICT, choose

FOLDS = {2023: ((2024, 2025), (2024,)), 2024: ((2023, 2025), (2023,))}


def verdict_for(rows, fmv_years):
    import json

    source, served = choose(json.loads(VERDICT.read_text(encoding="utf-8")))
    pairs = [
        (price, points, auction_liquidity(year, DATA))
        for year in fmv_years
        for price, points, no_history in sale_pairs(rows, year, source, DATA)
        if not no_history
    ]
    curve = fit_curve(served.form, pairs, fmv_years)
    return {"served": source, "fmv_curve": curve.to_json()}


def band(base: int) -> str:
    if base <= 30:
        return "₹30 L"
    return "₹40 L to ₹1 Cr" if base <= 100 else "above ₹1 Cr"


def table(title: str, groups: dict[str, list[tuple]], pool: dict[str, int]) -> list:
    lines = [
        f"| {title} | Pool | Sold | FMV hit | FMV error | Band hit |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for key in sorted(pool):
        sold = groups.get(key, [])
        if sold:
            fmv_hit = sum(lo <= p <= hi for p, lo, _, hi, *_ in sold) / len(sold)
            err = statistics.median(
                abs(math.log(p / max(m, 1))) for p, _, m, *_ in sold
            )
            band_hit = sum(blo <= p <= bhi for p, *_, blo, bhi in sold) / len(sold)
            cells = f"{len(sold)} | {fmv_hit:.0%} | {err:.2f} | {band_hit:.0%}"
        else:
            cells = "0 | — | — | —"
        lines.append(f"| {key} | {pool[key]} | {cells} |")
    return lines


def main() -> int:
    rows = load_table()
    out = []
    for year, (market_years, fmv_years) in FOLDS.items():
        inputs = recorded_inputs(
            year, market_years, verdict_for(rows, fmv_years), rows=rows
        )
        by_id = {r.player_id: r for r in inputs}
        sold = {
            e.player.player_id: e.outcome.price for e in load_market_year(year).sold()
        }
        out += [
            (
                f"### {year} fold (market on {', '.join(map(str, market_years))}; "
                f"FMV curve on {', '.join(map(str, fmv_years))})"
            ),
            "",
        ]
        for title, key in (
            ("History", lambda r: r.history_status),
            ("Role", lambda r: r.player.role),
            ("Base price", lambda r: band(r.player.base_price)),
        ):
            pool, groups = defaultdict(int), defaultdict(list)
            for r in by_id.values():
                pool[key(r)] += 1
                if r.player_id in sold:
                    groups[key(r)].append(
                        (
                            sold[r.player_id],
                            *r.fmv_lakh,
                            r.price_lakh[0],
                            r.price_lakh[2],
                        )
                    )
            out += table(title, groups, pool) + [""]
    sys.stdout.write("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
