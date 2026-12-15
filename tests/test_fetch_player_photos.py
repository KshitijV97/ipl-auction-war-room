import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fetch_player_photos.py"
spec = importlib.util.spec_from_file_location("fetch_player_photos", SCRIPT)
photos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(photos)

REVIEWED_YOUTUBE = {"Still images of YouTube videos", photos.REVIEWED}


def test_an_own_work_photo_with_a_named_author_is_kept():
    assert (
        photos.refusal("Dave Morton", {"Files from Dave Morton Flickr stream"}) is None
    )


def test_a_reviewed_youtube_still_from_a_neutral_channel_is_kept():
    assert photos.refusal("BBC News", REVIEWED_YOUTUBE) is None


def test_no_author_is_refused():
    assert photos.refusal("", set())
    assert photos.refusal("Unknown author", set())


def test_team_league_and_broadcaster_authors_are_refused():
    for author in (
        "Kolkata Knight Riders - Official",
        "Tata Ipl 2022",
        "CRICKETNEXT",
        "Rajasthan Royals",
        "@evermorestation on Twitter",
    ):
        assert photos.refusal(author, REVIEWED_YOUTUBE), author


def test_a_youtube_still_without_a_passed_review_is_refused():
    assert photos.refusal("Some Channel", {"Still images of YouTube videos"})
    assert photos.refusal("Some Channel", REVIEWED_YOUTUBE | {"License review needed"})


def test_ipl_inside_a_word_is_not_an_ipl_author():
    assert photos.refusal("Philip Smith", set()) is None
