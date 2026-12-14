"""U3: link auction-pool players to Cricsheet ids (R2, KTD11)."""

from auction.valuation.identity import Person, PoolPlayer, match_players


def people(**rows):
    return {pid: Person(name) for pid, name in rows.items()}


def test_exact_normalised_name_matches_across_accents():
    roster = people(c1="Rachín Ravindra")
    report = match_players(
        [PoolPlayer("p1", "Rachin Ravindra")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {"p1": "c1"}


def test_scorecard_initials_match_a_full_name():
    roster = people(c1="R Ravindra")
    report = match_players(
        [PoolPlayer("p1", "Rachin Ravindra")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {"p1": "c1"}


def test_two_players_sharing_a_loose_key_stay_unmatched():
    roster = people(c1="M Rahman")
    report = match_players(
        [
            PoolPlayer("p1", "Mujeeb Rahman"),
            PoolPlayer("p2", "Mustafizur Rahman"),
        ],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {}


def test_a_loose_match_cannot_reuse_an_exact_players_id():
    roster = people(c1="A Player")
    report = match_players(
        [PoolPlayer("p1", "A Player"), PoolPlayer("p2", "Aarav Player")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {"p1": "c1"}


def test_register_key_is_not_used_for_identity():
    # key_pulse values are small integers that collide with feed ids and point
    # at different people (U3 one-off check), so matching must ignore them.
    roster = people(c1="Some Other Player")
    report = match_players(
        [PoolPlayer("77", "A Totally Different Name")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {}


def test_shared_name_is_not_matched_and_is_listed():
    roster = people(c1="Alex Smith", c2="Alex Smith")
    report = match_players(
        [PoolPlayer("p1", "Alex Smith")],
        roster,
        active_ids={"c1", "c2"},
        overrides={},
    )
    assert report.matched == {}
    assert [u.name for u in report.unmatched] == ["Alex Smith"]


def test_override_wins_over_a_name_match():
    roster = people(c1="Alex Smith", c2="Alex Smith")
    report = match_players(
        [PoolPlayer("p1", "Alex Smith")],
        roster,
        active_ids={"c1", "c2"},
        overrides={"p1": "c2"},
    )
    assert report.matched == {"p1": "c2"}


def test_player_with_no_activity_and_no_name_match_is_unmatched():
    roster = people(c1="Alex Smith")
    report = match_players(
        [PoolPlayer("p1", "Alex Smith")],
        roster,
        active_ids=set(),
        overrides={},
    )
    assert report.matched == {}
    assert report.unmatched[0].player_id == "p1"


def test_rate_counts_matched_share():
    roster = people(c1="A One", c2="B Two")
    report = match_players(
        [PoolPlayer("p1", "A One"), PoolPlayer("p2", "Nobody Here")],
        roster,
        active_ids={"c1", "c2"},
        overrides={},
    )
    assert report.rate == 0.5


def test_alternate_name_links_when_scorecard_initials_collide():
    # Cameron Green: "C Green" and "CJ Green" share the loose key (green, c).
    roster = {
        "c1": Person("C Green", ("Cameron Green",)),
        "c2": Person("CJ Green", ("Chris Green",)),
    }
    report = match_players(
        [PoolPlayer("p1", "Cameron Green")],
        roster,
        active_ids={"c1", "c2"},
        overrides={},
    )
    assert report.matched == {"p1": "c1"}


def test_alternate_name_of_an_inactive_person_is_ignored():
    roster = {"c1": Person("C Green", ("Cameron Green",))}
    report = match_players(
        [PoolPlayer("p1", "Cameron Green")], roster, active_ids=set(), overrides={}
    )
    assert report.matched == {}


def test_alternate_name_shared_by_two_active_people_stays_unmatched():
    roster = {
        "c1": Person("SPD Smith", ("Steve Smith",)),
        "c2": Person("S Smith", ("Steve Smith",)),
    }
    report = match_players(
        [PoolPlayer("p1", "Steve Smith")],
        roster,
        active_ids={"c1", "c2"},
        overrides={},
    )
    assert report.matched == {}


def test_alternate_name_cannot_take_an_id_already_matched_exactly():
    roster = {"c1": Person("Mujeeb Ur Rahman", ("Mujeeb Rahman",))}
    report = match_players(
        [PoolPlayer("p1", "Mujeeb Ur Rahman"), PoolPlayer("p2", "Mujeeb Rahman")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {"p1": "c1"}


def test_two_pool_players_with_one_exact_name_stay_unmatched():
    # 2024: two feed players named Shashank Singh, one Cricsheet person.
    roster = people(c1="Shashank Singh")
    report = match_players(
        [PoolPlayer("p1", "Shashank Singh"), PoolPlayer("p2", "Shashank Singh")],
        roster,
        active_ids={"c1"},
        overrides={},
    )
    assert report.matched == {}


def test_exact_name_cannot_take_an_overridden_id():
    roster = people(c1="Shashank Singh")
    report = match_players(
        [PoolPlayer("p1", "Shashank Singh"), PoolPlayer("p2", "Shashank Singh")],
        roster,
        active_ids={"c1"},
        overrides={"p2": "c1"},
    )
    assert report.matched == {"p2": "c1"}


def test_a_blank_override_leaves_the_player_unlinked():
    roster = people(c1="K Yadav")
    report = match_players(
        [PoolPlayer("p1", "Kuldip Yadav")],
        roster,
        active_ids={"c1"},
        overrides={"p1": ""},
    )
    assert report.matched == {}
    assert report.links[0].source == "none"


def test_an_unmatched_player_keeps_an_earlier_link():
    report = match_players(
        [PoolPlayer("p1", "Ben Stokes")],
        people(c1="BA Stokes"),
        active_ids=set(),  # inactive in the window: no name tier can match
        overrides={},
        carried={"p1": "c1"},
    )
    assert report.matched == {"p1": "c1"}
    assert report.links[0].source == "carried"


def test_a_current_match_beats_an_earlier_link():
    # Abhilash Shetty: the 2025 loose link was a different Shetty
    report = match_players(
        [PoolPlayer("p1", "Abhilash Shetty")],
        people(c1="Abhilash Shetty", c2="A Shetty"),
        active_ids={"c1", "c2"},
        overrides={},
        carried={"p1": "c2"},
    )
    assert report.matched == {"p1": "c1"}
    assert report.links[0].source == "exact"


def test_an_override_beats_an_earlier_link():
    report = match_players(
        [PoolPlayer("p1", "Mangesh Yadav")],
        people(c1="MP Yadav", c2="Mangesh Yadav"),
        active_ids=set(),
        overrides={"p1": "c2"},
        carried={"p1": "c1"},
    )
    assert report.matched == {"p1": "c2"}
    assert report.links[0].source == "override"


def test_an_earlier_link_cannot_take_an_id_matched_this_year():
    report = match_players(
        [PoolPlayer("p1", "Rachin Ravindra"), PoolPlayer("p2", "Old Name")],
        people(c1="Rachin Ravindra"),
        active_ids={"c1"},
        overrides={},
        carried={"p2": "c1"},
    )
    assert report.matched == {"p1": "c1"}


def test_every_link_names_its_source():
    report = match_players(
        [
            PoolPlayer("p1", "Rachin Ravindra"),
            PoolPlayer("p2", "Cameron Green"),
            PoolPlayer("p3", "Ben Stokes"),
            PoolPlayer("p4", "Harshal Patel"),
            PoolPlayer("p5", "Nobody Known"),
        ],
        {
            "c1": Person("Rachin Ravindra"),
            "c2": Person("C Green", ("Cameron Green",)),
            "c3": Person("BA Stokes"),
            "c4": Person("HV Patel"),
        },
        active_ids={"c1", "c2", "c3"},
        overrides={"p4": "c4"},
    )
    assert [link.source for link in report.links] == [
        "exact",
        "alias",
        "initial",
        "override",
        "none",
    ]
