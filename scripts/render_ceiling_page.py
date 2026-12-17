"""Render reports/ceilings-2027.csv as the site's 2027 bid-ceiling page.

The committed CSV is the source of truth; this script only lays it out in the
site chrome, so the page and the sheet cannot drift apart.

Usage: python scripts/render_ceiling_page.py --out ../auction-war-room-pages/ipl-2027-bid-ceilings.html
"""

import argparse
import csv
import html
from collections import defaultdict
from pathlib import Path

from auction.money import format_cr
from auction.rules import load_rules

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "reports" / "ceilings-2027.csv"
TEAMS = ROOT / "data" / "2027" / "teams.csv"
SITE = "https://kshitijv97.github.io/ipl-auction-war-room/"
REPO = "https://github.com/KshitijV97/ipl-auction-war-room/blob/main/"
PAGE = "ipl-2027-bid-ceilings.html"
BOUND = {
    "plan": "squad plan",
    "market": "market cap",
    "legal": "legal limit",
    "band_only": "band only",
}
TIER_LABELS = {
    1: ", the best plan",
    2: ", if every tier 1 target goes elsewhere",
    3: ", if every tier 1 and tier 2 target goes elsewhere",
}
TITLE = (
    "IPL 2027 Bid Ceilings: The Most Each Team Should Pay | IPL 2027 Auction War Room"
)
DESCRIPTION = (
    "Bid ceilings for every team at the IPL 2027 Mini Auction (16 December 2026): "
    "three tiers of targets from a squad-planning integer program, with the limit "
    "that sets each one. An untested walk-away guide, not a price forecast."
)


def esc(text) -> str:
    return html.escape(str(text))


def cr(lakh: str) -> str:
    """A rupee amount that does not break across lines."""
    return format_cr(int(lakh)).replace(" ", "&nbsp;")


def table(rows: list[dict]) -> str:
    body = "\n".join(
        f"          <tr><td>{esc(r['player'])}{' <small>(overseas)</small>' if r['overseas'] == '1' else ''}</td>"
        f"<td>{esc(r['role'])}</td><td>{cr(r['base_lakh'])}</td>"
        f"<td><strong>{cr(r['ceiling_lakh'])}</strong></td>"
        f"<td>{BOUND[r['bound']]}</td></tr>"
        for r in sorted(rows, key=lambda r: (-int(r["ceiling_lakh"]), r["player"]))
    )
    return (
        '      <div class="tablescroll">\n'
        '      <table class="rules-table rules-table--data">\n'
        '        <thead><tr><th scope="col">Player</th><th scope="col">Role</th>'
        '<th scope="col">Base</th><th scope="col">Ceiling</th>'
        '<th scope="col">Set by</th></tr></thead>\n'
        f"        <tbody>\n{body}\n        </tbody>\n"
        "      </table>\n      </div>"
    )


