"""M5 ceiling engine: rule edge cases on hand-solved examples (P1-7 exit check)."""

import math
from dataclasses import replace

import pytest

from auction.ceiling.ilp import (
    BAND_ONLY,
    LEGAL,
    MARKET,
    PLAN,
    best_plan,
    ceiling,
    market_cap,
    team_ceilings,
)
from auction.ceiling.inputs import (
    LINKED,
    NO_RECORD,
    THIN_HISTORY,
    CeilingInput,
    history_status,
)
from auction.checks import reachable
from auction.market.features import PlayerRow, TeamRow
from auction.rules import load_rules
from auction.valuation.predict import ValueRow

RULES = load_rules(2027)  # squad 18-25, 8 overseas, b_min 30, steps 5/10/20


def row(
    pid, value, base, q50=None, q90=10_000, overseas=False, calibrated=True, fmv=0.0
):
    """A player whose market cap does not bind unless ``q90`` or ``fmv`` says so.

    Without ``q50`` the band median is out of reach but he never sells, so he
    costs his base price; the cap (band q90 or FMV median) stays slack.
    """
    p_sold = 0.0 if q50 is None else 1.0
    q50 = 10_000 if q50 is None else q50
    return CeilingInput(
        PlayerRow(pid, base, "Batter", overseas, True, False),
        pid,
        value,
        (value, value, value),
        (fmv, fmv, fmv),
        (float(base), float(q50), float(q90)),
        p_sold,
        LINKED if calibrated else NO_RECORD,
        "exact" if calibrated else "none",
        calibrated,
    )


def team(purse, open_slots, open_overseas=8):
    return TeamRow("T", purse, open_slots, open_overseas)


def test_reserve_caps_the_ceiling():
    # 10 players, so 8 must still be bought: after one more, 7 x 30 stays in hand.
    c = ceiling(row("a", 100, 30), [], team(300, 15), RULES)
    assert c.legal_max == 300 - 7 * 30
    assert c.price == 90 and c.plan_price == 90
    assert c.bound == LEGAL and c.calibrated


def test_a_full_squad_or_full_overseas_slots_cannot_bid():
    full = ceiling(row("a", 100, 30), [], team(1000, 0), RULES)
    assert full.price is None and full.legal_max is None
    no_overseas = ceiling(row("o", 100, 30, overseas=True), [], team(1000, 5, 0), RULES)
    assert no_overseas.price is None and no_overseas.legal_max is None


def test_indifference_price_when_the_purse_binds():
    # Two slots, 200 L. Passing on A buys B and C (110 points). Buying A at p
    # leaves 200 - p for one more player: B (60) while p <= 150, else nothing.
    a, b, c = row("a", 100, 100), row("b", 60, 50), row("c", 50, 50)
    t = team(200, 2)
    got = ceiling(a, [b, c], t, RULES)
    assert got.price == 150 and got.legal_max == 200 and got.bound == PLAN
    # Passing on B buys A and C (150). Buying B at p keeps A only while p <= 100.
    assert ceiling(b, [a, c], t, RULES).price == 100


def test_ceilings_lie_on_the_bid_ladder():
    rows = [row("a", 100, 200, 400), row("b", 90, 150, 300), row("c", 30, 30)]
    for got in team_ceilings(rows, team(700, 2), RULES):
        if got.price is not None:
            base = next(
                r for r in rows if r.player_id == got.player_id
            ).player.base_price
            assert reachable(base, got.price, RULES)


def test_team_ceilings_match_the_one_player_call():
    rows = [row("a", 100, 100), row("b", 60, 50), row("c", 50, 50), row("d", 5, 30)]
    t = team(200, 2)
    for i, got in enumerate(team_ceilings(rows, t, RULES)):
        others = rows[:i] + rows[i + 1 :]
        assert got == ceiling(rows[i], others, t, RULES)


def test_a_team_that_must_buy_is_planned_into_a_legal_squad():
    plan = best_plan([row("a", 100, 30, 120)], team(300, 15), RULES)
    assert plan.filler + len(plan.chosen) >= 8
    assert best_plan([], team(200, 15), RULES) is None  # 8 x 30 is more than 200


