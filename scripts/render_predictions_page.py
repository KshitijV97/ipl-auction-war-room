"""Render the site's fan-facing 2027 predictions page: one card per listed player.

Reads only committed files, so the page cannot drift from the frozen sheet:

- ``reports/ceilings-2027.csv``: per player, the price band, P(sold), predicted
  season points and FMV; per team, the tier and ceiling;
- ``reports/buyer-forecast-2027.csv``: per player, each team's chance of being
  the buyer if he sells;
- ``data/2027/pool.csv`` and ``teams.csv``: lot order, set and team state.

Usage: python scripts/render_predictions_page.py --out ../auction-war-room-pages/ipl-2027-predictions.html
"""

import argparse
import csv
import html
import json
from pathlib import Path

from auction.ceiling.ilp import ladder
from auction.rules import load_rules

ROOT = Path(__file__).resolve().parents[1]
CEILINGS = ROOT / "reports" / "ceilings-2027.csv"
BUYERS = ROOT / "reports" / "buyer-forecast-2027.csv"
POOL = ROOT / "data" / "2027" / "pool.csv"
TEAMS = ROOT / "data" / "2027" / "teams.csv"
SITE = "https://kshitijv97.github.io/ipl-auction-war-room/"
REPO = "https://github.com/KshitijV97/ipl-auction-war-room/blob/main/"
PAGE = "ipl-2027-predictions.html"
UPDATED = "14 December 2026"
FIRST_SHOWN = 48  # cards shown before "Show all"

# Franchise colours [background, text], as on the results page (results.js).
COLOURS = {
    "CSK": ("#f9cd05", "#1a1a1a"),
    "MI": ("#004ba0", "#fff"),
    "RCB": ("#c4161c", "#fff"),
    "KKR": ("#3a225d", "#fff"),
    "DC": ("#17479e", "#fff"),
    "SRH": ("#d9480f", "#fff"),
    "RR": ("#b4145a", "#fff"),
    "PBKS": ("#b3122a", "#fff"),
    "GT": ("#1c2c5b", "#fff"),
    "LSG": ("#0b6fb0", "#fff"),
}
ROLE = {
    "Batter": ("Batter", "chip--bat", "bat"),
    "Bowler": ("Bowler", "chip--bowl", "bowl"),
    "All-Rounder": ("All-rounder", "chip--all", "all"),
    "Wicketkeeper": ("Keeper", "chip--keep", "keep"),
}
TITLE = (
    "IPL 2027 Auction Predictions: Price, Chance to Sell and Likely Buyers "
    "for All 282 Players | IPL Auction War Room"
)
DESCRIPTION = (
    "Predictions for every player at the IPL 2027 Mini Auction on 16 December "
    "2026: the chance he sells, the price players like him fetch, which teams' "
    "plans want him and who is likely to buy. Open data, scored after the auction."
)


def esc(text) -> str:
    return html.escape(str(text))


def money(lakh: int) -> str:
    """₹30 L below a crore, ₹5.75 Cr from a crore up; never broken across lines."""
    if lakh < 100:
        return f"₹{lakh}&nbsp;L"
    return f"₹{lakh / 100:.2f}&nbsp;Cr"


def initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p[:1].isalpha()]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def team_tag(code: str) -> str:
    bg, fg = COLOURS.get(code, ("#52506b", "#fff"))
    return f'<span class="teamtag" style="--tc:{bg};--tf:{fg}">{esc(code)}</span>'


