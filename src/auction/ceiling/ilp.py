"""Each team's best squad plan as an integer program, and the bid ceiling it implies.

The program (docs/plans/2026-12-14-m5-ilp-ceilings-plan.md):

    maximise   sum(value_i * x_i)
    subject to sum(cost_i * x_i) + b_min * f <= purse
               need <= sum(x_i) + f <= open slots
               sum(overseas_i * x_i) <= open overseas slots
               x_i in {0, 1}, f a non-negative integer

``f`` is filler: replacement players at the lowest base price with no points.
It puts the minimum-remaining-budget reserve inside the program, so a plan
exists whenever the team can legally fill its squad.

Each team's ceiling for a player is the lowest of three prices, and records
which one set it (``bound``):

- ``plan``: the highest bid at which buying him still leaves a plan at least
  as good as passing (``V_with(p) >= V_without``). Points are the objective
  and money left after the auction buys nothing, so when a team's purse does
  not bind this price runs up to its whole legal maximum;
- ``market``: the larger of the price band's 90th percentile (the top of
  what players at his base price have sold for) and the FMV median (the
  going rate for his predicted points). The band is a distribution of real
  sale prices; the FMV interval is not, so only its median is used: its 90th
  percentile runs about 3x the median (user decision, 14 Dec 2026);
- ``legal``: the highest bid the rules engine allows, reserve included.

An uncalibrated row (no usable history, P1-5) has only a role-prior value, so
the plan never counts it, as a buy or as an alternative. Its ceiling is the
band-only one: the band's 90th percentile or the legal maximum, whichever is
lower (``band_only``). All prices are rounded down to the bid ladder.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from ..market.features import TeamRow
from ..market.live import can_buy
from ..rules import RuleSet
from .inputs import CeilingInput

TOLERANCE = 1e-6  # points; HiGHS solves these small programs to optimality
LADDER_SLACK = 1e-6  # lakh; floating-point slack when rounding a cap down to the ladder
PLAN, MARKET, LEGAL, BAND_ONLY = "plan", "market", "legal", "band_only"


@dataclass(frozen=True)
class Plan:
    value: float
    chosen: frozenset[str]  # player ids
    filler: int


@dataclass(frozen=True)
class Ceiling:
    team: str
    player_id: str
    price: int | None  # lakh; None means do not bid, even at base
    bound: str | None  # plan, market, legal or band_only: which limit set the price
    plan_price: int | None  # the plan's indifference price; None when uncalibrated
    market_cap: int  # band q90, or the larger of it and the FMV median when calibrated
    legal_max: int | None  # the highest legal bid; None when the team cannot buy
    calibrated: bool


def need(team: TeamRow, rules: RuleSet) -> int:
    """Players the team must still buy to reach the minimum squad."""
    return max(0, rules.squad_min - (rules.squad_max - team.open_slots))


def best_plan(
    rows: Sequence[CeilingInput], team: TeamRow, rules: RuleSet
) -> Plan | None:
    """The team's highest-value legal plan from ``rows``, or None when none exists."""
    required = need(team, rules)
    if team.open_slots < required or team.open_slots < 0 or team.purse < 0:
        return None
    # The plan counts calibrated players only; one worth nothing is never
    # better than filler.
    rows = [r for r in rows if r.fmv_calibrated and r.value > 0]
    n = len(rows)
    b_min = rules.min_base_price_lakh
    cost = np.array([r.expected_cost for r in rows] + [b_min])
    ones = np.ones(n + 1)
    overseas = np.array([float(r.player.overseas) for r in rows] + [0.0])
    objective = -np.array([r.value for r in rows] + [0.0])
    constraints = [
        LinearConstraint(cost, -np.inf, team.purse),
        LinearConstraint(ones, required, team.open_slots),
        LinearConstraint(overseas, -np.inf, max(team.open_overseas_slots, 0)),
    ]
    upper = np.ones(n + 1)
    upper[-1] = team.open_slots
    result = milp(
        objective,
        constraints=constraints,
        integrality=np.ones(n + 1),
        bounds=Bounds(np.zeros(n + 1), upper),
        options={"mip_rel_gap": 0.0},
    )
    if result.status != 0:
        return None
    x = np.round(result.x).astype(int)
    return Plan(
        float(-result.fun),
        frozenset(r.player_id for r, take in zip(rows, x[:-1]) if take),
        int(x[-1]),
    )


def after_buying(team: TeamRow, row: CeilingInput, price: int) -> TeamRow:
    return TeamRow(
        team.team,
        team.purse - price,
        team.open_slots - 1,
        team.open_overseas_slots - int(row.player.overseas),
    )


def ladder(base: int, limit: float, rules: RuleSet) -> list[int]:
    """Every bid from base up to ``limit`` that the increments can reach."""
    prices, p = [], base
    while p <= limit:
        prices.append(p)
        p += rules.step_at(p)
    return prices


def _highest(prices: list[int], ok) -> int | None:
    """The highest price for which ``ok`` holds, given it holds up to some point."""
    if not prices or not ok(prices[0]):
        return None
    lo, hi = 0, len(prices) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ok(prices[mid]):
            lo = mid
        else:
            hi = mid - 1
    return prices[lo]


