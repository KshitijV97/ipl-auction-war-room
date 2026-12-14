"""P1-6: the buyer prior recomputed from the live legal state after each purchase."""

import math

import pytest
from market_helpers import player, year

from auction.market import live
from auction.market.buyer import BuyerModel, UniformBuyer, eligible, score
from auction.market.features import PlayerRow, TeamRow, load_target_pool
from auction.rules import load_rules

RULES = load_rules(2027)


def test_the_reserve_rule_removes_a_team_the_snapshot_check_admits():
    # 10 players in the squad: after one more, 7 slots short of 18 need 7 x 30 L.
    team = TeamRow("T0", 300, RULES.squad_max - 10, 3)
    star = player(1, base=100)
    assert eligible(star, team)
    assert not live.can_buy(star, team, RULES)
    assert live.can_buy(player(2, base=30), team, RULES)


def test_a_purchase_updates_only_the_buyer():
    before = (TeamRow("A", 1000, 5, 2), TeamRow("B", 1000, 5, 2))
    after = live.after_purchase(before, "A", player(1, overseas=True), 400)
    assert after[0] == TeamRow("A", 600, 4, 1)
    assert after[1] == before[1]


def test_an_indian_purchase_keeps_the_overseas_slots():
    after = live.after_purchase((TeamRow("A", 1000, 5, 2),), "A", player(1), 100)
    assert after[0] == TeamRow("A", 900, 4, 2)


def test_a_team_that_fills_its_overseas_slots_drops_out_and_the_rest_renormalise():
    state = (
        TeamRow("A", 2000, 5, 1),
        TeamRow("B", 2000, 5, 2),
        TeamRow("C", 2000, 5, 2),
    )
    overseas = player(9, overseas=True)
    opening = live.probabilities(UniformBuyer(), overseas, state, RULES)
    assert set(opening) == {"A", "B", "C"}
    state = live.after_purchase(state, "A", player(1, overseas=True), 200)
    later = live.probabilities(UniformBuyer(), overseas, state, RULES)
    assert set(later) == {"B", "C"}
    assert sum(later.values()) == pytest.approx(1.0)


def test_the_model_is_re_evaluated_on_the_live_state():
    # Richer teams buy more often, so the fitted model prefers purse.
    t = tuple(TeamRow(f"T{i}", 2000 + 1000 * i, 6, 3) for i in range(5))
    rows = [(player(i), True, 100, f"T{4 - (i % 3)}", True) for i in range(40)]
    model = BuyerModel([year(2023, rows, team_rows=t)])
    opening = model.probabilities(player(99), t)
    assert opening["T4"] > opening["T0"]
    state = live.after_purchase(t, "T4", player(1), 5000)
    probs = live.probabilities(model, player(99), state, RULES)
    assert set(probs) == set(opening)
    assert sum(probs.values()) == pytest.approx(1.0)
    # Same eligible set, new state: T4 spent most of its purse and falls back.
    assert probs["T4"] < opening["T4"]


def test_no_legal_buyer_gives_no_probabilities():
    broke = (TeamRow("A", 10, 5, 3),)
    assert live.probabilities(UniformBuyer(), player(1), broke, RULES) == {}


def test_live_scoring_walks_the_sales_in_order():
    # T0 fills its only slot on the first sale, so the second sale is a choice
    # between the other three teams once the state is updated.
    t = (TeamRow("T0", 5000, 1, 3),) + tuple(
        TeamRow(f"T{i}", 5000, 6, 3) for i in (1, 2, 3)
    )
    rows = [(player(1), True, 100, "T0", True), (player(2), True, 100, "T1", True)]
    test = year(2024, rows, team_rows=t)
    n, opening = score(UniformBuyer(), test)
    n_live, scores = live.score(UniformBuyer(), test)
    assert n == n_live == 2
    assert opening["log_loss"] == pytest.approx(math.log(4))
    assert scores["log_loss"] == pytest.approx((math.log(4) + math.log(3)) / 2)


def test_the_2027_worked_sequence_drops_gt_and_rcb_for_matthew_fisher():
    """The decisions doc's sequence, through M5's own state update."""
    pool = load_target_pool(2027)
    fisher = next(p for p in pool.players if p.player_id == "117293")
    assert fisher.overseas and fisher.base_price == 100
    state = pool.teams
    assert all(live.can_buy(fisher, t, RULES) for t in state)

    def overseas_buy(i):
        return PlayerRow(f"x{i}", 200, "Bowler", True, True, False)

    state = live.after_purchase(state, "RCB", overseas_buy(1), 300)
    state = live.after_purchase(state, "GT", overseas_buy(2), 400)
    state = live.after_purchase(state, "GT", overseas_buy(3), 250)
    by_code = {t.team: t for t in state}
    assert (by_code["GT"].purse, by_code["GT"].open_slots) == (225, 1)
    assert by_code["GT"].open_overseas_slots == 0
    assert (by_code["RCB"].purse, by_code["RCB"].open_slots) == (1115, 4)
    assert by_code["RCB"].open_overseas_slots == 0

    probs = live.probabilities(UniformBuyer(), fisher, state, RULES)
    assert set(probs) == {t.team for t in pool.teams} - {"GT", "RCB"}


def test_the_label_does_not_claim_a_live_forecast():
    assert live.LABEL == "pre-auction model, updated for legal state"