def test_a_player_worse_than_his_alternative_gets_no_ceiling():
    weak, strong = row("w", 10, 100), row("s", 90, 100)
    assert ceiling(weak, [strong], team(1000, 1), RULES).price is None


def test_an_uncalibrated_row_gets_the_band_only_ceiling():
    r = row("n", 100, 30, 35, 47, calibrated=False, fmv=5000)
    c = ceiling(r, [], team(300, 15), RULES)
    assert c.price == 45  # the band's q90 (47) rounded down to the ladder; FMV ignored
    assert c.plan_price is None and c.market_cap == 45
    assert c.bound == BAND_ONLY and not c.calibrated
    # When the reserve leaves less than the band's q90, the rules bind.
    tight = ceiling(r, [], team(240, 15), RULES)
    assert tight.price == 30 and tight.bound == LEGAL


def test_the_plan_ignores_uncalibrated_rows():
    prior = row("n", 900, 30, calibrated=False)
    assert best_plan([prior], team(1000, 1), RULES).chosen == frozenset()
    real = row("a", 100, 100)
    # Without the prior row as an alternative, A is worth the whole purse.
    assert ceiling(real, [prior], team(1000, 1), RULES).plan_price == 1000


def test_a_calibrated_row_is_capped_at_the_band_q90_or_the_fmv_median():
    r = row("f", 100, 30, 35, 47, fmv=62)
    c = ceiling(r, [], team(300, 15), RULES)
    assert c.market_cap == 60 and c.price == 60 and c.bound == MARKET  # FMV median
    band = ceiling(row("b", 100, 30, 35, 55, fmv=40), [], team(300, 15), RULES)
    assert band.market_cap == 55 and band.bound == MARKET  # band q90 higher
    # The FMV's 90th percentile is not a price range and never raises the cap.
    wide = replace(r, fmv_lakh=(0.0, 62.0, 900.0))
    assert ceiling(wide, [], team(300, 15), RULES).market_cap == 60


def test_a_cap_a_hair_under_a_ladder_price_keeps_that_price():
    # 150 * exp(log 8) is 1199.999... in floating point, not 1200.
    r = row("g", 100, 150, 150, 150 * math.exp(math.log(1200 / 150)) - 1e-9)
    assert market_cap(r, RULES) == 1200


def test_a_slack_purse_runs_the_plan_up_to_the_legal_maximum():
    # One open slot, nothing else worth buying: money left over buys nothing.
    c = ceiling(row("a", 100, 100), [], team(5000, 1), RULES)
    assert c.plan_price == c.legal_max == 5000 and c.bound == LEGAL


def test_expected_cost_weights_the_band_median_by_p_sold():
    r = row("a", 10, 100, 300)
    assert r.expected_cost == 300
    unsure = replace(r, p_sold=0.25)
    assert unsure.expected_cost == pytest.approx(0.25 * 300 + 0.75 * 100)


def test_fmv_prices_the_points_of_a_calibrated_row_only():
    # The served band knows only base price: alone, it prices a 350-point player
    # at his base, the plan fills every slot with cheap stars and the purse never
    # binds (M5: a 25 Cr ceiling for a 75 L player). The FMV median prices points.
    star = row("s", 350, 75, q50=80, fmv=480)
    assert star.market_price == 480 and star.expected_cost == 480
    assert row("c", 50, 75, q50=80, fmv=60).market_price == 80  # band median higher
    # An uncalibrated row's FMV is a role prior and never prices it (P1-5).
    prior = row("p", 350, 75, q50=80, fmv=480, calibrated=False)
    assert prior.market_price == 80


@pytest.mark.parametrize(
    ("cricsheet_id", "no_history", "status"),
    [("x", False, LINKED), ("x", True, THIN_HISTORY), (None, True, NO_RECORD)],
)
def test_history_status(cricsheet_id, no_history, status):
    value = ValueRow(
        "p", "P", cricsheet_id, 0, 0, (0, 0, 0), (0, 0, 0), no_history, "baseline"
    )
    assert history_status(value) == status
