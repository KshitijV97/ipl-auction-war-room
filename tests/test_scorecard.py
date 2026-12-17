import csv
import importlib.util
import json
import math
import shutil
from pathlib import Path

import pytest

from auction import scorecard
from auction.scorecard import Prediction, Result

ROOT = Path(__file__).resolve().parents[1]


def _script(name):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pred(
    pid, base=30, band=(30, 30, 300), call=30, p_sold=0.5, buyers=None, plans=None
):
    return Prediction(
        pid,
        f"P{pid}",
        base,
        False,
        "Bowler",
        True,
        p_sold,
        band,
        None,
        call,
        buyers or {"AA": 0.5, "BB": 0.3, "CC": 0.2},
        plans or {},
    )


def _sold(pid, buyer, price, base=30):
    return Result(pid, f"P{pid}", True, buyer, price, base)


def _unsold(pid, base=30):
    return Result(pid, f"P{pid}", False, "", None, base)


def test_the_scored_price_call_is_the_one_the_site_published():
    page = _script("render_predictions_page")
    published, _ = page.load()
    scored = scorecard.load_predictions()
    assert set(published) == set(scored)
    for pid, p in published.items():
        assert scored[pid].price_call == p["expect"], p["name"]


def test_scoring_refuses_a_prediction_file_that_is_not_the_published_one(tmp_path):
    for rel in scorecard.FROZEN:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    scorecard.check_frozen(tmp_path)
    sheet = tmp_path / "reports/ceilings-2027.csv"
    sheet.write_text(sheet.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(scorecard.FrozenFileError, match="not the file published"):
        scorecard.check_frozen(tmp_path)


def test_auc_counts_ties_as_half():
    assert scorecard.auc([0.9, 0.1], [True, False]) == 1.0
    assert scorecard.auc([0.1, 0.9], [True, False]) == 0.0
    assert scorecard.auc([0.5, 0.5], [True, False]) == 0.5
    assert math.isnan(scorecard.auc([0.5], [True]))


def test_sold_metrics_against_the_realised_rate():
    pairs = [(0.8, True), (0.6, False), (0.2, False), (0.1, False)]
    m = scorecard.sold_metrics(pairs)
    assert m["sold"] == 1 and m["expected"] == pytest.approx(1.7)
    assert m["brier"] == pytest.approx((0.04 + 0.36 + 0.04 + 0.01) / 4)
    assert m["brier_constant"] == pytest.approx((0.75**2 + 3 * 0.25**2) / 4)
    assert m["auc"] == 1.0
    assert (m["likely"], m["likely_sold"]) == (2, 1)
    assert sum(b["n"] for b in m["bins"]) == 4


def test_pinball_is_zero_only_when_every_quantile_is_the_price():
    assert scorecard.pinball(60, 30, (60, 60, 60)) == 0.0
    # At the median, each outer quantile is log 2 away and costs 0.1 * log 2.
    loss = scorecard.pinball(60, 30, (30, 60, 120))
    assert loss == pytest.approx((0.1 * math.log(2) + 0.1 * math.log(2)) / 3)


def test_price_metrics_compare_the_call_with_calling_base_price():
    rows = [
        (_pred("1", call=60), _sold("1", "AA", 30)),
        (_pred("2", call=60), _sold("2", "AA", 60)),
        (_pred("3", call=60, band=(30, 30, 300)), _sold("3", "AA", 600)),
    ]
    m = scorecard.price_metrics(rows)
    assert (m["inside"], m["above"], m["below"]) == pytest.approx((2 / 3, 1 / 3, 0))
    assert m["at_base"] == 1
    assert m["call"]["median_factor"] == pytest.approx(2.0)
    assert m["call"]["within_2"] == pytest.approx(2 / 3)
    assert m["base"]["median_factor"] == pytest.approx(2.0)
    assert m["base"]["within_1_5"] == pytest.approx(1 / 3)
    assert (m["called_total"], m["actual_total"]) == (180, 690)


def test_buyer_metrics_break_ties_by_team_code():
    tied = {"BB": 0.4, "AA": 0.4, "CC": 0.2}
    rows = [
        (_pred("1", buyers=tied), _sold("1", "AA", 30)),
        (_pred("2", buyers=tied), _sold("2", "CC", 30)),
    ]
    m = scorecard.buyer_metrics(rows)
    assert m["top1"] == 0.5
    assert m["top3"] == 1.0
    assert m["log_loss"] == pytest.approx(-(math.log(0.4) + math.log(0.2)) / 2)
    assert m["log_loss_uniform"] == pytest.approx(math.log(3))
    assert m["share"]["AA"] == pytest.approx((0.4, 0.5))


def test_plan_metrics_track_targets_and_overpayment():
    preds = {
        "1": _pred("1", plans={t: ("1", 100) for t in ("AA", "BB", "CC", "DD", "EE")}),
        "2": _pred("2", plans={"AA": ("2", 50)}),
        "3": _pred("3"),
    }
    results = {
        "1": _unsold("1"),
        "2": _sold("2", "AA", 80),
        "3": _sold("3", "BB", 30),
    }
    m = scorecard.plan_metrics(preds, results)
    aa = m["teams"]["AA"]
    assert (aa["tier1"], aa["tier1_bought"], aa["buys"], aa["buys_planned"]) == (
        1,
        0,
        1,
        1,
    )
    assert aa["over_ceiling"] == [("P2", 80, 50)]
    assert m["teams"]["BB"]["buys_planned"] == 0
    assert m["favourites"] == [("P1", 5, "unsold")]


def _rows(rel):
    with open(ROOT / rel, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_committed_results_cover_the_pool_and_add_up():
    pool = {r["player_id"] for r in _rows("data/2027/pool.csv")}
    sales = _rows("data/2027/sales.csv")
    meta = json.loads((ROOT / "data/2027/results.json").read_text(encoding="utf-8"))
    ids = [r["player_id"] for r in sales]
    assert len(ids) == len(set(ids))
    withdrawn = {w["player_id"] for w in meta["pool_changes"]["withdrawn"]}
    added = {a["player_id"] for a in meta["pool_changes"]["added"]}
    assert set(ids) | withdrawn == pool | added
    sold = [r for r in sales if r["status"] == "SOLD"]
    assert len(sold) == meta["counts"]["sold"] == 68
    assert sum(int(r["price_lakh"]) for r in sold) == meta["counts"]["spend_lakh"]
    for team, t in meta["teams"].items():
        assert t["spent_lakh"] == sum(
            int(r["price_lakh"]) for r in sold if r["buyer"] == team
        )
        assert t["starting_purse_lakh"] - t["spent_lakh"] == t["remaining_lakh"]


def test_the_results_build_stops_when_the_feed_contradicts_the_pool():
    build = _script("build_2027_results")
    pool = {
        "7": {
            "seq": "3",
            "player_id": "7",
            "player_name": "Some Player",
            "base_price_lakh": "75",
            "origin": "indian",
            "role": "Bowler",
            "capped": "capped",
        }
    }
    feed = {
        "id": "7",
        "displayName": "Some Player",
        "isOverseas": False,
        "basePrice": 1.0,
        "capped": True,
        "role": "Bowler",
        "status": "unsold",
        "serialNo": 3,
    }
    _, problems, _ = build.result_rows([], [feed], pool)
    assert problems == ["Some Player: base price 100 in the results, 75 in the pool"]
    rows, problems, relabelled = build.result_rows(
        [], [dict(feed, basePrice=0.75, role="Batter")], pool
    )
    assert not problems and rows[0]["role"] == "Bowler"
    assert relabelled[0]["results"] == "Batter, capped"