def render() -> str:
    rules = load_rules(2027)
    with open(CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(TEAMS, newline="", encoding="utf-8") as f:
        teams = list(csv.DictReader(f))
    by_team = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r["tier"]:
            by_team[r["team"]][int(r["tier"])].append(r)
    players = {r["player_id"]: r for r in rows}
    band_only = [r for r in players.values() if r["calibrated"] == "0"]
    sections = []
    for t in teams:
        name = t["team"]
        open_slots = rules.squad_max - int(t["retained_count"])
        open_os = rules.overseas_cap - int(t["retained_overseas"])
        parts = [
            f'      <h3 id="{esc(name.lower())}">{esc(name)}</h3>',
            (
                f"      <p>Purse {format_cr(int(t['starting_purse']))}; {open_slots} open "
                f"slots, {open_os} of them overseas.</p>"
            ),
        ]
        if not by_team[name][1]:
            parts.append(
                "      <p>No calibrated player is worth a bid to this plan.</p>"
            )
        for tier, label in TIER_LABELS.items():
            if by_team[name][tier]:
                parts += [
                    f"      <p><strong>Tier {tier}</strong>{label}</p>",
                    table(by_team[name][tier]),
                ]
        sections.append("\n".join(parts))
    jump = " · ".join(
        f'<a href="#{esc(t["team"].lower())}">{esc(t["team"])}</a>' for t in teams
    )
    distinct = len({r["player_id"] for r in rows if r["tier"] == "1"})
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
  <meta property="og:site_name" content="IPL 2027 Auction War Room">
  <meta property="og:locale" content="en_IN">
  <meta property="og:title" content="IPL 2027 bid ceilings: the most each team should pay">
  <meta property="og:description" content="{esc(DESCRIPTION)}">
  <meta property="og:url" content="{SITE}{PAGE}">
  <meta property="og:image" content="{SITE}assets/og-image.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{SITE}assets/og-image.png">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <header class="masthead">
    <div class="masthead-inner">
      <a class="wordmark" href="./" aria-label="IPL 2027 Auction War Room, home"><span>IPL 2027 Auction <em>War Room</em></span></a>
      <nav aria-label="Site">
        <a href="./">2027 predictions</a>
        <a href="ipl-2027-auction-scorecard.html">2027 scorecard</a>
        <a href="ipl-2027-auction.html">2027 purses &amp; slots</a>
        <a href="{PAGE}" aria-current="page">2027 bid ceilings</a>
        <a href="ipl-auction-results.html">Past auction results</a>
        <a href="project.html">About the project</a>
        <a href="for-teams.html">For teams</a>
        <a href="learn.html">How it was built</a>
        <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code</a>
      </nav>
    </div>
  </header>

  <main id="content">
    <div class="column">
      <h1>IPL 2027 bid ceilings: the most each team should pay</h1>
      <p class="lede">For each of the ten teams at the Mini Auction on 16 December 2026, the players its best squad plan would buy and the highest bid at which each still makes sense. Looking for one player? The <a href="./">2027 predictions</a> have a card for every player, with our price call and which teams want him.</p>
      <div class="share--hero" data-share data-share-label="Share the ceilings" data-share-text="IPL 2027 bid ceilings: the most each of the ten teams should pay for every target at the mini auction."></div>
      <div class="finding">
        <p><strong>Untested: read these as walk-away prices, not forecasts.</strong> No part of the pipeline behind them has an independent test. A look back at 2026 kept every replayed squad legal, but 2026 had already been seen. The <a href="{REPO}reports/readiness-2027.md">readiness note</a> lists what the ceilings rest on and where they are weak.</p>
      </div>

      <h2>How to read a ceiling</h2>
      <p>Each team's plan picks the squad with the most predicted season points it can afford under every auction rule, at the prices it expects to pay. A player's ceiling is the lowest of three limits, and <em>Set by</em> names the one that binds:</p>
      <ul>
        <li><strong>squad plan</strong>: above this price, the team's best plan is better off without him;</li>
        <li><strong>market cap</strong>: the higher of the top of what players at his base price have sold for (the 90th percentile of past prices) and the fair value of his predicted points (the FMV median);</li>
        <li><strong>legal limit</strong>: the highest bid the rules allow while keeping enough purse for the squad's remaining minimum slots.</li>
      </ul>
      <p>Every team values players the same way, so the plans overlap: across the league there are only {distinct} different tier 1 players. Most teams will lose most of them, so each team has three tiers: <strong>tier 2</strong> is the best plan once every tier 1 target has gone elsewhere, and <strong>tier 3</strong> once every tier 1 and tier 2 target has. During the auction, the project's <code>replan</code> command re-solves a team from its live purse and slots.</p>

      <div data-share data-share-label="Share the ceilings" data-share-text="IPL 2027 bid ceilings: the most each of the ten teams should pay for every target at the mini auction."></div>

      <h2>Ceilings by team</h2>
      <p>{jump}</p>
{chr(10).join(sections)}

      <h2>Players with no usable history</h2>
      <p>{len(band_only)} of the {len(players)} listed players have no ball-by-ball record, or too few recent matches, so their value is only an average for similar players. They are left out of every plan and get a <strong>band-only</strong> ceiling: the 90th percentile of past prices for players at the same base price, or the team's legal limit if lower. It says how far the market has gone for players at that base price, not what he is worth. The full table, with every player's points range, price band and P(sold), is in the <a href="ceilings-2027.csv">CSV download</a>.</p>

      <div data-share data-share-label="Know a fan who'd argue with these?" data-share-text="IPL 2027 bid ceilings: the walk-away price for every target, team by team."></div>

      <div class="results-teaser">
        <p>See every team's purse and open slots before the auction.</p>
        <a href="ipl-2027-auction.html">Open the 2027 auction page</a>
      </div>
      <p class="footer"><strong>Independent fan project, not affiliated with or endorsed by the IPL, the BCCI or any IPL team. Team names only identify the teams; no team logos are used.</strong> Figures come from iplt20.com and published media coverage; no figure here is an official IPL or BCCI statement. Last updated 14 December 2026.<br>Built by Kshitij Vengurlekar · <a href="https://kshitijv.vercel.app/" rel="noopener">Portfolio</a> · <a href="https://www.linkedin.com/in/kshitijv97/" rel="noopener">LinkedIn</a> · <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code on GitHub</a></p>
    </div>
  </main>
  <script src="share.js" defer></script>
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
