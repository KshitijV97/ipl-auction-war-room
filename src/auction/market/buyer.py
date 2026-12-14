"""Which team buys, given the player sells: a conditional logit over eligible teams.

Eligibility (KTD4) uses the pre-auction snapshot and the player's base price,
never the final price. The baseline is uniform over eligible teams.

``probabilities`` takes an optional ``allowed`` set of team codes. Fitting and
the fold verdicts never pass it. During an auction, ``auction.market.live``
passes the teams the rules engine says can still buy (P1-6).
"""

import math

import numpy as np
from scipy.optimize import minimize

from .features import MarketYear, PlayerRow, TeamRow

EPS = 1e-6
L2 = 1.0
N_FEATURES = 4


def eligible(player: PlayerRow, team: TeamRow) -> bool:
    return (
        team.purse >= player.base_price
        and team.open_slots >= 1
        and (not player.overseas or team.open_overseas_slots >= 1)
    )


def _features(player: PlayerRow, team: TeamRow, mean_purse: float) -> list[float]:
    purse = team.purse / mean_purse
    return [
        purse,
        team.open_slots / 25,
        (team.open_overseas_slots / 8) * float(player.overseas),
        math.log(player.base_price) * purse,
    ]


def _candidates(
    player: PlayerRow, teams: tuple[TeamRow, ...], allowed: set[str] | None
) -> list[TeamRow]:
    if allowed is None:
        return [t for t in teams if eligible(player, t)]
    return [t for t in teams if t.team in allowed]


def _choice_set(
    player: PlayerRow, teams: tuple[TeamRow, ...], allowed: set[str] | None = None
):
    mean_purse = sum(t.purse for t in teams) / len(teams)
    cands = _candidates(player, teams, allowed)
    x = np.array([_features(player, t, mean_purse) for t in cands]).reshape(
        -1, N_FEATURES
    )
    return cands, x


def _softmax(u: np.ndarray) -> np.ndarray:
    e = np.exp(u - u.max())
    return e / e.sum()


class UniformBuyer:
    """Equal probability for every eligible team; the baseline."""

    def __init__(self, train: list[MarketYear] | None = None):
        pass

    def probabilities(
        self,
        player: PlayerRow,
        teams: tuple[TeamRow, ...],
        allowed: set[str] | None = None,
    ) -> dict[str, float]:
        cands = _candidates(player, teams, allowed)
        return {t.team: 1 / len(cands) for t in cands}


class BuyerModel:
    def __init__(self, train: list[MarketYear]):
        sets = []  # (feature matrix, index of the actual buyer)
        for y in train:
            for e in y.sold():
                cands, x = _choice_set(e.player, y.teams)
                codes = [t.team for t in cands]
                if e.outcome.buyer in codes:
                    sets.append((x, codes.index(e.outcome.buyer)))
        if not sets:
            raise ValueError("buyer fit needs sold rows whose buyer was eligible")

        def loss(theta):
            total, grad = 0.5 * L2 * theta @ theta, L2 * theta
            for x, k in sets:
                p = _softmax(x @ theta)
                total -= math.log(max(p[k], EPS))
                grad = grad - x[k] + p @ x
            return total, grad

        self.theta = minimize(loss, np.zeros(N_FEATURES), jac=True, method="L-BFGS-B").x

    def probabilities(
        self,
        player: PlayerRow,
        teams: tuple[TeamRow, ...],
        allowed: set[str] | None = None,
    ) -> dict[str, float]:
        cands, x = _choice_set(player, teams, allowed)
        if not cands:
            return {}
        p = _softmax(x @ self.theta)
        return {t.team: float(v) for t, v in zip(cands, p)}


def score(predictor, test: MarketYear) -> tuple[int, dict[str, float]]:
    losses, hits = [], []
    rows = test.sold()
    for e in rows:
        probs = predictor.probabilities(e.player, test.teams)
        p = probs.get(e.outcome.buyer, 0.0)
        losses.append(-math.log(max(p, EPS)))
        top3 = sorted(probs, key=lambda t: (-probs[t], t))[:3]
        hits.append(e.outcome.buyer in top3)
    return len(rows), {
        "log_loss": float(np.mean(losses)),
        "top3_hit": float(np.mean(hits)),
    }
