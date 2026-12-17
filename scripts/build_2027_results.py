"""Build the 2027 auction results: data/2027/sales.csv and data/2027/results.json.

    uv run python scripts/build_2027_results.py

Reads the official post-auction files in ``data/raw/2027``:

- ``iplt20_api_sold.json``: iplt20.com /api/bff/auction/2027/sold;
- ``iplt20_api_unsold.json``: iplt20.com /api/bff/auction/2027/unsold, every
  listed player not sold, whether or not he was called;
- ``iplt20_api_teams_final.json``: iplt20.com /api/bff/auction/2027/teams after
  the auction (purse spent, retained spend, final squads).

The frozen pre-auction files (``pool.csv``, ``teams.csv``, ``meta.json``) are
inputs to the published predictions and are never rewritten here. A player in
the pool keeps the pool's role and capped status, so outcomes line up with what
was predicted; the results feed relabels some roles after the auction, and
those differences are listed in ``results.json``. Lot number, name, base price
and nationality must agree with the pool, or the build stops.
"""

import csv
import hashlib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "2027"
OUT = ROOT / "data" / "2027"
RETRIEVED = date(2026, 12, 17)
RAW_FILES = (
    "iplt20_api_sold.json",
    "iplt20_api_unsold.json",
    "iplt20_api_teams_final.json",
)
SALES_COLUMNS = (
    "seq",
    "player_id",
    "player_name",
    "status",
    "buyer",
    "price_lakh",
    "base_price_lakh",
    "origin",
    "role",
    "capped",
)


def lakh(crore: float) -> int:
    return round(crore * 100)


def load(name: str) -> dict:
    return json.loads((RAW / name).read_text(encoding="utf-8"))["data"]


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def result_rows(sold: list[dict], unsold: list[dict], pool: dict[str, dict]):
    """Sales rows, plus what the feed says that the pool does not."""
    problems, relabelled = [], []
    rows = []
    seen = set()
    unlotted = 0
    for status, players in (("SOLD", sold), ("UNSOLD", unsold)):
        for p in players:
            pid = p["id"]
            if pid in seen:
                problems.append(f"{p['displayName']} ({pid}) appears twice")
                continue
            seen.add(pid)
            if p["status"].upper() != status:
                problems.append(f"{p['displayName']}: status {p['status']!r}")
            listed = pool.get(pid)
            origin = "overseas" if p["isOverseas"] else "indian"
            base = lakh(p["basePrice"])
            if listed:
                for field, feed_value, pool_value in (
                    ("name", p["displayName"], listed["player_name"]),
                    ("base price", base, int(listed["base_price_lakh"])),
                    ("origin", origin, listed["origin"]),
                ):
                    if feed_value != pool_value:
                        problems.append(
                            f"{listed['player_name']}: {field} {feed_value!r} "
                            f"in the results, {pool_value!r} in the pool"
                        )
                serial = p.get("serialNo")
                if serial is not None and serial != int(listed["seq"]):
                    problems.append(
                        f"{listed['player_name']}: lot {serial} in the results, "
                        f"{listed['seq']} in the pool"
                    )
                capped = "capped" if p["capped"] else "uncapped"
                if (p["role"], capped) != (listed["role"], listed["capped"]):
                    relabelled.append(
                        {
                            "player_id": pid,
                            "player": listed["player_name"],
                            "pool": f"{listed['role']}, {listed['capped']}",
                            "results": f"{p['role']}, {capped}",
                        }
                    )
                seq, role, capped = int(listed["seq"]), listed["role"], listed["capped"]
            else:
                # A late addition called only in an accelerated round may have no
                # lot number; it gets a synthetic one from 1001, as in 2026.
                seq = p.get("serialNo")
                if seq is None:
                    unlotted += 1
                    seq = 1000 + unlotted
                role = p["role"]
                capped = "capped" if p["capped"] else "uncapped"
            if status == "SOLD":
                if p.get("rtmUsed"):
                    problems.append(f"{p['displayName']}: RTM is not modelled")
                buyer, price = p["soldTeam"]["shortName"], lakh(p["winningBid"])
                if price < base:
                    problems.append(f"{p['displayName']}: sold under base price")
            else:
                buyer, price = "", ""
            rows.append(
                {
                    "seq": seq,
                    "player_id": pid,
                    "player_name": p["displayName"],
                    "status": status,
                    "buyer": buyer,
                    "price_lakh": price,
                    "base_price_lakh": base,
                    "origin": origin,
                    "role": role,
                    "capped": capped,
                }
            )
    seqs = [r["seq"] for r in rows]
    if len(seqs) != len(set(seqs)):
        problems.append("two results share a lot number")
    rows.sort(key=lambda r: r["seq"])
    return rows, problems, relabelled


