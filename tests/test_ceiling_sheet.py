"""The M6 ceiling sheet's outputs on a synthetic pool (no fitting)."""

import csv
import io

import pytest

from auction.__main__ import gone_list, main, purse_arg
from auction.ceiling.ilp import backup_tiers, ladder
from auction.ceiling.inputs import LINKED, NO_RECORD, CeilingInput
from auction.ceiling.sheet import (
    CSV_FIELDS,
    Sheet,
    _resolve,
    check_state,
    csv_text,
    render,
    resolve_names,
    solve,
)
from auction.market.features import PlayerRow, TeamRow, load_target_pool
from auction.rules import load_rules
from auction.serving import load_manifest

RULES = load_rules(2027)


def row(pid, value, base, q90, overseas=False, calibrated=True):
    return CeilingInput(
        PlayerRow(pid, base, "Batter", overseas, True, False),
        f"Player {pid.upper()}",
        value,
        (value * 0.5, value, value * 1.5),
        (float(base), float(base), float(base)),
        (float(base), float(base), float(q90)),
        0.8,
        LINKED if calibrated else NO_RECORD,
        "exact" if calibrated else "none",
        calibrated,
    )


ROWS = (
    row("a", 300, 200, 900),
    row("b", 200, 100, 400, overseas=True),
    row("c", 50, 30, 60),
    row("d", 0, 75, 300, calibrated=False),
)
TEAMS = (
    TeamRow("RICH", 2_000, 2, 1),  # room for two of the three calibrated players
    TeamRow("FULL", 500, 0, 0),  # squad full: no ceilings at all
)


@pytest.fixture(scope="module")
def sheet():
    return Sheet(
        2027,
        load_manifest(2027),
        RULES,
        ROWS,
        TEAMS,
        *solve(ROWS, TEAMS, RULES),
    )


def test_csv_has_one_row_per_team_and_player(sheet):
    rows = list(csv.DictReader(io.StringIO(csv_text(sheet))))
    assert tuple(rows[0]) == CSV_FIELDS
    assert len(rows) == len(TEAMS) * len(ROWS)
    assert [(r["team"], r["player_id"]) for r in rows[:4]] == [
        ("RICH", "a"),
        ("RICH", "b"),
        ("RICH", "c"),
        ("RICH", "d"),
    ]


def test_every_ceiling_is_on_the_ladder_and_within_its_limits(sheet):
    for ceilings in sheet.ceilings.values():
        for r, c in zip(sheet.rows, ceilings):
            if c.price is None:
                continue
            assert c.price in ladder(r.player.base_price, c.price, RULES)
            assert c.price <= c.market_cap and c.price <= c.legal_max
            if c.calibrated:
                assert c.price <= c.plan_price


def test_a_full_squad_gets_no_ceiling(sheet):
    assert all(c.price is None for c in sheet.ceilings["FULL"])


def test_the_plan_fills_the_open_slots_and_the_uncalibrated_row_is_band_only(sheet):
    by_id = {c.player_id: c for c in sheet.ceilings["RICH"]}
    planned = {pid for pid, c in by_id.items() if c.calibrated and c.price}
    assert planned == {"a", "b"}
    assert by_id["d"].bound == "band_only" and by_id["d"].price == 300  # band q90


def test_render_lists_each_team_and_flags_the_sheet_untested(sheet):
    text = render(sheet)
    assert "**Untested:**" in text
    assert "### RICH" in text and "### FULL" in text
    assert "| Player A |" in text and "| Player B |" in text
    assert "No calibrated player is worth a bid to this team's plan." in text
    assert "4 players: 3 calibrated, 3 linked, 1 no_record." in text


def test_cli_fails_cleanly_without_a_manifest(capsys):
    assert main(["ceiling-sheet", "2099"]) == 1
    assert "serving manifest error" in capsys.readouterr().err


def test_backup_tiers_plan_without_the_earlier_tiers(sheet):
    assert [(t, c.player_id) for t, c in sheet.backups["RICH"]] == [(2, "c")]
    assert sheet.backups["FULL"] == ()
    tier = {r["player_id"]: r["tier"] for r in _csv(sheet) if r["team"] == "RICH"}
    assert tier == {"a": "1", "b": "1", "c": "2", "d": ""}
    assert "Tier 2, if every tier 1 target goes elsewhere:" in render(sheet)


