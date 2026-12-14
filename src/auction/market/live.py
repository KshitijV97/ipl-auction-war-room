"""The buyer prior during an auction: recomputed from the legal state (P1-6).

The buyer model is fitted on pre-auction snapshots. Here the same fitted model
is evaluated on the teams' state after each purchase (variant C in
docs/plans/2026-12-12-p1-5-p1-6-decisions.md), and the teams it chooses among
are the ones the rules engine says can legally buy at the bid in question.

That differs from ``buyer.eligible`` in one way: ``purchase_check`` also
applies the minimum-remaining-budget reserve, so a team that could pay the bid
but would then be unable to fill its squad is not a buyer.

The weights still describe opening snapshots, so the result is labelled
``LABEL`` and is not a live bidder forecast. M5 also runs with ``UniformBuyer``
as a stress test, because the model's edge over uniform with live eligibility
is small (0.015 and 0.054 log loss in the 2023 and 2024 folds).
"""

import math
from dataclasses import replace

import numpy as np

from ..checks import FAIL, Candidate, TeamState, purchase_check
from ..rules import RuleSet, load_rules
from .buyer import EPS
from .features import MarketYear, PlayerRow, TeamRow

LABEL = "pre-auction model, updated for legal state"


def team_state(team: TeamRow, rules: RuleSet) -> TeamState:
    """The rules engine's view of a team: squad size and overseas count from open slots."""
    return TeamState(
        purse_remaining=team.purse,
        squad_size=rules.squad_max - team.open_slots,
        overseas_count=rules.overseas_cap - team.open_overseas_slots,
    )


def can_buy(
    player: PlayerRow, team: TeamRow, rules: RuleSet, bid: int | None = None
) -> bool:
    """True when no purchase rule fails for this team at ``bid`` (default: base price)."""
    price = player.base_price if bid is None else bid
    cand = Candidate(
        "overseas" if player.overseas else "indian", player.base_price, price
    )
    checks = purchase_check(team_state(team, rules), cand, rules)
    return not any(c.status == FAIL for c in checks)


def after_purchase(
    teams: tuple[TeamRow, ...], buyer: str, player: PlayerRow, price: int
) -> tuple[TeamRow, ...]:
    """The teams after ``buyer`` signs ``player`` at ``price``; other teams are unchanged."""
    return tuple(
        replace(
            t,
            purse=t.purse - price,
            open_slots=t.open_slots - 1,
            open_overseas_slots=t.open_overseas_slots - int(player.overseas),
        )
        if t.team == buyer
        else t
        for t in teams
    )


def probabilities(
    predictor,
    player: PlayerRow,
    teams: tuple[TeamRow, ...],
    rules: RuleSet,
    bid: int | None = None,
) -> dict[str, float]:
    """Buyer probabilities over the teams that can legally buy, from their current state."""
    allowed = {t.team for t in teams if can_buy(player, t, rules, bid)}
    if not allowed:
        return {}
    return predictor.probabilities(player, teams, allowed=allowed)


def score(predictor, test: MarketYear) -> tuple[int, dict[str, float]]:
    """Log loss and top-3 hit rate with the state updated after each sale, in row order.

    Row order is not true lot order in any recorded year, so these are estimates.
    Eligibility is judged at base price, as in the opening-snapshot score.
    """
    rules = load_rules(test.year)
    teams = test.teams
    losses, hits = [], []
    rows = test.sold()
    for e in rows:
        probs = probabilities(predictor, e.player, teams, rules)
        p = probs.get(e.outcome.buyer, 0.0)
        losses.append(-math.log(max(p, EPS)))
        top3 = sorted(probs, key=lambda t: (-probs[t], t))[:3]
        hits.append(e.outcome.buyer in top3)
        teams = after_purchase(teams, e.outcome.buyer, e.player, e.outcome.price)
    return len(rows), {
        "log_loss": float(np.mean(losses)),
        "top3_hit": float(np.mean(hits)),
    }
