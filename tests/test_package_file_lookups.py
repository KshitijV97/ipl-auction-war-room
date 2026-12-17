"""Every file the package finds relative to its own source is a deliberate choice.

An installed wheel holds only ``src/auction`` (plus ``rules/``, shipped as
``auction/_rules``), so a file found by walking up from ``__file__`` exists only in
a checkout. The pre-M5 gate (P0-3) decided which inputs ship in the wheel (the
rule files) and which stay checkout inputs (everything under ``data/``). A new
lookup has to make the same choice; ``scripts/wheel_smoke.sh`` covers the files
that ship.
"""

from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "auction"

# module -> (number of __file__ lookups, why they are allowed)
ALLOWED = {
    "rules.py": (1, "rule files: the bundled auction/_rules, else the checkout"),
    "scorecard.py": (
        1,
        "reports/ and data/2027: checkout inputs, scored in a checkout",
    ),
    "serving.py": (1, "data/serving and pinned inputs: checkout input"),
    "backtest/record.py": (1, "data/backtest: checkout input"),
    "market/features.py": (1, "data/<year>: checkout input"),
    "valuation/holdout.py": (1, "data/backtest: checkout input"),
    "valuation/history.py": (1, "data/valuation: checkout input"),
    "valuation/identity.py": (1, "data/valuation: checkout input"),
}


def _lookups() -> dict[str, int]:
    found = {}
    for path in sorted(SRC.rglob("*.py")):
        count = path.read_text(encoding="utf-8").count("__file__")
        if count:
            found[path.relative_to(SRC).as_posix()] = count
    return found


def test_file_relative_lookups_are_deliberate():
    found = _lookups()
    expected = {module: count for module, (count, _) in ALLOWED.items()}
    new = {m: n for m, n in found.items() if n > expected.get(m, 0)}
    assert not new, (
        f"New file lookups relative to the source tree in {new}. An installed "
        "wheel has no checkout around it, so the file will be missing there. "
        "Either ship it in the package (pyproject.toml force-include, as rules/ is) "
        "and load it in scripts/wheel_smoke.sh, or read it from data/ as a "
        "checkout input. Then record the module and its reason in ALLOWED."
    )
    stale = sorted(m for m in expected if found.get(m, 0) < expected[m])
    assert not stale, f"Lookups removed from {stale}: lower their counts in ALLOWED."