def test_three_tiers_when_the_pool_is_deep_enough():
    pool = [row(p, v, 30, 100) for p, v in zip("abcdefg", (90, 80, 70, 60, 50, 40, 30))]
    tiers = backup_tiers(pool, TeamRow("T", 2_000, 2, 2), RULES)
    assert [(t, c.player_id) for t, c in tiers] == [
        (2, "c"),
        (2, "d"),
        (3, "e"),
        (3, "f"),
    ]


def test_gone_players_resolve_by_id_or_name():
    assert _resolve(ROWS, ["a", " player b "]) == {"a", "b"}
    with pytest.raises(ValueError, match="Nobody is not in the pool"):
        _resolve(ROWS, ["Nobody"])


NAMES = {
    "1": "Allah Mohammad Ghazanfar",
    "2": "Deepak Chahar",
    "3": "Rahul Chahar",
    "4": "Shai Hope",
}


def test_a_unique_last_name_is_enough_but_a_shared_one_is_not():
    assert resolve_names(NAMES, ["ghazanfar", "  shai   HOPE "]) == {
        "1": "Allah Mohammad Ghazanfar",
        "4": "Shai Hope",
    }
    with pytest.raises(
        ValueError, match="Chahar could be any of: Deepak Chahar, Rahul Chahar"
    ):
        resolve_names(NAMES, ["Chahar"])


def test_every_bad_name_is_reported_at_once_with_the_closest_names():
    with pytest.raises(ValueError) as err:
        resolve_names(NAMES, ["Deepak Chahr", "Nobody At All", "Shai Hope"])
    assert "Deepak Chahr is not in the pool (did you mean Deepak Chahar?)" in str(
        err.value
    )
    assert "Nobody At All is not in the pool;" not in str(err.value)
    assert str(err.value).endswith("Nobody At All is not in the pool")


def test_the_2027_pool_resolves_the_names_typed_in_the_rehearsal():
    names = load_target_pool(2027).names
    found = resolve_names(names, ["Ghazanfar", "deepak chahar", "Nissanka"])
    assert sorted(found.values()) == [
        "Allah Mohammad Ghazanfar",
        "Deepak Chahar",
        "Pathum Nissanka",
    ]
    with pytest.raises(ValueError, match="did you mean Deepak Chahar"):
        resolve_names(names, ["Deepak Chahr"])


OPENING = (TeamRow("CSK", 2805, 6, 2), TeamRow("DC", 3950, 9, 4))


def test_a_team_state_is_checked_against_its_opening_state():
    assert check_state(TeamRow("csk", 1305, 3, 1), OPENING, RULES) == TeamRow(
        "CSK", 1305, 3, 1
    )
    with pytest.raises(ValueError, match="unknown team 'XYZ'; use one of CSK, DC"):
        check_state(TeamRow("XYZ", 1305, 3, 1), OPENING, RULES)
    with pytest.raises(ValueError) as err:
        check_state(TeamRow("CSK", 130500, 7, -1), OPENING, RULES)
    text = str(err.value)
    assert "purse 130500 lakh is outside 0 to 2805" in text
    assert "open slots 7 is outside 0 to 6" in text
    assert "open overseas slots -1 is outside 0 to 2" in text


def test_a_purse_below_the_reserve_is_refused():
    # DC with 9 open slots has a squad of 16 and must still buy 2 at 30 lakh.
    assert check_state(TeamRow("DC", 60, 9, 4), OPENING, RULES).purse == 60
    with pytest.raises(
        ValueError, match="cannot cover the 60 lakh reserve for the 2 players"
    ):
        check_state(TeamRow("DC", 50, 9, 4), OPENING, RULES)


def test_a_purse_can_be_typed_in_lakh_or_crore():
    assert purse_arg("1305") == 1305
    assert purse_arg("13.05cr") == 1305
    assert purse_arg(" ₹13.05 Cr ") == 1305
    with pytest.raises(Exception, match="not a purse"):
        purse_arg("13.05")


def test_the_gone_file_adds_one_player_per_line(tmp_path):
    path = tmp_path / "gone.txt"
    path.write_text(
        "Ghazanfar\n\n# sold to DC\nDeepak Chahar  # MI\n", encoding="utf-8"
    )
    assert gone_list("Shai Hope, ", path) == ["Shai Hope", "Ghazanfar", "Deepak Chahar"]
    with pytest.raises(ValueError, match="cannot read the gone file"):
        gone_list("", tmp_path / "missing.txt")


def _csv(sheet):
    return list(csv.DictReader(io.StringIO(csv_text(sheet))))
