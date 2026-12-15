"""The 2026 replay check's mechanics on synthetic lots (no 2026 data)."""

import pytest

from auction.ceiling import replay
from auction.ceiling.inputs import LINKED, NO_RECORD, CeilingInput
from auction.ceiling.replay import Lot, ReplayCheck, actual_run, run_team
from auction.ceiling.report import render
from auction.market.features import PlayerRow, TeamRow
from auction.rules import load_rules
from auction.valuation import evaluate, fmv

RULES = load_rules(2026)  # squad 18-25, b_min 30


def row(pid, value, base, q50, fmv, calibrated=True, cid="auto"):
    return CeilingInput(
        PlayerRow(pid, base, "Batter", False, True, False),
        pid.upper(),
        value,
        (value, value, value),
        (fmv, fmv, fmv),
        (float(base), float(q50), 10_000.0),
        1.0,
        LINKED if calibrated else NO_RECORD,
        "exact" if calibrated else "none",
        calibrated,
        ("c" + pid) if cid == "auto" else cid,
    )


A = row("a", 100, 30, 30, 250)  # sells for 200: only worth it to the plan and FMV
B = row("b", 50, 30, 30, 30)  # sells for 30
LOTS = [Lot(A, 200, "X"), Lot(B, 30, "T")]
REALISED = {"ca": 120, "cb": 10}


def test_the_ceilings_strategy_buys_what_its_plan_prefers():
    run = run_team("ceilings", TeamRow("T", 300, 8, 8), LOTS, RULES, REALISED)
    assert [b.player_id for b in run.buys] == ["a", "b"]
    assert run.points == 130 and run.spend == 230 and run.legal


def test_naive_strategies_and_filler():
    # 16 players: two must still be bought. The band median takes only B.
    team = TeamRow("T", 300, 9, 8)
    band = run_team("band_median", team, LOTS, RULES, REALISED)
    assert [b.player_id for b in band.buys] == ["b"]
    assert band.filler == 1 and band.squad_size == 18 and band.legal
    assert band.purse_left == 300 - 30 - 30
    fmv = run_team("fmv_median", team, LOTS, RULES, REALISED)
    assert [b.player_id for b in fmv.buys] == ["a", "b"]


def test_the_rules_stop_a_purchase():
    # 200 for A would leave 100, less than the 7 x 30 reserve an 11-player squad needs.
    run = run_team("fmv_median", TeamRow("T", 300, 15, 8), LOTS, RULES, REALISED)
    assert [b.player_id for b in run.buys] == ["b"]


def test_an_uncalibrated_or_unlinked_player():
    prior = row("p", 900, 30, 30, 999, calibrated=False, cid=None)
    lots = [Lot(prior, 30, "X")]
    team = TeamRow("T", 300, 8, 8)
    assert run_team("ceilings", team, lots, RULES, REALISED).buys == ()
    fmv = run_team("fmv_median", team, lots, RULES, REALISED)
    assert fmv.unlinked == 1 and fmv.points == 0


def test_actual_run_and_report():
    team = TeamRow("T", 300, 8, 8)
    actual = actual_run(team, LOTS, RULES, REALISED)
    assert [b.player_id for b in actual.buys] == ["b"] and actual.points == 10
    runs = {
        s: run_team(s, team, LOTS, RULES, REALISED)
        for s in ("ceilings", "band_median", "fmv_median")
    }
    runs["actual"] = actual
    text = render(ReplayCheck({"T": runs}, {"form": "linear", "a": 1, "b": 0}, 2))
    assert "Legal squads: 4 of 4 runs." in text
    assert "Ceilings beat band median for 1 of 1 teams" in text
    assert "| T | 130 (2, ₹2.30 Cr) |" in text
    assert "retrospective check" in text


def test_the_replay_fmv_curve_never_sees_the_replayed_prices(monkeypatch):
    # The served FMV curve (data/valuation/verdict.json) is fitted on 2023, 2024
    # and 2026 prices, so a 2026 check that used it would be in-sample. Nothing
    # refuses that once 2026 is recorded: the replay must refit without 2026 and
    # hand that curve, not the served one, to its inputs.
    priced, fitted = [], []

    def pairs(rows, year, kind, data_dir):
        priced.append(year)
        return [(100.0, 50.0, False)]

    def fit(form, players, years):
        fitted.append(tuple(years))
        return fmv.FmvCurve(form, 1.0, 0.5)

    monkeypatch.setattr(evaluate, "sale_pairs", pairs)
    monkeypatch.setattr(fmv, "fit_curve", fit)
    verdict = replay.replay_verdict(rows=[])
    assert priced and replay.YEAR not in priced
    assert fitted and all(replay.YEAR not in years for years in fitted)
    assert (verdict["fmv_curve"]["a"], verdict["fmv_curve"]["b"]) == (1.0, 0.5)

    class Stop(Exception):
        pass

    seen = {}

    def inputs(year, train_years, given, data_dir, rows):
        seen["verdict"] = given
        raise Stop

    monkeypatch.setattr(replay, "recorded_inputs", inputs)
    with pytest.raises(Stop):
        replay.run(rows=[])
    assert seen["verdict"] == verdict


def test_an_unsold_lot_is_never_offered_to_a_replayed_team(monkeypatch):
    # An unsold player has no realised season: a strategy that "bought" him
    # would be scored zero for him, and nobody really paid his price. The
    # replay offers sold lots only. Here U is cheap, valuable and unsold.
    from auction.market.features import Example, MarketYear, Outcome

    unsold = row("u", 500, 30, 30, 500)
    market = MarketYear(
        2026,
        False,
        False,
        True,
        (TeamRow("T", 300, 8, 8),),
        (
            Example(A.player, Outcome(True, 200, "X"), None),
            Example(unsold.player, Outcome(False, None, None), None),
            Example(B.player, Outcome(True, 30, "T"), None),
        ),
    )
    monkeypatch.setattr(
        replay, "replay_verdict", lambda rows, data_dir: {"fmv_curve": {}}
    )
    monkeypatch.setattr(replay, "recorded_inputs", lambda *a: [A, unsold, B])
    monkeypatch.setattr(replay, "load_market_year", lambda year, data_dir: market)
    monkeypatch.setattr(replay, "realised_points", lambda rows, inputs: REALISED)
    check = replay.run(rows=[])
    assert check.lots == 2
    bought = {b.player_id for run in check.runs["T"].values() for b in run.buys}
    assert "u" not in bought and bought