def load():
    with open(POOL, newline="", encoding="utf-8") as f:
        pool = {r["player_id"]: r for r in csv.DictReader(f)}
    with open(CEILINGS, newline="", encoding="utf-8") as f:
        sheet = list(csv.DictReader(f))
    with open(BUYERS, newline="", encoding="utf-8") as f:
        buyers = {r["player_id"]: r for r in csv.DictReader(f)}
    with open(TEAMS, newline="", encoding="utf-8") as f:
        teams = list(csv.DictReader(f))
    players = {}
    for r in sheet:
        p = players.setdefault(
            r["player_id"],
            {"row": r, "pool": pool[r["player_id"]], "tier1": [], "ceilings": {}},
        )
        if r["tier"] == "1":
            p["tier1"].append(r["team"])
        if r["tier"] and r["ceiling_lakh"]:
            p["ceilings"][r["team"]] = int(r["ceiling_lakh"])
    rules = load_rules(2027)
    for pid, p in players.items():
        r = p["row"]
        top = max(p["ceilings"].values(), default=None)
        p["best"] = (
            None
            if top is None
            else (top, sorted(t for t, c in p["ceilings"].items() if c == top))
        )
        p["id"] = pid
        p["name"] = r["player"]
        p["lot"] = int(p["pool"]["seq"])
        p["set"] = int(p["pool"]["set_no"])
        p["base"] = int(r["base_lakh"])
        p["overseas"] = r["overseas"] == "1"
        p["capped"] = p["pool"]["capped"] == "capped"
        p["role"] = r["role"]
        p["calibrated"] = r["calibrated"] == "1"
        p["sell"] = float(r["p_sold"]) if r["p_sold"] else None
        band = tuple(int(r[f"band_q{q}_lakh"]) for q in (10, 50, 90))
        p["band"] = band
        p["fmv"] = int(r["fmv_q50_lakh"]) if p["calibrated"] else None
        # The price the squad plans expect a sale to cost (inputs.market_price),
        # rounded down to a legal bid, as the walk-away prices are.
        expect = max(band[1], p["fmv"]) if p["calibrated"] else band[1]
        bids = ladder(p["base"], expect + 1e-6, rules)
        expect = bids[-1] if bids else p["base"]
        # The CSV rounds the FMV to whole lakh, which can lift it onto the next
        # bid; the sheet's market cap was laddered from the unrounded value.
        p["expect"] = min(expect, int(r["market_cap_lakh"]))
        p["points"] = tuple(float(r[f"points_q{q}"]) for q in (10, 50, 90))
        b = buyers[pid]
        p["buyers"] = sorted(
            ((t, float(b[t])) for t in COLOURS if t in b), key=lambda tv: -tv[1]
        )
    return players, teams


def chance_bar(sell: float | None) -> str:
    if sell is None:
        return '<p class="fc-line"><span class="fc-k">Chance he sells</span> <span class="fc-v">not estimated</span></p>'
    pct = round(sell * 100)
    return (
        f'<div class="fc-line"><span class="fc-k">Chance he sells</span>'
        f'<span class="fc-v">{pct}%</span></div>'
        f'<div class="meter" role="img" aria-label="{pct} percent chance he sells">'
        f'<span style="width:{pct}%"></span></div>'
    )


def card(p: dict, spotlight: bool = False) -> str:
    label, chip, role_key = ROLE.get(p["role"], (p["role"], "chip--all", "all"))
    tags = [f'<span class="chip {chip}">{esc(label)}</span>']
    if p["overseas"]:
        tags.append('<span class="chip chip--os">Overseas</span>')
    if not p["capped"]:
        tags.append('<span class="chip chip--un">Uncapped</span>')
    tags.append(f'<span class="yeartag">Set {p["set"]} · Lot {p["lot"]}</span>')
    lo, _, hi = p["band"]
    lines = [
        chance_bar(p["sell"]),
        (
            f'<p class="fc-line"><span class="fc-k">Players at his base price went for</span> '
            f'<span class="fc-v">{money(lo)} to {money(hi)}</span></p>'
        ),
    ]
    if p["calibrated"]:
        q10, q50, q90 = (round(v) for v in p["points"])
        lines.append(
            f'<p class="fc-line"><span class="fc-k">Predicted IPL 2027 fantasy points</span> '
            f'<span class="fc-v">{q50} <small>(range {q10} to {q90})</small></span></p>'
        )
    else:
        lines.append(
            '<p class="fc-line fc-note">No recent record at a level we can rate, so '
            "his value is a guess from similar players.</p>"
        )
    if p["tier1"]:
        teams = " ".join(team_tag(t) for t in sorted(p["tier1"]))
        n = len(p["tier1"])
        lines.append(
            f'<p class="fc-wanted"><span class="fc-k">First choice for {n} '
            f"team{'s' if n != 1 else ''}</span> {teams}</p>"
        )
    if p["best"]:
        price, at = p["best"]
        who = team_tag(at[0]) if len(at) == 1 else f"<small>({len(at)} teams)</small>"
        lines.append(
            f'<p class="fc-line"><span class="fc-k">Walk away above</span> '
            f'<span class="fc-v">{money(price)} {who}</span></p>'
        )
    sell = "" if p["sell"] is None else f"{p['sell']:.3f}"
    attrs = (
        f'data-name="{esc(p["name"].casefold())}" data-role="{role_key}" '
        f'data-os="{int(p["overseas"])}" data-lot="{p["lot"]}" data-sell="{sell}" '
        f'data-price="{p["expect"]}" data-points="{p["points"][1]:.1f}" '
        f'data-wanted="{len(p["tier1"])}"'
    )
    size = "lg" if spotlight else "md"
    return f"""        <li class="pcard fcard" {attrs}>
          <div class="pcard-top">
            <span class="avatar avatar--{size}" data-photo="{esc(p["name"])}" style="--tc:#2a1f72"><span class="avatar-initials">{esc(initials(p["name"]))}</span></span>
            <div class="pcard-who"><span class="pcard-name">{esc(p["name"])}</span><div class="pcard-tags">{"".join(tags)}</div></div>
            <div class="pcard-price"><span>Base</span><strong>{money(p["base"])}</strong></div>
          </div>
          <div class="fc-call"><span class="fc-k">Our price call if he sells</span><strong>{money(p["expect"])}</strong></div>
          {"".join(lines)}
        </li>"""


