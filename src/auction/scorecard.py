"""Score the published 2027 predictions against the auction's results.

The predictions are the files published before the auction, never refitted:
the ceiling sheet (``reports/ceilings-2027.csv``: price band, sale chance, FMV,
squad plans) and the buyer forecast (``reports/buyer-forecast-2027.csv``). Each is
checked against the hash recorded here before anything is scored, so a
regenerated sheet cannot be scored by mistake.

The auction tests the market claims (will he sell, for how much, to whom). The
value claims (season points, FMV, ceilings) wait for the season itself.
"""

import csv
import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .rules import RuleSet, load_rules

ROOT = Path(__file__).resolve().parents[2]
AUCTION_START = "2026-12-16T05:30:00Z"  # 11:00 IST
# Every published prediction file, with the commit that last changed it and the
# time that commit reached main; each is before AUCTION_START.
FROZEN = {
    "reports/ceilings-2027.csv": {
        "sha256": "7fed656a8740141c51545ed65a5be9231804deca2cec49c61d3fc733f9ca5b0a",
        "commit": "c82d836",
        "published": "2026-12-14T20:12:32Z (tag m6-freeze)",
    },
    "reports/buyer-forecast-2027.csv": {
        "sha256": "4c4fa8573dfcea3fd436e688b1972d4c9f1cfdd2b20a278bd8c819829ee0f367",
        "commit": "3b371eb",
        "published": "2026-12-15T12:50:39Z (merged to main)",
    },
}
LIKELY = 0.5  # the site's "Likely to sell" chip
SOLD_BINS = ((0.0, 0.1), (0.1, 0.2), (0.2, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 1.0))
EPS = 1e-6


class FrozenFileError(ValueError):
    pass


@dataclass
class Prediction:
    player_id: str
    name: str
    base: int
    overseas: bool
    role: str
    calibrated: bool
    p_sold: float
    band: tuple[int, int, int]
    fmv: int | None
    price_call: int
    buyers: dict[str, float]
    plans: dict[str, tuple[str, int]] = field(
        default_factory=dict
    )  # team: (tier, ceiling)


@dataclass(frozen=True)
class Result:
    player_id: str
    name: str
    sold: bool
    buyer: str
    price: int | None
    base: int


def check_frozen(root: Path = ROOT) -> None:
    """Refuse to score unless every prediction file is byte-for-byte the published one."""
    for rel, record in FROZEN.items():
        digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
        if digest != record["sha256"]:
            raise FrozenFileError(
                f"{rel} is not the file published at {record['commit']}; "
                "score only what was published before the auction"
            )


def price_call(
    base: int,
    band_median: int,
    fmv: int | None,
    market_cap: int,
    rules: RuleSet,
) -> int:
    """The site's headline price: the larger of the band median and the FMV
    median for a calibrated player, laddered down to a legal bid and capped at
    the market cap (scripts/render_predictions_page.py; a test keeps the two equal)."""
    from .ceiling.ilp import ladder

    expect = band_median if fmv is None else max(band_median, fmv)
    bids = ladder(base, expect + 1e-6, rules)
    return min(bids[-1] if bids else base, market_cap)


