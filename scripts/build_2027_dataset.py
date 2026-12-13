"""Build data/2027, the pre-auction pool and team state for the 2027 Mini Auction.

    uv run --with pdfplumber python scripts/build_2027_dataset.py

Reads the official files in ``data/raw/2027``:

- ``iplt20_api_to_be_auctioned.json``: iplt20.com /api/bff/auction/2027/to-be-auctioned,
  the 282 players going under the hammer, with lot number, set, base price,
  role, nationality and capped status.
- ``iplt20_api_teams.json``: iplt20.com /api/bff/auction/2027/teams, each
  team's remaining purse and retained squad (total and overseas).
- ``iplt20_auction_list.pdf``: the official auction list of 3 December 2026.

Every list row is matched to the feed row with the same serial number, and
the name, nationality, reserve price and capped status must agree; the build
stops on any disagreement rather than guessing.

Writes ``pool.csv`` (no outcome columns: the auction has not happened),
``teams.csv``, ``team_aliases.csv`` and ``meta.json``.
"""

import csv
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "2027"
OUT = ROOT / "data" / "2027"
RETRIEVED = date(2026, 12, 12)
LIST_URL = (
    "https://www.iplt20.com/cms/files/jot2qw8s50z1/1C2rzkzPKzoAooxX6DUxJ2/"
    "98f575a1549feb25c4834476e1cfd4cb/TATA_IPL_2027_Auction_List_3rd_December.pdf"
)
ANNOUNCEMENT = "https://www.iplt20.com/auction/2027/to-be-auctioned"
TEAM_NAMES = {
    "CSK": "Chennai Super Kings",
    "DC": "Delhi Capitals",
    "GT": "Gujarat Titans",
    "KKR": "Kolkata Knight Riders",
    "LSG": "Lucknow Super Giants",
    "MI": "Mumbai Indians",
    "PBKS": "Punjab Kings",
    "RR": "Rajasthan Royals",
    "RCB": "Royal Challengers Bengaluru",
    "SRH": "Sunrisers Hyderabad",
}
POOL_COLUMNS = (
    "seq",
    "set_no",
    "player_id",
    "player_name",
    "base_price_lakh",
    "origin",
    "role",
    "capped",
)


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", text.lower())


def lakh(crore: float) -> int:
    return round(crore * 100)


def load(name: str) -> dict:
    return json.loads((RAW / name).read_text(encoding="utf-8"))["data"]


def list_rows() -> dict[int, dict]:
    import pdfplumber

    rows = {}
    with pdfplumber.open(RAW / "iplt20_auction_list.pdf") as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for r in table:
                    if not (r and r[0] and r[0].strip().isdigit()):
                        continue
                    r = [(c or "").replace("\n", " ").strip() for c in r]
                    rows[int(r[0])] = {
                        "name": " ".join(p for p in (r[3], r[4]) if p),
                        "country": r[5],
                        "status": r[18],
                        "reserve": int(float(r[19])),
                    }
    return rows


def disagreements(listed: dict[int, dict], feed: dict[int, dict]) -> list[str]:
    out = []
    for sr in sorted(set(listed) | set(feed)):
        if sr not in feed:
            out.append(f"list row {sr} has no feed row")
            continue
        if sr not in listed:
            out.append(f"feed serial {sr} has no list row")
            continue
        entry, p = listed[sr], feed[sr]
        if norm(entry["name"]) != norm(p["displayName"]):
            out.append(f"{sr}: name {entry['name']!r} vs {p['displayName']!r}")
        if (entry["country"] == "India") == p["isOverseas"]:
            out.append(f"{sr}: country {entry['country']!r} vs isOverseas")
        if entry["reserve"] != lakh(p["basePrice"]):
            out.append(f"{sr}: reserve {entry['reserve']} vs {p['basePrice']} Cr")
        # "Associate" (an associate-nation player) carries no capped verdict of
        # its own; past feeds recorded these as uncapped unless the player had
        # full-member caps (David Wiese, 2024), so the feed decides.
        if entry["status"] != "Associate" and (
            (entry["status"] == "Uncapped") == p["capped"]
        ):
            out.append(f"{sr}: list {entry['status']!r} vs capped={p['capped']}")
    return out


