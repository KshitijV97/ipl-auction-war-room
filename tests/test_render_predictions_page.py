import importlib.util
from pathlib import Path

from auction.ceiling.ilp import ladder
from auction.rules import load_rules

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "render_predictions_page.py"
spec = importlib.util.spec_from_file_location("render_predictions_page", SCRIPT)
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)


def test_price_call_is_a_legal_bid_within_the_market_cap_and_walk_away():
    # The CSV rounds the FMV to whole lakh, so a price call read back from it
    # must be laddered down and capped at the market cap, or it can land one
    # bid above the walk-away price the sheet laddered from the unrounded value.
    players, _ = page.load()
    rules = load_rules(2027)
    for p in players.values():
        call = p["expect"]
        assert call == p["base"] or call in ladder(p["base"], 10**6, rules), p["name"]
        assert call <= int(p["row"]["market_cap_lakh"]), p["name"]
        # The highest walk-away only: one team's plan can be bound below the
        # market by its purse, and that walk-away may sit under the price call.
        if p["best"]:
            assert call <= p["best"][0], p["name"]
