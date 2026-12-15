"""Fetch freely licensed player portraits from Wikimedia Commons for the website.

Only a player whose Wikipedia page describes a cricketer and whose name matches is
used, and only a Commons file under a CC BY, CC BY-SA, CC0 or public-domain licence.
A file is also refused when its rights are doubtful (see `refusal`): no named author;
a team, league, broadcaster or social-media account as the author; or a licence no
one but the uploader has confirmed (a Flickr or YouTube review, or VRT permission). Everyone else is left out and the site shows an
initials avatar instead.

    uv run python scripts/fetch_player_photos.py --out ../auction-war-room-pages

Covers everyone sold at the 2023 to 2026 auctions and the whole 2027 auction pool.
Writes <out>/players/<slug>.<ext> (240px thumbnails) and <out>/photos.json with the
credit line for each file. Re-running skips players already fetched or already missed;
pass --retry-missed to look up the missed ones again, and --recheck to apply the
licence and rights checks again to the photos already kept.
"""

import argparse
import csv
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
YEARS = (2023, 2024, 2025, 2026)
POOL = ROOT / "data" / "2027" / "pool.csv"
# Tried in turn when the bare name lands on someone else or a disambiguation page.
SUFFIXES = (
    "",
    " (cricketer)",
    " (Indian cricketer)",
    " (Australian cricketer)",
    " (English cricketer)",
    " (South African cricketer)",
    " (New Zealand cricketer)",
    " (Sri Lankan cricketer)",
    " (Afghan cricketer)",
    " (West Indian cricketer)",
    " (Bangladeshi cricketer)",
)
WIKI = "https://en.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"
AGENT = "auction-war-room-site/1.0 (open-source IPL auction project)"
OK_LICENCE = re.compile(r"^(CC[ -]BY(?![- ]N[CD])|CC0|Public domain|PD)", re.IGNORECASE)
# Authors whose uploads are rarely theirs to license, or are a team's or the league's
# own media: IPL franchises, the league itself, broadcasters or news channels, and
# photos lifted from a social-media account.
DOUBTFUL_AUTHOR = re.compile(
    r"unknown author|knight riders|super kings|mumbai indians|royal challengers|"
    r"sunrisers|rajasthan royals|delhi capitals|punjab kings|gujarat titans|"
    r"super giants|\bipl\b|indian premier league|bcci|cricketnext|star sports|"
    r"jiocinema|jiostar|twitter|instagram|facebook",
    re.IGNORECASE,
)
# Categories Commons adds once someone other than the uploader has confirmed the
# licence: a bot or reviewer checked the Flickr or YouTube source, or the copyright
# holder's permission is on file with VRT. An "own work" claim alone is not enough.
VERIFIED = (
    "Files from external sources with reviewed licenses",
    "Items with VRTS permission confirmed",
    "Flickr images reviewed by",
    "Flickr images verified by UploadWizard",
)
# Photos refused after looking at them, whatever their licence says.
EXCLUDED = {
    "Karn Sharma": "shows the BCCI crest on the India kit",
    "Mayank Agarwal": "the Commons file does not name the player",
}
PAUSE = 1.0  # Wikimedia asks automated clients to go one request at a time, politely
DOWNLOAD_PAUSE = 1.5  # upload.wikimedia.org throttles harder than the API


def get(url: str, params: dict | None = None) -> bytes:
    """GET with the polite back-off Wikimedia asks for when it answers 429."""
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 5:
                raise
            wait = int(exc.headers.get("Retry-After", 0) or 0) or 5 * 2**attempt
            print(f"  rate limited, waiting {wait}s", file=sys.stderr)
            time.sleep(wait)


def api(url: str, **params) -> dict:
    time.sleep(PAUSE)
    return json.loads(get(url, {"format": "json", **params}))


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z ]", "", re.sub(r"\(.*?\)", "", text.lower())).strip()


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", norm(name)).strip("-")


