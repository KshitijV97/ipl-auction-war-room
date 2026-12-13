"""The 2027 serving manifest: the documented recipe must be the executed one."""

from dataclasses import replace
from pathlib import Path

import pytest
from market_helpers import player, teams

from auction import serving
from auction.backtest import record
from auction.market import predict as market_predict
from auction.market.buyer import BuyerModel
from auction.valuation import predict as valuation_predict

COMPONENTS = ("price", "buyer", "p_sold", "points", "fmv")
REAL_RECORD = Path(__file__).resolve().parents[1] / "data" / "backtest" / "2026.json"


@pytest.fixture
def recorded(monkeypatch):
    """Serving 2027 fits on 2026, which the committed record admits (conftest hides it)."""
    monkeypatch.setattr(record, "RECORD", REAL_RECORD)


@pytest.fixture(scope="module")
def manifest():
    return serving.load_manifest(2027)


def test_committed_2027_manifest_matches_code_verdicts_and_inputs(manifest):
    assert serving.problems(manifest) == []


def test_2027_recipe_includes_2026_deliberately(manifest):
    for name in ("price", "buyer", "p_sold", "points"):
        assert manifest.years(name) == (2023, 2024, 2025, 2026)
    assert manifest.years("fmv") == (2023, 2024, 2026)
    assert manifest.components["p_sold"].population == "shortlist"


def test_dry_run_reports_every_components_years_and_passes_with_the_2027_pool(manifest):
    text, code = serving.dry_run(2027)
    for name in COMPONENTS:
        years = ", ".join(map(str, manifest.years(name)))
        assert f"| {name} | {years} |" in text
    assert "Recipe check: ok" in text
    assert "Target inputs: present" in text
    assert code == 0


def test_a_target_without_its_pool_is_refused(manifest, tmp_path):
    (tmp_path / "2027").mkdir()
    (tmp_path / "2027" / "sales.csv").write_text("seq\n")  # outcomes, not a pool
    missing = serving.target_input_problems(manifest, tmp_path)
    assert "data/2027/pool.csv is missing" in missing
    assert "data/2027/teams.csv is missing" in missing


def test_a_missing_manifest_fails_clearly():
    with pytest.raises(serving.ManifestError, match="no serving manifest for 2031"):
        serving.load_manifest(2031)


def _with(manifest, name, **fields):
    components = dict(manifest.components)
    components[name] = replace(components[name], **fields)
    return replace(manifest, components=components)


def test_a_recipe_that_differs_from_what_is_served_fails(manifest):
    assert any(
        "price predictor" in p
        for p in serving.problems(_with(manifest, "price", predictor="PriceModel"))
    )
    assert any(
        "fmv train_years" in p
        for p in serving.problems(_with(manifest, "fmv", train_years=(2023, 2024)))
    )
    assert any(
        "population" in p
        for p in serving.problems(_with(manifest, "p_sold", population="feed_pool"))
    )
    assert any(
        "not before 2027" in p
        for p in serving.problems(_with(manifest, "buyer", train_years=(2026, 2027)))
    )
    assert any(
        "auction_types" in p
        for p in serving.problems(_with(manifest, "price", auction_types=("mini",)))
    )


def test_a_changed_input_fails_the_check(manifest):
    inputs = dict(manifest.inputs)
    inputs["data/2026/sales.csv"] = "0" * 64
    found = serving.problems(replace(manifest, inputs=inputs))
    assert found == ["input data/2026/sales.csv changed since it was pinned"]
    with pytest.raises(serving.ManifestError):
        serving.check(replace(manifest, inputs=inputs))


def test_market_predict_fits_each_component_on_its_manifest_years(
    manifest, monkeypatch, recorded
):
    seen = {}

    class Buyer(BuyerModel):
        def __init__(self, train):
            seen["buyer"] = tuple(y.year for y in train)
            super().__init__(train)

    def recorder(name, cls):
        class Recorded(cls):
            def __init__(self, train):
                seen[name] = tuple(y.year for y in train)
                super().__init__(train)

        Recorded.__name__ = cls.__name__
        return lambda data_dir=None: Recorded

    monkeypatch.setattr(market_predict, "BuyerModel", Buyer)
    monkeypatch.setattr(
        market_predict, "chosen_price", recorder("price", market_predict.chosen_price())
    )
    monkeypatch.setattr(
        market_predict, "chosen_sold", recorder("p_sold", market_predict.chosen_sold())
    )
    custom = _with(manifest, "buyer", train_years=(2024, 2026), auction_types=("mini",))
    out = market_predict.predict(
        [player(1, 50)], [True], teams(10), train_years=(2023,), manifest=custom
    )
    assert seen == {
        "price": (2023, 2024, 2025, 2026),
        "buyer": (2024, 2026),
        "p_sold": (2023, 2024, 2025, 2026),
    }
    assert out[0].p_sold_scope == "shortlist"


def test_value_pool_trains_on_the_manifest_seasons(manifest, monkeypatch, recorded):
    seen = []

    class Stop(Exception):
        pass

    monkeypatch.setattr(
        valuation_predict,
        "link_year",
        lambda y, *a, **k: seen.append(y) or type("L", (), {"matched": {}})(),
    )
    monkeypatch.setattr(valuation_predict, "build_season", lambda *a, **k: None)
    monkeypatch.setattr(valuation_predict, "sold_player_ids", lambda *a, **k: set())

    def stop(*a, **k):
        raise Stop

    monkeypatch.setattr(valuation_predict, "_link", stop)
    with pytest.raises(Stop):
        valuation_predict.value_pool(
            2027, [], rows=[], liquidity=100.0, manifest=manifest
        )
    assert tuple(seen) == manifest.years("points")


def test_value_pool_refuses_a_manifest_for_another_auction(manifest):
    with pytest.raises(ValueError, match="manifest is for 2027, not 2026"):
        valuation_predict.value_pool(2026, [], rows=[], manifest=manifest)


def test_the_2027_pool_serves_end_to_end(manifest, recorded):
    from auction.market.features import load_target_pool

    pool = load_target_pool(2027)
    out = market_predict.predict(
        list(pool.players), [True] * len(pool.players), pool.teams, manifest=manifest
    )
    assert len(out) == len(pool.players) == 282
    for p in out:
        assert p.p_sold_scope == "shortlist" and 0 < p.p_sold < 1
        assert set(p.buyer) == {t.team for t in pool.teams}
        assert sum(p.buyer.values()) == pytest.approx(1.0)