def buyer_section(players: dict, teams: list[dict]) -> str:
    rules = load_rules(2027)

    def example(base: int, overseas: bool):
        for p in sorted(players.values(), key=lambda p: p["lot"]):
            if p["base"] == base and p["overseas"] == overseas:
                return dict(p["buyers"])
        return {}

    indian, overseas = example(30, False), example(200, True)
    rows = []
    for t in sorted(teams, key=lambda t: -indian.get(t["team"], 0)):
        code = t["team"]
        slots = rules.squad_max - int(t["retained_count"])
        os_slots = rules.overseas_cap - int(t["retained_overseas"])
        cells = []
        for probs in (indian, overseas):
            pct = probs.get(code, 0) * 100
            cells.append(
                f'<td><span class="mini" aria-hidden="true"><span style="width:{min(pct * 4, 100):.0f}%"></span></span> {pct:.0f}%</td>'
            )
        rows.append(
            f'          <tr><th scope="row">{team_tag(code)}</th>'
            f"<td>{money(int(t['starting_purse']))}</td><td>{slots} ({os_slots} overseas)</td>"
            f"{''.join(cells)}</tr>"
        )
    return "\n".join(rows)


def stats(players: dict) -> list[tuple[str, str, str]]:
    calibrated = sum(p["calibrated"] for p in players.values())
    wanted = sorted(
        (p for p in players.values() if p["tier1"]), key=lambda p: -len(p["tier1"])
    )
    likely = max(
        (p for p in players.values() if p["sell"] is not None),
        key=lambda p: (p["sell"], -p["lot"]),
    )
    return [
        (
            "Players listed",
            str(len(players)),
            f"{calibrated} with a record we can rate",
        ),
        (
            "Most wanted",
            esc(wanted[0]["name"]),
            f"first choice for {len(wanted[0]['tier1'])} of 10 teams",
        ),
        (
            "Most likely to sell",
            esc(likely["name"]),
            f"{round(likely['sell'] * 100)}% chance",
        ),
        (
            "Teams' first choices",
            str(len(wanted)),
            "different players across all ten plans",
        ),
    ]