def team_summary(feed_teams: list[dict], frozen: dict[str, dict], rows: list[dict]):
    """Each team's real starting purse, spend and final squad, from the final feed."""
    out, problems = {}, []
    for t in sorted(feed_teams, key=lambda t: t["shortName"]):
        code = t["shortName"]
        bought = [r for r in rows if r["buyer"] == code]
        spent = sum(r["price_lakh"] for r in bought)
        start = lakh(t["purseTotal"] - t["retainedSpent"])
        remaining = lakh(t["purseRemaining"])
        if start - spent != remaining:
            problems.append(
                f"{code}: starting purse {start} less spend {spent} is not the "
                f"remaining {remaining}"
            )
        if len(bought) != t["playersBought"]:
            problems.append(
                f"{code}: {len(bought)} sold rows, feed says {t['playersBought']}"
            )
        if t["totalPlayers"] > 25 or t["overseas"] > 8:
            problems.append(f"{code}: final squad over the limits")
        # Retained squads changed after the pre-auction snapshot for some teams,
        # so the retained count is derived, and the frozen one kept beside it.
        out[code] = {
            "starting_purse_lakh": start,
            "frozen_starting_purse_lakh": int(frozen[code]["starting_purse"]),
            "retained": t["totalPlayers"] - len(bought),
            "frozen_retained": int(frozen[code]["retained_count"]),
            "spent_lakh": spent,
            "remaining_lakh": remaining,
            "bought": len(bought),
            "squad": t["totalPlayers"],
            "overseas": t["overseas"],
        }
    return out, problems


def main() -> None:
    sold = load("iplt20_api_sold.json")
    unsold = load("iplt20_api_unsold.json")
    final = load("iplt20_api_teams_final.json")
    for name, part in (("sold", sold), ("unsold", unsold), ("teams", final)):
        if part["auctionStatus"] != "completed":
            sys.exit(f"the {name} feed says the auction is {part['auctionStatus']!r}")
    pool = {r["player_id"]: r for r in read_csv(OUT / "pool.csv")}
    frozen = {r["team"]: r for r in read_csv(OUT / "teams.csv")}

    rows, problems, relabelled = result_rows(sold["players"], unsold["players"], pool)
    teams, team_problems = team_summary(final["teams"], frozen, rows)
    problems += team_problems
    if problems:
        sys.exit("results do not add up:\n  " + "\n  ".join(problems))

    with open(OUT / "sales.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, SALES_COLUMNS)
        w.writeheader()
        w.writerows(rows)

    result_ids = {r["player_id"] for r in rows}
    withdrawn = [
        {"player_id": pid, "player": r["player_name"], "seq": int(r["seq"])}
        for pid, r in sorted(pool.items(), key=lambda kv: int(kv[1]["seq"]))
        if pid not in result_ids
    ]
    added = [
        {
            "player_id": r["player_id"],
            "player": r["player_name"],
            "seq": r["seq"],
            "status": r["status"],
        }
        for r in rows
        if r["player_id"] not in pool
    ]
    flagged = [
        p["displayName"]
        for p in unsold["players"]
        if p.get("squadStatus") == "retained"
    ]
    sold_rows = [r for r in rows if r["status"] == "SOLD"]
    results = {
        "year": 2027,
        "auction_date": "2026-12-16",
        "retrieved": RETRIEVED.isoformat(),
        "sources": [
            "sales SOLD rows: iplt20.com /api/bff/auction/2027/sold (official)",
            (
                "sales UNSOLD rows: iplt20.com /api/bff/auction/2027/unsold "
                "(official); every listed player not sold, called or not"
            ),
            (
                "teams: iplt20.com /api/bff/auction/2027/teams after the auction; "
                "starting purse = purseTotal - retainedSpent"
            ),
        ],
        "conventions": [
            (
                "seq is the published lot number (serialNo), not the order players "
                "were called; a late addition with no lot number gets 1001 upward."
            ),
            (
                "Pool players keep the pool's role and capped status; "
                "role_relabelled lists where the results feed differs."
            ),
            "Prices in lakh; 1 crore = 100 lakh.",
        ],
        "counts": {
            "results": len(rows),
            "sold": len(sold_rows),
            "unsold": len(rows) - len(sold_rows),
            "spend_lakh": sum(r["price_lakh"] for r in sold_rows),
        },
        "pool_changes": {"withdrawn": withdrawn, "added": added},
        "unsold_marked_retained": flagged,
        "role_relabelled": relabelled,
        "teams": teams,
        "raw_sha256": {
            f"raw/2027/{name}": hashlib.sha256((RAW / name).read_bytes()).hexdigest()
            for name in RAW_FILES
        },
    }
    (OUT / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {OUT.relative_to(ROOT)}/sales.csv and results.json: "
        f"{len(sold_rows)} sold, {len(rows) - len(sold_rows)} unsold, "
        f"{len(withdrawn)} withdrawn, {len(added)} added"
    )


if __name__ == "__main__":
    main()
