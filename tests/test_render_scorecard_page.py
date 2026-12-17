import importlib.util
import re
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


page = _load("render_scorecard_page")


@pytest.fixture(scope="module")
def scored():
    from auction.scorecard import score

    return score()


@pytest.fixture(scope="module")
def text(scored):
    return page.render(scored)


def test_the_page_shows_the_scorecard_numbers(text, scored):
    assert f"{scored['sold']['sold']} <small>(we expected 71)</small>" in text
    assert f"{round(scored['price']['inside'] * 100)}%" in text
    for miss in scored["under_called"]:
        assert miss["name"] in text


def test_the_page_says_its_causes_are_hypotheses_and_carries_the_disclaimer(text):
    assert "best explanations so far, not proof" in text
    assert "not affiliated with or endorsed by the IPL" in text
    assert "<img" not in text  # no photos or logos on this page


def test_every_generated_page_links_the_scorecard():
    # The pages that share a nav must agree, or the scorecard is only reachable
    # from some of them.
    predictions = _load("render_predictions_page")
    sources = [
        predictions.render(lang=lang, root="" if lang == "en" else "../")
        for lang in ("en", "hi", "mr")
    ]
    sources += [
        (SCRIPTS / "render_learning_page.py").read_text(encoding="utf-8"),
        (SCRIPTS / "render_ceiling_page.py").read_text(encoding="utf-8"),
    ]
    for source in sources:
        nav = re.search(r'<nav aria-label="Site">(.*?)</nav>', source, re.DOTALL).group(
            1
        )
        assert page.PAGE in nav
