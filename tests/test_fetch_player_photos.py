import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fetch_player_photos.py"
spec = importlib.util.spec_from_file_location("fetch_player_photos", SCRIPT)
photos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(photos)

FLICKR_OK = {"Flickr images reviewed by FlickreviewR 2"}
YOUTUBE_OK = {
    "Still images of YouTube videos",
    "Files from external sources with reviewed licenses",
}
VRT_OK = {"Items with VRTS permission confirmed"}


def test_a_verified_licence_with_a_named_author_is_kept():
    for categories in (FLICKR_OK, YOUTUBE_OK, VRT_OK):
        assert photos.refusal("Dave Morton", categories) is None, categories


def test_an_own_work_claim_alone_is_refused():
    assert photos.refusal("Some Uploader", {"Self-published work"})
    assert photos.refusal("Some Uploader", set())


def test_no_author_is_refused():
    assert photos.refusal("", FLICKR_OK)
    assert photos.refusal("Unknown author", FLICKR_OK)


def test_team_league_broadcaster_and_social_authors_are_refused():
    for author in (
        "Kolkata Knight Riders - Official",
        "SunrisersIPL",
        "Tata Ipl 2022",
        "CRICKETNEXT",
        "@evermorestation on Twitter",
    ):
        assert photos.refusal(author, YOUTUBE_OK), author


def test_a_youtube_still_without_a_passed_review_is_refused():
    assert photos.refusal("Some Channel", {"Still images of YouTube videos"})
    assert photos.refusal("Some Channel", YOUTUBE_OK | {"License review needed"})


def test_ipl_inside_a_word_is_not_an_ipl_author():
    assert photos.refusal("Philip Smith", FLICKR_OK) is None