def names() -> list[str]:
    """Everyone sold at the 2023 to 2026 auctions, plus the whole 2027 auction pool."""
    seen = {}
    for year in YEARS:
        with (ROOT / "data" / str(year) / "sales.csv").open(
            encoding="utf-8", newline=""
        ) as fh:
            for row in csv.DictReader(fh):
                if row["status"] == "SOLD":
                    seen[row["player_name"]] = None
    with POOL.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            seen[row["player_name"]] = None
    return sorted(seen)


def same_person(name: str, title: str) -> bool:
    a, b = norm(name).split(), norm(title).split()
    if not a or not b:
        return False
    return a == b or (a[-1] == b[-1] and a[0][0] == b[0][0])


def is_match(name: str, page: dict | None) -> bool:
    return bool(
        page
        and "cricketer" in page.get("description", "").lower()
        and same_person(name, page["title"])
        and page.get("pageimage")
    )


def search(name: str) -> str | None:
    """Last resort: the top Wikipedia search hit for "<name> cricketer", if it is him."""
    data = api(
        WIKI,
        action="query",
        generator="search",
        gsrsearch=f"{name} cricketer",
        gsrlimit=3,
        prop="pageimages|description",
        piprop="name",
    ).get("query", {})
    pages = sorted(data.get("pages", {}).values(), key=lambda pg: pg.get("index", 99))
    for page in pages:
        # A search hit must carry his exact name: initials alone match too many.
        if is_match(name, page) and norm(name).split() == norm(page["title"]).split():
            return page["pageimage"]
    return None


def lookup(names: list[str]) -> dict[str, str]:
    """Page-image file for each name whose Wikipedia page is that cricketer.

    Names are resolved 50 to a request. A name that lands on a disambiguation page or
    another person is retried with each disambiguating suffix in SUFFIXES, then
    with a search.
    """
    found: dict[str, str] = {}
    pending = list(names)
    for suffix in SUFFIXES:
        titles = {n: f"{n}{suffix}" for n in pending}
        for i in range(0, len(pending), 50):
            chunk = pending[i : i + 50]
            data = api(
                WIKI,
                action="query",
                titles="|".join(titles[n] for n in chunk),
                redirects=1,
                prop="pageimages|description",
                piprop="name",
            ).get("query", {})
            # Map each asked-for title to the page it finally resolved to.
            hop = {
                t["from"]: t["to"]
                for key in ("normalized", "redirects")
                for t in data.get(key, [])
            }
            by_title = {pg["title"]: pg for pg in data.get("pages", {}).values()}
            for n in chunk:
                title = titles[n]
                for _ in range(3):
                    title = hop.get(title, title)
                if is_match(n, by_title.get(title)):
                    found[n] = by_title[title]["pageimage"]
        pending = [n for n in pending if n not in found]
    for n in pending:
        hit = search(n)
        if hit:
            found[n] = hit
    return found


def refusal(artist: str, categories: set[str]) -> str | None:
    """Why a freely licensed file is still not safe to show, or None if it is."""
    if not artist or DOUBTFUL_AUTHOR.search(artist):
        return f"doubtful author: {artist or 'none'}"
    if "License review needed" in categories:
        return "licence not yet reviewed on Commons"
    if not any(c.startswith(VERIFIED) for c in categories):
        return "licence not independently verified on Commons"
    return None