def legal_max(row: CeilingInput, team: TeamRow, rules: RuleSet) -> int | None:
    """The highest bid the rules engine allows this team for this player."""
    prices = ladder(row.player.base_price, team.purse, rules)
    return _highest(prices, lambda p: can_buy(row.player, team, rules, p))


def market_cap(row: CeilingInput, rules: RuleSet) -> int:
    """The top of the market's range, rounded down to the ladder (never below base).

    The larger of the band's 90th percentile and, for a calibrated row, the
    FMV median. Never the FMV's 90th percentile.
    """
    top = float(row.price_lakh[2])
    if row.fmv_calibrated:
        top = max(top, float(row.fmv_lakh[1]))
    # The band is base * exp(log ratio), which can land a hair under a price on
    # the ladder (1199.99... for 1200); do not let that cost a whole step.
    prices = ladder(row.player.base_price, top + LADDER_SLACK, rules)
    return prices[-1] if prices else row.player.base_price


def worth_buying(
    row: CeilingInput,
    price: int,
    others: Sequence[CeilingInput],
    team: TeamRow,
    rules: RuleSet,
    without: Plan | None,
) -> bool:
    """True when buying at ``price`` leaves a plan at least as good as ``without``."""
    if not row.fmv_calibrated or row.value <= 0:
        return False
    rest = best_plan(others, after_buying(team, row, price), rules)
    if rest is None:
        return False
    if without is None:
        return True
    return row.value + rest.value >= without.value - TOLERANCE


def plan_price(
    row: CeilingInput,
    others: Sequence[CeilingInput],
    team: TeamRow,
    rules: RuleSet,
    top: int,
    without: Plan | None,
) -> int | None:
    """The highest legal bid at which the plan still prefers buying (V_with >= V_without)."""
    prices = ladder(row.player.base_price, top, rules)
    return _highest(
        prices, lambda p: worth_buying(row, p, others, team, rules, without)
    )


def ceiling(
    row: CeilingInput,
    others: Sequence[CeilingInput],
    team: TeamRow,
    rules: RuleSet,
    without: Plan | None = None,
    known_without: bool = False,
) -> Ceiling:
    """The team's ceiling for ``row``, with ``others`` as the alternatives.

    ``without`` is the best plan from ``others`` alone; pass it with
    ``known_without=True`` when the caller already has it.
    """
    cap = market_cap(row, rules)
    top = legal_max(row, team, rules)
    if top is None:
        return Ceiling(
            team.team, row.player_id, None, None, None, cap, None, row.fmv_calibrated
        )
    if not row.fmv_calibrated:
        price, _, bound = min((top, 0, LEGAL), (cap, 1, BAND_ONLY))
        return Ceiling(team.team, row.player_id, price, bound, None, cap, top, False)
    if not known_without:
        without = best_plan(others, team, rules)
    planned = plan_price(row, others, team, rules, top, without)
    if planned is None:
        price, bound = None, None
    else:
        # On a tie the harder limit names the bound: legal, then market, then plan.
        price, _, bound = min((top, 0, LEGAL), (cap, 1, MARKET), (planned, 2, PLAN))
    return Ceiling(
        team.team, row.player_id, price, bound, planned, cap, top, row.fmv_calibrated
    )


def team_ceilings(
    rows: Sequence[CeilingInput], team: TeamRow, rules: RuleSet
) -> list[Ceiling]:
    """One team's ceiling for every player in the pool, from its current state.

    For a player outside the team's best plan, the best plan without him is
    that same plan, so only players inside it need a second solve.
    """
    opening = best_plan(rows, team, rules)
    out = []
    for i, row in enumerate(rows):
        others = [*rows[:i], *rows[i + 1 :]]
        if opening is not None and row.player_id not in opening.chosen:
            out.append(ceiling(row, others, team, rules, opening, known_without=True))
        else:
            out.append(ceiling(row, others, team, rules))
    return out


TIERS = 3  # tier 1 is the opening plan; tiers 2 and 3 are backups (user decision, 14 Dec 2026)


def backup_tiers(
    rows: Sequence[CeilingInput], team: TeamRow, rules: RuleSet, tiers: int = TIERS
) -> list[tuple[int, Ceiling]]:
    """The team's backup ceilings, tier by tier, as ``(tier, ceiling)`` pairs.

    Every team values the same players the same way, so the ten opening plans
    overlap and most teams will lose most of their targets. Tier 1 is the
    opening plan (``team_ceilings``). Tier k drops every earlier tier's targets,
    as if rivals had bought them, and plans again from the same team state: its
    calibrated players with a ceiling are that tier. Stops early when a tier
    has no target.
    """
    out: list[tuple[int, Ceiling]] = []
    gone: set[str] = set()
    for tier in range(1, tiers + 1):
        rest = [r for r in rows if r.player_id not in gone]
        plan = best_plan(rest, team, rules)
        if plan is None or not plan.chosen:
            break
        if tier > 1:
            out += [
                (tier, c)
                for c in team_ceilings(rest, team, rules)
                if c.calibrated and c.price is not None
            ]
        gone |= plan.chosen
    return out
