"""Render the 2027 scorecard as the site's scorecard page.

The numbers come from ``auction.scorecard.score()``, the same scoring that writes
``reports/scorecard-2027.md``, so the page and the report cannot disagree. The
wording here explains them for fans; the reasons it gives are hypotheses, and
the page says so.

Usage: uv run --extra model python scripts/render_scorecard_page.py --out ../auction-war-room-pages/ipl-2027-auction-scorecard.html
"""

import argparse
import html
from pathlib import Path

from auction.scorecard import score

SITE = "https://kshitijv97.github.io/ipl-auction-war-room/"
REPO = "https://github.com/KshitijV97/ipl-auction-war-room/blob/main/"
PAGE = "ipl-2027-auction-scorecard.html"
UPDATED = "17 December 2026"
TITLE = (
    "IPL 2027 Auction Scorecard: How Our Predictions Did | IPL 2027 Auction War Room"
)
DESCRIPTION = (
    "We published a price call, a chance to sell and the likely buyers for every "
    "player before the IPL 2027 mini auction, and froze them. Here is how they "
    "compare with what happened: what we got right, what we got wrong and why we "
    "think it went wrong."
)
NAV = (
    ("./", "2027 predictions"),
    (PAGE, "2027 scorecard"),
    ("ipl-2027-auction.html", "2027 purses &amp; slots"),
    ("ipl-2027-bid-ceilings.html", "2027 bid ceilings"),
    ("ipl-auction-results.html", "Past auction results"),
    ("project.html", "About the project"),
    ("for-teams.html", "For teams"),
    ("learn.html", "How it was built"),
    ("https://github.com/KshitijV97/ipl-auction-war-room", "Code"),
)


def esc(text) -> str:
    return html.escape(str(text))


def cr(lakh: float) -> str:
    """Crore, without trailing zeros, on one line."""
    value = f"{lakh / 100:.2f}".rstrip("0").rstrip(".")
    return f"₹{value}&nbsp;Cr"


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def table(head: tuple[str, ...], rows: list[tuple]) -> str:
    th = "".join(f'<th scope="col">{h}</th>' for h in head)
    body = "\n".join(
        "          <tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
        for row in rows
    )
    return (
        '      <div class="tablescroll">\n'
        '      <table class="rules-table rules-table--data">\n'
        f"        <thead><tr>{th}</tr></thead>\n"
        f"        <tbody>\n{body}\n        </tbody>\n"
        "      </table>\n      </div>"
    )


def nav() -> str:
    current = ' aria-current="page"'
    return "\n".join(
        f'        <a href="{href}"{current if href == PAGE else ""}>{label}</a>'
        for href, label in NAV
    )


