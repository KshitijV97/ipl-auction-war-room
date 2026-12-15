"""The Hindi and Marathi tables in site_text.py must line up with English.

render_predictions_page.py reads every key from TEXT[lang], so a key missing
from one language only shows up as a KeyError when the page is rendered, and a
template that drops or renames a placeholder silently loses a value.
"""

import importlib.util
import string
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "site_text.py"
spec = importlib.util.spec_from_file_location("site_text", SCRIPT)
site_text = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site_text)

EN = site_text.TEXT["en"]
OTHERS = [lang for lang in site_text.LANGS if lang != "en"]


def leaves(value, path=()):
    """Every leaf string in a nested dict/tuple, keyed by its path."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from leaves(inner, path + (key,))
    elif isinstance(value, (list, tuple)):
        for i, inner in enumerate(value):
            yield from leaves(inner, path + (i,))
    else:
        yield path, value


def placeholders(text):
    return {
        field for _, field, _, _ in string.Formatter().parse(text) if field is not None
    }


def test_every_language_has_a_table():
    assert set(site_text.TEXT) == set(site_text.LANGS)
    assert set(site_text.NATIVE) == set(site_text.LANGS)
    assert set(site_text.NUDGE) == set(OTHERS)


@pytest.mark.parametrize("lang", OTHERS)
def test_keys_and_shape_match_english(lang):
    en = dict(leaves(EN))
    other = dict(leaves(site_text.TEXT[lang]))
    assert sorted(map(str, set(en) - set(other))) == [], f"{lang} is missing these"
    assert sorted(map(str, set(other) - set(en))) == [], f"{lang} has extras"
    for path, value in en.items():
        assert type(other[path]) is type(value), f"{lang} {path}: wrong type"


@pytest.mark.parametrize("lang", OTHERS)
def test_templates_keep_the_same_placeholders(lang):
    other = dict(leaves(site_text.TEXT[lang]))
    for path, value in leaves(EN):
        if isinstance(value, str):
            assert placeholders(other[path]) == placeholders(value), f"{lang} {path}"