def commons_info(files: list[str]) -> dict[str, dict]:
    """Licence, credit and a 240px thumbnail for each file that lives on Commons.

    A file that `refusal` turns down comes back with only its "refused" reason.
    """
    out = {}
    for i in range(0, len(files), 20):  # 20 keeps every file's categories in one reply
        chunk = files[i : i + 20]
        data = api(
            COMMONS,
            action="query",
            titles="|".join(f"File:{f}" for f in chunk),
            prop="imageinfo|categories",
            iiprop="url|extmetadata|mime",
            iiurlwidth=240,
            cllimit="max",
        )
        for page in data.get("query", {}).get("pages", {}).values():
            info = (page.get("imageinfo") or [None])[0]
            if not info or not info.get("mime", "").startswith("image/"):
                continue
            meta = info["extmetadata"]
            licence = meta.get("LicenseShortName", {}).get("value", "")
            if not OK_LICENCE.match(licence):
                continue
            artist = re.sub(
                r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")
            ).strip()
            half = len(artist) // 2
            if artist and len(artist) % 2 == 0 and artist[:half] == artist[half:]:
                artist = artist[:half]  # some credit fields repeat their text
            key = page["title"].removeprefix("File:").replace(" ", "_")
            categories = {
                c["title"].removeprefix("Category:") for c in page.get("categories", [])
            }
            why = refusal(html.unescape(artist), categories)
            if why:
                out[key] = {"refused": why}
                continue
            out[key] = {
                "thumb": info["thumburl"],
                "page": info["descriptionurl"],
                "licence": licence,
                "artist": html.unescape(artist),
            }
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="the website folder")
    parser.add_argument(
        "--retry-missed",
        action="store_true",
        help="look up again the players an earlier run found no photo for",
    )
    parser.add_argument(
        "--recheck",
        action="store_true",
        help="apply the licence and rights checks again to the photos already kept",
    )
    args = parser.parse_args(argv)
    folder = args.out / "players"
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "photos.json"

    def save() -> None:
        manifest["photos"] = dict(sorted(manifest["photos"].items()))
        manifest["missed"] = sorted(set(manifest["missed"]))
        manifest["refused"] = dict(sorted(manifest["refused"].items()))
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    manifest = (
        json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest_path.exists()
        else {"photos": {}, "missed": []}
    )
    manifest.setdefault("refused", {})

    if args.recheck:
        kept = manifest["photos"]
        files = {
            n: urllib.parse.unquote(e["page"].split("File:")[-1])
            for n, e in kept.items()
        }
        info = commons_info(sorted(set(files.values())))
        for name, file in files.items():
            found = info.get(file) or {
                "refused": "no longer on Commons with a free licence"
            }
            if name in EXCLUDED:
                found = {"refused": EXCLUDED[name]}
            if "refused" in found:
                (args.out / kept.pop(name)["file"]).unlink(missing_ok=True)
                manifest["refused"][name] = found["refused"]
                print(f"  dropped {name}: {found['refused']}", file=sys.stderr)
        save()

    if args.retry_missed:
        manifest["missed"] = []
    todo = [
        n
        for n in names()
        if n not in manifest["photos"]
        and n not in manifest["missed"]
        and n not in manifest["refused"]
    ]
    print(f"{len(todo)} players to look up", file=sys.stderr)
    wanted = lookup(todo)
    manifest["missed"] += [n for n in todo if n not in wanted]
    save()
    # Thumbnails from an earlier run need no second download.
    wanted = {n: f for n, f in wanted.items() if n not in manifest["photos"]}
    info = commons_info(sorted(set(wanted.values())))
    for name, file in wanted.items():
        found = info.get(file)
        if not found:
            manifest["missed"].append(name)
            continue
        if name in EXCLUDED:
            found = {"refused": EXCLUDED[name]}
        if "refused" in found:
            manifest["refused"][name] = found["refused"]
            continue
        ext = Path(urllib.parse.urlparse(found["thumb"]).path).suffix.lower() or ".jpg"
        target = folder / f"{slug(name)}{ext}"
        time.sleep(DOWNLOAD_PAUSE)
        try:
            target.write_bytes(get(found["thumb"]))
        except OSError as exc:  # network or HTTP error: leave it for the next run
            print(f"  could not download {name}: {exc}", file=sys.stderr)
            continue
        manifest["photos"][name] = {
            "file": f"players/{target.name}",
            "artist": found["artist"],
            "licence": found["licence"],
            "page": found["page"],
        }
        save()

    save()
    print(
        f"{len(manifest['photos'])} photos, {len(manifest['missed'])} without, "
        f"{len(manifest['refused'])} refused",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