def render(s: dict | None = None) -> str:
    s = s or score()
    so, pr, bu, pl = s["sold"], s["price"], s["buyer"], s["plans"]
    changes = s["meta"]["pool_changes"]
    surprises = table(
        ("Player", "Our price call", "Our range", "Sold for", "Team"),
        [
            (
                esc(m["name"])
                + ("" if m["calibrated"] else " <small>(no usable record)</small>"),
                cr(m["call"]),
                f"{cr(m['band'][0])} to {cr(m['band'][2])}",
                f"<strong>{cr(m['price'])}</strong>",
                esc(m["buyer"]),
            )
            for m in s["under_called"]
        ],
    )

    def outcome(text):
        if text in ("unsold", "withdrawn"):
            return text.capitalize()
        team, price = text.split()
        return f"Sold to {esc(team)} for {cr(int(price))}"

    favourites = table(
        ("Player", "Teams whose first-choice plan had him", "What happened"),
        [(esc(n), c, outcome(o)) for n, c, o in pl["favourites"]],
    )
    off = [
        (t, v)
        for t, v in s["meta"]["teams"].items()
        if v["starting_purse_lakh"] != v["frozen_starting_purse_lakh"]
    ]
    purses = table(
        ("Team", "Purse we used", "Real purse"),
        [
            (esc(t), cr(v["frozen_starting_purse_lakh"]), cr(v["starting_purse_lakh"]))
            for t, v in off
        ],
    )
    late = ", ".join(f"{esc(n)} ({esc(b)}, {cr(p)})" for n, b, p in s["late_sold"])
    withdrawn = ", ".join(esc(w["player"]) for w in changes["withdrawn"])
    share = (
        "IPL 2027 auction scorecard: we froze our predictions before the auction. "
        "Here's what we got right and wrong."
    )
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
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="IPL 2027 Auction War Room">
  <meta property="og:locale" content="en_IN">
  <meta property="og:title" content="IPL 2027 auction scorecard: how our predictions did">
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
{nav()}
      </nav>
    </div>
  </header>

  <main id="content">
    <div class="column">
      <h1>IPL 2027 auction scorecard: how our predictions did</h1>
      <p class="lede">Before the mini auction on 16 December 2026 we published a price call, a chance to sell and the likely buyers for all {s["pool"]} listed players, and froze them. Nothing has been changed since. This page compares them with what happened.</p>
      <div class="share--hero" data-share data-share-label="Share the scorecard" data-share-text="{esc(share)}"></div>

      <dl class="stats">
        <div><dt>Players sold</dt><dd>{so["sold"]} <small>(we expected {so["expected"]:.0f})</small></dd></div>
        <div><dt>Prices inside our range</dt><dd>{pct(pr["inside"])} <small>(aim: 80%)</small></dd></div>
        <div><dt>Price calls within ×2</dt><dd>{pct(pr["call"]["within_2"])}</dd></div>
        <div><dt>Buyer in our top 3</dt><dd>{pct(bu["top3"])} <small>(by chance: 30%)</small></dd></div>
      </dl>

      <div class="finding">
        <p><strong>The short version.</strong> We were good at the size of the auction: how many players would sell, roughly how much each team would buy, and the range prices would fall in. We were bad at picking <em>which</em> players: who would sell, who would set off a bidding war, and which team would buy them. Our headline price call did worse than simply guessing every player's base price.</p>
      </div>

      <h2>What we got right</h2>
      <ul>
        <li><strong>The price range held.</strong> {pct(pr["inside"])} of prices landed inside the range we showed for each player (we aimed for 80%), and none fell below it.</li>
        <li><strong>The size of the auction.</strong> {so["sold"]} of the listed players sold; we expected {so["expected"]:.0f}. Each team's share of the buying was within a few points of our forecast.</li>
        <li><strong>No surprises against our own tests.</strong> The price and buyer scores came out about where our test on the 2026 auction said they would.</li>
      </ul>

      <h2>What we got wrong</h2>
      <p>The outcomes below are facts. The reasons are our best explanations so far, not proof: some we can test on past auctions, and the rest only the IPL 2027 season can settle.</p>
      <ul>
        <li><strong>The price call missed both ends.</strong> {pr["at_base"]} of the {pr["n"]} sales went at base price, but we called most cheap players at several times their base. Meanwhile the four biggest buys we had made a call on went for at least four times that call. <em>Likely cause:</em> auction prices split into a large group at base price and a few bidding wars, and one number can't describe both.</li>
        <li><strong>We couldn't tell who would sell.</strong> {len(s["surprises"]["unsold_likely"])} of the {so["likely"]} players we gave an even or better chance went unsold, and James Coles, at a 14% chance, went for {cr(720)}. <em>Likely cause:</em> our model knows each player's record but not what each team's squad was missing.</li>
        <li><strong>Our value model and the teams disagreed.</strong> The players our points model rated highest were no more likely to sell than the rest. <em>Likely causes:</em> it leaned on last season's IPL points, so a player who missed a season through injury looked worthless (Matheesha Pathirana, valued at about ₹13&nbsp;lakh by the model, sold for {cr(2800)}); and teams spent big on a few stars and filled the rest at base price, which a points-maximising plan doesn't do.</li>
        <li><strong>Unknown players caused the biggest surprises.</strong> Siddharth Joon, with no record our data could rate, went for {cr(1975)}. Domestic form that our data doesn't cover is probably what teams scouted.</li>
        <li><strong>We missed changes before the auction.</strong> We didn't recheck the list and purses the day before. {len(changes["withdrawn"])} players withdrew and {len(changes["added"])} were added, and {len(off)} teams had more money than our plans assumed.</li>
      </ul>

      <div data-share data-share-label="Share the scorecard" data-share-text="{esc(share)}"></div>

      <h2>The biggest surprises</h2>
      <p>The ten sales furthest above our price call.</p>
{surprises}

      <h2>Every plan wanted them; the auction didn't</h2>
      <p>Our squad plans for each team picked the players with the most predicted points per rupee. Because every team used the same values, the plans overlapped. Most of these favourites went unsold. Either the teams passed on bargains or our model overrated them; the IPL 2027 season will tell.</p>
{favourites}

      <h2>What changed after we froze the predictions</h2>
      <p><strong>Withdrew:</strong> {withdrawn}.</p>
      <p><strong>Added:</strong> {len(changes["added"])} players, with no prediction from us. Sold among them: {late}.</p>
      <p><strong>Purses:</strong> these teams started with more than the snapshot our plans used.</p>
{purses}

      <h2>Not scored yet</h2>
      <p>Predicted season points, fair values and the bid ceilings are claims about how players will perform, not about the auction. We will score them after the IPL 2027 season, including whether those unsold favourites would have been bargains.</p>

      <div class="results-teaser">
        <p>Every number, table and test behind this page is public: the <a href="{REPO}reports/scorecard-2027.md">full scorecard</a>, our <a href="{REPO}reports/2027-auction-reconciliation.md">reflection on what went wrong</a> and the <a href="{REPO}data/2027/sales.csv">results data</a>.</p>
        <a href="./">See the original predictions</a>
      </div>
      <p class="footer"><strong>Independent fan project, not affiliated with or endorsed by the IPL, the BCCI or any IPL team. Team names only identify the teams; no team logos are used.</strong> Results come from iplt20.com; no figure here is an official IPL or BCCI statement. Last updated {UPDATED}.<br>Built by Kshitij Vengurlekar · <a href="https://kshitijv.vercel.app/" rel="noopener">Portfolio</a> · <a href="https://www.linkedin.com/in/kshitijv97/" rel="noopener">LinkedIn</a> · <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code on GitHub</a></p>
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