def main() -> None:
    players = load("iplt20_api_to_be_auctioned.json")["players"]
    teams = load("iplt20_api_teams.json")["teams"]
    feed = {p["serialNo"]: p for p in players}
    if len(feed) != len(players):
        sys.exit("duplicate serial numbers in the feed")
    if any(p["status"] != "to_be_auctioned" for p in players):
        sys.exit("feed has players that are no longer to be auctioned")
    problems = disagreements(list_rows(), feed)
    if problems:
        sys.exit("list and feed disagree:\n  " + "\n  ".join(problems))

    OUT.mkdir(exist_ok=True)
    with open(OUT / "pool.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(POOL_COLUMNS)
        for sr in sorted(feed):
            p = feed[sr]
            w.writerow(
                [
                    sr,
                    p["setNo"],
                    p["id"],
                    p["displayName"],
                    lakh(p["basePrice"]),
                    "overseas" if p["isOverseas"] else "indian",
                    p["role"],
                    "capped" if p["capped"] else "uncapped",
                ]
            )

    with open(OUT / "teams.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "team",
                "starting_purse",
                "retained_count",
                "retained_overseas",
                "published_final_purse",
            ]
        )
        for t in teams:
            if t["playersBought"]:
                sys.exit(f"{t['shortName']} has already bought players")
            w.writerow(
                [
                    t["shortName"],
                    lakh(t["purseRemaining"]),
                    t["totalPlayers"],
                    t["overseas"],
                    "",
                ]
            )

    with open(OUT / "team_aliases.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["alias", "team"])
        for code, name in TEAM_NAMES.items():
            w.writerow([code, code])
            w.writerow([name, code])

    pdf = RAW / "iplt20_auction_list.pdf"
    meta = {
        "year": 2027,
        "auction_type": "mini",
        "pre_auction": True,
        "row_order_is_lot_order": True,
        "pool_is_shortlist": True,
        "shortlist_scope": "official_list",
        "floor_available": False,
        "capped_reliable": True,
        "sources": [
            (
                "pool: iplt20.com /api/bff/auction/2027/to-be-auctioned (official); "
                "seq = serialNo, the published lot order (accelerated rounds and "
                "re-entries on the day are not known in advance)"
            ),
            (
                "pool cross-check: every row of the official auction list PDF "
                "(3 December 2026) agrees with the feed on serial number, name, "
                "nationality, reserve price and capped status (the list's "
                "'Associate' rows, 2 players, take the feed's capped status)"
            ),
            (
                "teams starting_purse, retained_count, retained_overseas: "
                "iplt20.com /api/bff/auction/2027/teams (official purseRemaining, "
                "totalPlayers, overseas); published_final_purse is blank until the "
                "auction is held"
            ),
        ],
        "gaps": [
            (
                "Pre-auction snapshot: there are no outcomes, so this year is a "
                "prediction target, never a training or evaluation year."
            ),
            (
                "Lot order is the published list order; accelerated rounds on the "
                "day will reorder unsold and late-nominated players."
            ),
            (
                "The list can change before 16 December (withdrawals); rebuild and "
                "re-check from a fresh fetch if it does."
            ),
        ],
        "shortlist_source": {
            "url": LIST_URL,
            "announcement": ANNOUNCEMENT,
            "retrieved": RETRIEVED.isoformat(),
            "path": "raw/2027/iplt20_auction_list.pdf",
            "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "counts": {"listed": len(feed)},
        },
        "raw_sha256": {
            f"raw/2027/{name}": hashlib.sha256((RAW / name).read_bytes()).hexdigest()
            for name in ("iplt20_api_teams.json", "iplt20_api_to_be_auctioned.json")
        },
    }
    (OUT / "meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {OUT.relative_to(ROOT)}: {len(feed)} players, {len(teams)} teams")


if __name__ == "__main__":
    main()