def load_predictions(root: Path = ROOT, rules: RuleSet | None = None):
    rules = rules or load_rules(2027)
    with open(
        root / "reports/buyer-forecast-2027.csv", newline="", encoding="utf-8"
    ) as f:
        buyer_rows = {r["player_id"]: r for r in csv.DictReader(f)}
    out: dict[str, Prediction] = {}
    with open(root / "reports/ceilings-2027.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid = r["player_id"]
            if pid not in out:
                calibrated = r["calibrated"] == "1"
                band = tuple(int(r[f"band_q{q}_lakh"]) for q in (10, 50, 90))
                fmv = int(r["fmv_q50_lakh"]) if calibrated else None
                base = int(r["base_lakh"])
                teams = [k for k in buyer_rows[pid] if k.isupper() and k.isalpha()]
                out[pid] = Prediction(
                    pid,
                    r["player"],
                    base,
                    r["overseas"] == "1",
                    r["role"],
                    calibrated,
                    float(r["p_sold"]),
                    band,
                    fmv,
                    price_call(base, band[1], fmv, int(r["market_cap_lakh"]), rules),
                    {t: float(buyer_rows[pid][t]) for t in teams},
                )
            if r["tier"] and r["ceiling_lakh"]:
                out[pid].plans[r["team"]] = (r["tier"], int(r["ceiling_lakh"]))
    return out


def load_results(path: Path) -> dict[str, Result]:
    with open(path, newline="", encoding="utf-8") as f:
        return {
            r["player_id"]: Result(
                r["player_id"],
                r["player_name"],
                r["status"] == "SOLD",
                r["buyer"],
                int(r["price_lakh"]) if r["price_lakh"] else None,
                int(r["base_price_lakh"]),
            )
            for r in csv.DictReader(f)
        }


def auc(scores: list[float], labels: list[bool]) -> float:
    """Chance a random sold player had a higher score than a random unsold one."""
    pos = [s for s, y in zip(scores, labels) if y]
    neg = [s for s, y in zip(scores, labels) if not y]
    if not pos or not neg:
        return float("nan")
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def sold_metrics(pairs: list[tuple[float, bool]]) -> dict:
    """P(sold) against outcomes. The constant baseline is the realised sale rate,
    known only afterwards, so beating it is the least a ranking should do."""
    n = len(pairs)
    rate = sum(y for _, y in pairs) / n
    bins = []
    for lo, hi in SOLD_BINS:
        group = [(p, y) for p, y in pairs if lo <= p < hi or (hi == 1.0 and p == 1.0)]
        if group:
            bins.append(
                {
                    "range": (lo, hi),
                    "n": len(group),
                    "mean_p": sum(p for p, _ in group) / len(group),
                    "sold_rate": sum(y for _, y in group) / len(group),
                }
            )
    likely = [y for p, y in pairs if p >= LIKELY]
    return {
        "n": n,
        "sold": sum(y for _, y in pairs),
        "expected": sum(p for p, _ in pairs),
        "brier": sum((p - y) ** 2 for p, y in pairs) / n,
        "brier_constant": sum((rate - y) ** 2 for _, y in pairs) / n,
        "log_loss": -sum(math.log(max(p if y else 1 - p, EPS)) for p, y in pairs) / n,
        "auc": auc([p for p, _ in pairs], [y for _, y in pairs]),
        "bins": bins,
        "likely": len(likely),
        "likely_sold": sum(likely),
    }


def pinball(price: int, base: int, band: tuple[int, int, int]) -> float:
    """Mean pinball loss over the 0.1, 0.5 and 0.9 quantiles, in log(price / base)
    units, as the 2026 backtest measured it."""
    y = math.log(price / base)
    total = 0.0
    for tau, q in zip((0.1, 0.5, 0.9), band):
        diff = y - math.log(q / base)
        total += max(tau * diff, (tau - 1) * diff)
    return total / 3


def _median(values: list[float]) -> float:
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def price_metrics(rows: list[tuple[Prediction, Result]]) -> dict:
    """Band and price call on sold players. "Base price" is the naive call."""
    n = len(rows)

    def errors(call):
        return [abs(math.log(r.price / call(p))) for p, r in rows]

    def within(errs, factor):
        return sum(e <= math.log(factor) + 1e-9 for e in errs) / n

    call_err = errors(lambda p: p.price_call)
    base_err = errors(lambda p: p.base)
    return {
        "n": n,
        "inside": sum(p.band[0] <= r.price <= p.band[2] for p, r in rows) / n,
        "below": sum(r.price < p.band[0] for p, r in rows) / n,
        "above": sum(r.price > p.band[2] for p, r in rows) / n,
        "pinball": sum(pinball(r.price, p.base, p.band) for p, r in rows) / n,
        "at_base": sum(r.price == p.base for p, r in rows),
        "call": {
            "median_factor": math.exp(_median(call_err)),
            "within_1_5": within(call_err, 1.5),
            "within_2": within(call_err, 2),
        },
        "base": {
            "median_factor": math.exp(_median(base_err)),
            "within_1_5": within(base_err, 1.5),
            "within_2": within(base_err, 2),
        },
        "called_total": sum(p.price_call for p, _ in rows),
        "actual_total": sum(r.price for _, r in rows),
    }


def buyer_metrics(rows: list[tuple[Prediction, Result]]) -> dict:
    """Buyer forecast on sold players, against a uniform pick of the ten teams."""
    n = len(rows)
    losses, top1, top3, uniform = [], 0, 0, []
    teams = sorted(rows[0][0].buyers)
    share = {t: [0.0, 0] for t in teams}
    for p, r in rows:
        probs = p.buyers
        losses.append(-math.log(max(probs.get(r.buyer, 0.0), EPS)))
        uniform.append(math.log(len(probs)))
        order = sorted(probs, key=lambda t: (-probs[t], t))
        top1 += order[0] == r.buyer
        top3 += r.buyer in order[:3]
        for t in teams:
            share[t][0] += probs.get(t, 0.0)
        share[r.buyer][1] += 1
    return {
        "n": n,
        "log_loss": sum(losses) / n,
        "log_loss_uniform": sum(uniform) / n,
        "top1": top1 / n,
        "top3": top3 / n,
        "share": {t: (f / n, a / n) for t, (f, a) in share.items()},
    }


def plan_metrics(preds: dict[str, Prediction], results: dict[str, Result]) -> dict:
    """What became of each team's planned targets, and of its actual buys."""
    teams = sorted({t for p in preds.values() for t in p.plans})
    out = {}
    for team in teams:
        tier1 = [p for p in preds.values() if p.plans.get(team, ("",))[0] == "1"]
        buys = [r for r in results.values() if r.sold and r.buyer == team]
        planned = [
            r for r in buys if r.player_id in preds and team in preds[r.player_id].plans
        ]
        over = [r for r in planned if r.price > preds[r.player_id].plans[team][1]]
        out[team] = {
            "tier1": len(tier1),
            "tier1_bought": sum(
                results.get(p.player_id) is not None
                and results[p.player_id].buyer == team
                for p in tier1
            ),
            "buys": len(buys),
            "buys_planned": len(planned),
            "over_ceiling": [
                (r.name, r.price, preds[r.player_id].plans[team][1]) for r in over
            ],
        }
    shared = Counter(
        p.player_id
        for p in preds.values()
        for t, (tier, _) in p.plans.items()
        if tier == "1"
    )
    favourites = []
    for pid, count in shared.most_common():
        if count < 5:
            break
        r = results.get(pid)
        favourites.append(
            (
                preds[pid].name,
                count,
                "withdrawn"
                if r is None
                else (f"{r.buyer} {r.price}" if r.sold else "unsold"),
            )
        )
    return {"teams": out, "favourites": favourites}


def score(root: Path = ROOT) -> dict:
    check_frozen(root)
    preds = load_predictions(root)
    results = load_results(root / "data/2027/sales.csv")
    meta = json.loads((root / "data/2027/results.json").read_text(encoding="utf-8"))
    scored = [pid for pid in preds if pid in results]
    sold = [(preds[pid], results[pid]) for pid in scored if results[pid].sold]
    by_base = {}
    for pid in scored:
        group = by_base.setdefault(preds[pid].base, [0, 0, 0.0])
        group[0] += 1
        group[1] += results[pid].sold
        group[2] += preds[pid].p_sold
    misses = sorted(sold, key=lambda pr: (-pr[1].price / pr[0].price_call, pr[0].name))
    return {
        "pool": len(preds),
        "scored": len(scored),
        "meta": meta,
        "late_sold": [
            (r.name, r.buyer, r.price)
            for r in results.values()
            if r.sold and r.player_id not in preds
        ],
        "sold": sold_metrics(
            [(preds[pid].p_sold, results[pid].sold) for pid in scored]
        ),
        "sold_by_base": dict(sorted(by_base.items())),
        "surprises": {
            "unsold_likely": sorted(
                (preds[pid].name, preds[pid].p_sold)
                for pid in scored
                if not results[pid].sold and preds[pid].p_sold >= LIKELY
            ),
            "sold_unlikely": sorted(
                (preds[pid].name, preds[pid].p_sold, results[pid].price)
                for pid in scored
                if results[pid].sold and preds[pid].p_sold < 0.15
            ),
        },
        "price": price_metrics(sold),
        "under_called": [_miss(p, r) for p, r in misses[:10]],
        "over_called": [_miss(p, r) for p, r in reversed(misses[-10:])],
        "buyer": buyer_metrics(sold),
        "plans": plan_metrics(preds, results),
    }


def _miss(p: Prediction, r: Result) -> dict:
    return {
        "name": p.name,
        "base": p.base,
        "call": p.price_call,
        "band": p.band,
        "calibrated": p.calibrated,
        "buyer": r.buyer,
        "price": r.price,
    }


def cr(lakh: float) -> str:
    return f"₹{lakh / 100:.2f} Cr"


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def render(s: dict) -> str:
    meta, so, pr, bu, pl = s["meta"], s["sold"], s["price"], s["buyer"], s["plans"]
    changes = meta["pool_changes"]
    lines = [
        "# 2027 scorecard: the published predictions against the auction",
        "",
        (
            "The predictions published before the 2027 mini auction (16 December 2026, "
            "11:00 IST), scored against the official results. Nothing was refitted. "
            "The auction settles the market claims: will a player sell, for how much, "
            "and to whom. The value claims (season points, FMV, ceilings) can only be "
            "scored after the IPL 2027 season."
        ),
        "",
        "## Inputs",
        "",
        "| File | Commit | Published |",
        "|---|---|---|",
    ]
    for rel, record in FROZEN.items():
        lines.append(f"| `{rel}` | `{record['commit']}` | {record['published']} |")
    lines += [
        "",
        (
            f"Results: `data/2027/sales.csv` and `data/2027/results.json`, from the "
            f"official iplt20.com feeds, retrieved {meta['retrieved']}. Each prediction "
            "file is checked against its published hash before scoring."
        ),
        "",
        "## Pool",
        "",
        f"{s['pool']} players were listed when the predictions were made; "
        f"{s['scored']} are in the results. "
        f"{len(changes['withdrawn'])} withdrew: "
        + ", ".join(w["player"] for w in changes["withdrawn"])
        + f". {len(changes['added'])} were added after the predictions and have none",
    ]
    if s["late_sold"]:
        lines[-1] += "; sold among them: " + ", ".join(
            f"{n} ({b}, {cr(p)})" for n, b, p in s["late_sold"]
        )
    lines[-1] += "."
    off = {
        t: v
        for t, v in meta["teams"].items()
        if v["starting_purse_lakh"] != v["frozen_starting_purse_lakh"]
    }
    if off:
        lines += [
            "",
            "Starting purses that differ from the pre-auction snapshot the plans used:",
            "",
            "| Team | Snapshot | Actual | Retained, snapshot | Retained, actual |",
            "|---|---:|---:|---:|---:|",
        ]
        for t, v in off.items():
            lines.append(
                f"| {t} | {cr(v['frozen_starting_purse_lakh'])} | "
                f"{cr(v['starting_purse_lakh'])} | {v['frozen_retained']} | {v['retained']} |"
            )
    lines += [
        "",
        "## Sale chance",
        "",
        (
            f"Scored on the {so['n']} listed players in the results; {so['sold']} sold "
            f"against {so['expected']:.1f} expected."
        ),
        "",
        "| Metric | Predictions | Constant rate |",
        "|---|---:|---:|",
        f"| Brier | {so['brier']:.3f} | {so['brier_constant']:.3f} |",
        f"| AUC | {so['auc']:.3f} | 0.500 |",
        f"| Log loss | {so['log_loss']:.3f} | |",
        "",
        (
            "The constant rate is the realised sale rate, known only afterwards. "
            f'"Likely to sell" (chance {LIKELY:.0%} or more): {so["likely_sold"]} of '
            f"{so['likely']} sold."
        ),
        "",
        "| Predicted chance | Players | Mean prediction | Sold |",
        "|---|---:|---:|---:|",
    ]
    for b in so["bins"]:
        lo, hi = b["range"]
        lines.append(
            f"| {lo:.1f} to {hi:.1f} | {b['n']} | {b['mean_p']:.2f} | {b['sold_rate']:.2f} |"
        )
    lines += [
        "",
        "| Base price | Players | Sold | Mean prediction |",
        "|---|---:|---:|---:|",
    ]
    for base, (n, k, total) in s["sold_by_base"].items():
        lines.append(f"| {cr(base)} | {n} | {k} ({k / n:.2f}) | {total / n:.2f} |")
    sur = s["surprises"]
    lines += [
        "",
        "Unsold at a chance of 0.5 or more: "
        + (", ".join(f"{n} ({p:.2f})" for n, p in sur["unsold_likely"]) or "none")
        + ".",
        "",
        "Sold at a chance under 0.15: "
        + (
            ", ".join(f"{n} ({p:.2f}, {cr(v)})" for n, p, v in sur["sold_unlikely"])
            or "none"
        )
        + ".",
        "",
        "## Price",
        "",
        (
            f"Scored on the {pr['n']} sold players who were listed; {pr['at_base']} "
            "went at base price."
        ),
        "",
        (
            "Band (0.1 to 0.9 quantiles; the 2026 backtest scored 0.213 pinball and "
            "92% inside on its baseline):"
        ),
        "",
        "| Inside | Below | Above | Pinball |",
        "|---:|---:|---:|---:|",
        f"| {pct(pr['inside'])} | {pct(pr['below'])} | {pct(pr['above'])} | {pr['pinball']:.3f} |",
        "",
        "Price call (the site's headline price) against simply calling base price:",
        "",
        "| Call | Median error | Within ×1.5 | Within ×2 |",
        "|---|---:|---:|---:|",
    ]
    for label, key in (("Price call", "call"), ("Base price", "base")):
        m = pr[key]
        lines.append(
            f"| {label} | ×{m['median_factor']:.2f} | {pct(m['within_1_5'])} | {pct(m['within_2'])} |"
        )
    lines += [
        "",
        f"Called in total {cr(pr['called_total'])}; paid {cr(pr['actual_total'])}.",
        "",
    ]
    for title, rows in (
        ("Furthest under", s["under_called"]),
        ("Furthest over", s["over_called"]),
    ):
        lines += [
            f"{title} the price call:",
            "",
            "| Player | Base | Call | Band | Paid | Buyer | History |",
            "|---|---:|---:|---|---:|---|---|",
        ]
        for m in rows:
            lo, _mid, hi = m["band"]
            lines.append(
                f"| {m['name']} | {cr(m['base'])} | {cr(m['call'])} | "
                f"{cr(lo)} to {cr(hi)} | {cr(m['price'])} | {m['buyer']} | "
                f"{'calibrated' if m['calibrated'] else 'none usable'} |"
            )
        lines.append("")
    lines += [
        "## Buyer",
        "",
        (
            f"Scored on the {bu['n']} sold players who were listed. The 2026 backtest "
            "scored 2.237 log loss and 45% top 3."
        ),
        "",
        "| Metric | Forecast | Uniform |",
        "|---|---:|---:|",
        f"| Log loss | {bu['log_loss']:.3f} | {bu['log_loss_uniform']:.3f} |",
        f"| Top 1 | {pct(bu['top1'])} | 10% |",
        f"| Top 3 | {pct(bu['top3'])} | 30% |",
        "",
        "| Team | Forecast share | Actual share |",
        "|---|---:|---:|",
    ]
    for t, (f, a) in bu["share"].items():
        lines.append(f"| {t} | {pct(f)} | {pct(a)} |")
    lines += [
        "",
        "## Squad plans",
        "",
        (
            "Whether the plans matched what teams did. Whether the plans were good "
            "buys waits for the season."
        ),
        "",
        "| Team | Tier 1 targets | Tier 1 bought | Buys | Buys in any tier | Paid above own ceiling |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for t, v in pl["teams"].items():
        over = (
            ", ".join(f"{n} ({cr(p)} vs {cr(c)})" for n, p, c in v["over_ceiling"])
            or ""
        )
        lines.append(
            f"| {t} | {v['tier1']} | {v['tier1_bought']} | {v['buys']} | "
            f"{v['buys_planned']} | {over} |"
        )
    lines += [
        "",
        "Tier 1 targets of five or more teams:",
        "",
        "| Player | Teams | Outcome |",
        "|---|---:|---|",
    ]
    for name, count, outcome in pl["favourites"]:
        if outcome not in ("unsold", "withdrawn"):
            team, price = outcome.split()
            outcome = f"{team}, {cr(int(price))}"
        lines.append(f"| {name} | {count} | {outcome} |")
    lines += [
        "",
        "## Not yet scored",
        "",
        (
            "Season points, FMV and the ceilings are claims about the IPL 2027 season. "
            "They are scored after it ends."
        ),
        "",
    ]
    return "\n".join(lines)