def render() -> str:
    players, teams = load()
    by_lot = sorted(players.values(), key=lambda p: p["lot"])
    spotlight = sorted(
        (p for p in players.values() if p["tier1"]),
        key=lambda p: (-len(p["tier1"]), -p["points"][1]),
    )
    cards = "\n".join(card(p) for p in by_lot)
    spot = "\n".join(card(p, spotlight=True) for p in spotlight)
    strip = "\n".join(
        f'        <div class="stat"><span class="stat-label">{a}</span>'
        f'<span class="stat-value">{b}</span><span class="stat-sub">{c}</span></div>'
        for a, b, c in stats(players)
    )
    buyer_rows = buyer_section(players, teams)
    ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": TITLE,
        "url": SITE + PAGE,
        "description": DESCRIPTION,
        "dateModified": "2026-12-14",
        "inLanguage": "en-IN",
        "isPartOf": {"@id": SITE + "#website"},
    }
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(TITLE)}</title>
  <meta name="description" content="{esc(DESCRIPTION)}">
  <meta name="author" content="Kshitij Vengurlekar">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{SITE}{PAGE}">
  <meta name="theme-color" content="#1f1b5e">
  <link rel="icon" href="favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
  <link rel="manifest" href="site.webmanifest">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="IPL Auction War Room">
  <meta property="og:locale" content="en_IN">
  <meta property="og:title" content="IPL 2027 auction predictions for all 282 players">
  <meta property="og:description" content="{esc(DESCRIPTION)}">
  <meta property="og:url" content="{SITE}{PAGE}">
  <meta property="og:image" content="{SITE}assets/og-predictions.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="All 10 teams want Ghazanfar: IPL 2027 auction predictions for all 282 players, with chance to sell, price call and which teams want each player.">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="IPL 2027 auction predictions for all 282 players">
  <meta name="twitter:description" content="{esc(DESCRIPTION)}">
  <meta name="twitter:image" content="{SITE}assets/og-predictions.png">
  <meta name="twitter:image:alt" content="All 10 teams want Ghazanfar: IPL 2027 auction predictions for all 282 players, with chance to sell, price call and which teams want each player.">
  <link rel="stylesheet" href="style.css">
  <script type="application/ld+json">{json.dumps(ld)}</script>
  <style>
    .chip--keep {{ background: #2f6b4f; }}
    .chip--os {{ background: #13103d; }}
    .chip--un {{ background: #fff; color: var(--muted); border: 1px solid var(--rule); }}
    .fcard {{ border-top-color: var(--board); gap: .45rem; }}
    .fc-call {{ display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; background: var(--page); padding: .4rem .6rem; }}
    .fc-call strong {{ font-family: var(--display); font-weight: 900; font-size: 1.6rem; color: var(--board); font-variant-numeric: tabular-nums; }}
    .fc-k {{ color: var(--muted); font-size: .85rem; }}
    .fc-v {{ font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }}
    .fc-v small {{ color: var(--muted); font-weight: 400; }}
    .fc-line {{ display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; margin: 0; font-size: .95rem; line-height: 1.35; }}
    .fc-note {{ display: block; color: var(--muted); font-size: .85rem; font-style: italic; }}
    .fc-wanted {{ margin: 0; display: flex; flex-wrap: wrap; gap: .3rem; align-items: center; font-size: .95rem; }}
    .fc-wanted .fc-k {{ flex-basis: 100%; }}
    .meter {{ height: .55rem; background: #e4e2f0; overflow: hidden; }}
    .meter span {{ display: block; height: 100%; background: linear-gradient(90deg, #1c2a86, #4b1d7c); }}
    .mini {{ display: inline-block; width: 4rem; height: .5rem; background: #e4e2f0; vertical-align: middle; margin-right: .3rem; }}
    .mini span {{ display: block; height: 100%; background: var(--board); }}
    .spot .pcard {{ border-top-color: var(--willow); }}
    .search {{ font: inherit; font-size: 1rem; padding: .35rem .7rem; border: 1.5px solid var(--rule); min-height: 2.5rem; width: min(100%, 18rem); background: #fff; }}
    .search:focus {{ border-color: var(--board); }}
    .count {{ color: var(--muted); font-size: .9rem; }}
    .readme {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: 1rem; margin: 1rem 0 0; }}
    .readme > div {{ background: #fff; border: 1px solid var(--rule); padding: .9rem 1rem; }}
    .readme h3 {{ margin: 0 0 .3rem; font-size: 1.2rem; }}
    .readme p {{ margin: 0; font-size: 1rem; }}
    .trust {{ list-style: none; padding: 0; margin: .5rem 0 0; display: grid; gap: .5rem; }}
    .trust li {{ background: #fff; border-left: 4px solid var(--rule); padding: .5rem .8rem; font-size: 1rem; }}
    .trust li.ok {{ border-left-color: var(--good, #2f7d4a); }}
    .trust li.weak {{ border-left-color: var(--willow); }}
    .buyers {{ width: 100%; border-collapse: collapse; background: #fff; font-size: 1rem; }}
    .buyers th, .buyers td {{ padding: .45rem .6rem; border-bottom: 1px solid var(--rule); text-align: left; font-variant-numeric: tabular-nums; }}
    .buyers thead th {{ font-size: .85rem; color: var(--muted); font-weight: 600; }}
    .hero-links {{ display: flex; flex-wrap: wrap; gap: .5rem; margin-top: 1rem; }}
    .hero-links a {{ color: var(--board-deep); background: var(--willow); font-weight: 700; padding: .35rem .8rem; text-decoration: none; }}
    .hero-links a.ghost {{ background: transparent; color: var(--chalk); border: 1.5px solid #8f8ad0; }}
    .fgrid .pcard[hidden] {{ display: none; }}
    .controls-inner > *, .controls-row > * {{ min-width: 0; max-width: 100%; }}
    .tablescroll {{ overflow-x: auto; max-width: 100%; }}
    @media (max-width: 40rem) {{
      .controls {{ position: static; }}
      .mini {{ display: none; }}
      .buyers th, .buyers td {{ padding: .4rem .45rem; font-size: .92rem; }}
      .fc-line {{ flex-wrap: wrap; }}
      .pcard-top {{ grid-template-columns: auto minmax(0, 1fr); }}
      .pcard-top .pcard-price {{ grid-column: 1 / -1; display: flex; justify-content: space-between; align-items: baseline; text-align: left; }}
    }}
  </style>
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <header class="masthead">
    <div class="masthead-inner">
      <a class="wordmark" href="./" aria-label="IPL Auction War Room, home"><span>IPL Auction <em>War Room</em></span></a>
      <nav aria-label="Site">
        <a href="./">Auction results</a>
        <a href="ipl-2027-auction.html">IPL 2027 auction</a>
        <a href="{PAGE}" aria-current="page">2027 predictions</a>
        <a href="ipl-2027-bid-ceilings.html">2027 bid ceilings</a>
        <a href="project.html">About the project</a>
        <a href="learn.html">How it was built</a>
        <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code</a>
      </nav>
    </div>
  </header>

  <section class="hero">
    <div class="hero-inner">
      <h1>IPL 2027 auction predictions: who sells, for how much, and who wants him</h1>
      <p>All {len(players)} players going under the hammer on 16 December 2026, with a call on each one from models trained on the 2023 to 2026 auctions and ball-by-ball records of recent T20 cricket. Search for your player, or start with the ten every team's plan is chasing.</p>
      <div class="hero-links"><a href="#spotlight">The most wanted</a><a href="#players" class="ghost">Find a player</a><a href="#buyers" class="ghost">Who will buy?</a></div>
    </div>
  </section>

  <main id="content">
    <div class="wide" style="padding-left:1.5rem;padding-right:1.5rem">
      <div class="statstrip">
{strip}
      </div>

      <section id="spotlight">
        <h2>The most wanted: every team's plan is chasing these</h2>
        <p>For each franchise, an integer program picks the squad with the most predicted IPL 2027 fantasy points it can afford under the auction rules. These are the players that come up in those plans, most-wanted first. They are mostly <strong>bargains</strong>: cheap base prices with strong recent T20 numbers. Expensive stars rarely make a plan: at the price they are expected to go for, the same money buys more predicted points elsewhere.</p>
        <ul class="pgrid spot">
{spot}
        </ul>
      </section>

      <section id="read">
        <h2>How to read a card</h2>
        <div class="readme">
          <div><h3>Our price call</h3><p>What the model expects him to cost if he sells: the larger of what players at his base price usually fetch and the fair value of his predicted points.</p></div>
          <div><h3>Chance he sells</h3><p>Out of players like him on past auction lists, how many found a buyer. Most players on a mini auction list go unsold, so even 30% is a decent chance.</p></div>
          <div><h3>Went for … to …</h3><p>Eight in ten players at his base price sold inside this range at the 2023 to 2026 auctions.</p></div>
          <div><h3>First choice, walk away above</h3><p>Which teams' best squad plans include him, and the most any team should bid before walking away. Every team values players the same way here, so the plans overlap. Prices are rounded down to real bid amounts.</p></div>
        </div>
      </section>
    </div>

    <div class="controls" id="players">
      <div class="controls-inner">
        <div class="controls-row">
          <label class="sr" for="q" style="position:absolute;left:-999px">Search players</label>
          <input id="q" class="search" type="search" placeholder="Search a player" autocomplete="off">
          <div class="tabs" role="group" aria-label="Role">
            <button type="button" data-role-filter="" aria-pressed="true">All roles</button>
            <button type="button" data-role-filter="bat" aria-pressed="false">Batters</button>
            <button type="button" data-role-filter="bowl" aria-pressed="false">Bowlers</button>
            <button type="button" data-role-filter="all" aria-pressed="false">All-rounders</button>
            <button type="button" data-role-filter="keep" aria-pressed="false">Keepers</button>
          </div>
          <div class="tabs tabs--years" role="group" aria-label="Origin">
            <button type="button" data-os-filter="" aria-pressed="true">All</button>
            <button type="button" data-os-filter="0" aria-pressed="false">Indian</button>
            <button type="button" data-os-filter="1" aria-pressed="false">Overseas</button>
          </div>
          <label class="sort">Sort <select id="sort">
            <option value="lot">Auction order</option>
            <option value="sell">Most likely to sell</option>
            <option value="price">Highest price call</option>
            <option value="points">Most predicted points</option>
            <option value="wanted">Most wanted</option>
          </select></label>
          <span class="count" data-count aria-live="polite"></span>
        </div>
      </div>
    </div>

    <div class="wide" style="padding-left:1.5rem;padding-right:1.5rem">
      <h2>Every player, in auction order</h2>
      <ul class="pgrid fgrid" data-grid>
{cards}
      </ul>
      <p style="text-align:center;margin-top:1rem"><button type="button" class="showmore" data-more>Show all players</button></p>

      <section id="buyers">
        <h2>Who will buy? The ten teams</h2>
        <p>If a player sells, the chance each team is the buyer, for a typical Indian player at ₹30&nbsp;L and an overseas player at ₹2&nbsp;Cr. The model only knows each team's purse and open slots and the player's base price and nationality, not who he is, so the odds stay close to an even one in ten. Teams with more money and more empty slots buy more often.</p>
        <div class="tablescroll">
        <table class="buyers">
          <thead><tr><th scope="col">Team</th><th scope="col">Purse</th><th scope="col">Open slots</th><th scope="col">Indian, ₹30&nbsp;L</th><th scope="col">Overseas, ₹2&nbsp;Cr</th></tr></thead>
          <tbody>
{buyer_rows}
          </tbody>
        </table>
        </div>
        <p>Purses and slots are the official figures before the auction. See the <a href="ipl-2027-auction.html">2027 auction page</a> for the rules, and each <a href="ipl-2027-bid-ceilings.html">team's walk-away prices</a> by tier.</p>
      </section>

      <section id="trust">
        <h2>How good are these predictions?</h2>
        <p>Every part was tested on the 2023 and 2024 auctions it had not seen, against a simple rule of thumb. Here is how each did:</p>
        <ul class="trust">
          <li class="ok"><strong>Chance he sells</strong>: beat the simple rule (each base price's past sale rate) in both test auctions.</li>
          <li class="weak"><strong>Price range</strong>: the model did not beat the simple rule, so the range shown <em>is</em> the simple rule: what players at the same base price fetched.</li>
          <li class="weak"><strong>Predicted points and fair value</strong>: a recent-form baseline. A rough guide: for players with a record, the real price was typically three to four times away from the fair value in either direction.</li>
          <li class="weak"><strong>Buyer</strong>: slightly better than an even one-in-ten split.</li>
        </ul>
        <p>These predictions were frozen before the auction (git tag <code>m6-freeze</code>). After 16 December we will score every one of them against what really happened and publish the result here, hits and misses alike. The method, data and code are all open: <a href="learn.html">how it was built</a>, the <a href="{REPO}reports/readiness-2027.md">readiness note</a>, and the downloads: <a href="ceilings-2027.csv">ceilings and predictions (CSV)</a>, <a href="buyer-forecast-2027.csv">buyer forecast (CSV)</a>.</p>
      </section>

      <details class="credits" data-credits hidden>
        <summary>Photo credits</summary>
        <p>Player photos from Wikimedia Commons, used under the licences shown.</p>
        <ul data-credit-list></ul>
      </details>
      <p class="footer">Independent fan project. Figures come from iplt20.com and published media coverage; no figure here is an official IPL or BCCI statement. Fantasy points follow the project's own scoring (<a href="{REPO}rules/fantasy_points.json">rules</a>). Last updated {UPDATED}.<br>Built by Kshitij Vengurlekar · <a href="https://kshitijv.vercel.app/" rel="noopener">Portfolio</a> · <a href="https://www.linkedin.com/in/kshitijv97/" rel="noopener">LinkedIn</a></p>
    </div>
  </main>
  <script>
  (function () {{
    var grid = document.querySelector("[data-grid]");
    var cards = Array.prototype.slice.call(grid.children);
    var q = document.getElementById("q"), sortBy = document.getElementById("sort");
    var more = document.querySelector("[data-more]"), count = document.querySelector("[data-count]");
    var state = {{ role: "", os: "", all: false }};
    var FIRST = {FIRST_SHOWN};
    function num(c, k) {{ var v = parseFloat(c.dataset[k]); return isNaN(v) ? -1 : v; }}
    function apply() {{
      var text = q.value.trim().toLowerCase(), key = sortBy.value;
      var sorted = cards.slice().sort(function (a, b) {{
        if (key === "lot") return num(a, "lot") - num(b, "lot");
        return num(b, key) - num(a, key) || num(a, "lot") - num(b, "lot");
      }});
      var shown = 0, matched = 0;
      sorted.forEach(function (c) {{
        grid.appendChild(c);
        var ok = (!text || c.dataset.name.indexOf(text) !== -1) &&
          (!state.role || c.dataset.role === state.role) &&
          (state.os === "" || c.dataset.os === state.os);
        if (ok) matched++;
        var visible = ok && (state.all || text || shown < FIRST);
        if (visible) shown++;
        c.hidden = !visible;
      }});
      more.hidden = state.all || text || matched <= FIRST;
      count.textContent = matched + (matched === 1 ? " player" : " players");
    }}
    function group(attr, field) {{
      document.querySelectorAll("[" + attr + "]").forEach(function (b) {{
        b.addEventListener("click", function () {{
          document.querySelectorAll("[" + attr + "]").forEach(function (x) {{ x.setAttribute("aria-pressed", String(x === b)); }});
          state[field] = b.getAttribute(attr); apply();
        }});
      }});
    }}
    group("data-role-filter", "role"); group("data-os-filter", "os");
    q.addEventListener("input", apply); sortBy.addEventListener("change", apply);
    more.addEventListener("click", function () {{ state.all = true; apply(); }});
    apply();
    fetch("photos.json").then(function (r) {{ return r.ok ? r.json() : {{ photos: {{}} }}; }}).then(function (data) {{
      var photos = data.photos || {{}}, used = {{}};
      document.querySelectorAll("[data-photo]").forEach(function (a) {{
        var ph = photos[a.getAttribute("data-photo")];
        if (!ph) return;
        var img = new Image(); img.alt = ""; img.loading = "lazy"; img.src = ph.file;
        img.onload = function () {{ a.replaceChildren(img); }};
        used[a.getAttribute("data-photo")] = ph;
      }});
      var names = Object.keys(used).sort();
      if (!names.length) return;
      var list = document.querySelector("[data-credit-list]");
      names.forEach(function (n) {{
        var li = document.createElement("li"), link = document.createElement("a");
        link.href = used[n].page; link.rel = "noopener"; link.textContent = used[n].artist + ", " + used[n].licence;
        li.append(n + ": ", link); list.appendChild(li);
      }});
      document.querySelector("[data-credits]").hidden = false;
    }}).catch(function () {{}});
  }})();
  </script>
  <script data-goatcounter="https://kshitijv97.goatcounter.com/count"
          async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, required=True, help="path to write the page"
    )
    args = parser.parse_args()
    args.out.write_text(render(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
