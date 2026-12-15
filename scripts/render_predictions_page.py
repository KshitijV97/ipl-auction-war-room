"""Render the site's home page: fan-facing IPL 2027 auction predictions.

Reads only committed files, so the page cannot drift from the frozen sheet:

- ``reports/ceilings-2027.csv``: per player, the price band, P(sold), predicted
  season points and FMV; per team, the tier and ceiling;
- ``reports/buyer-forecast-2027.csv``: per player, each team's chance of being
  the buyer if he sells;
- ``data/2027/pool.csv`` and ``teams.csv``: lot order, set and team state.

The same page is served at two addresses: the site's home page and the
search-friendly ``ipl-2027-auction-predictions/``, which is the canonical one.
The old ``ipl-2027-predictions.html`` becomes a redirect to it.

Usage: python scripts/render_predictions_page.py --site ../auction-war-room-pages
"""

import argparse
import csv
import html
import json
import unicodedata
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
SLUG = "ipl-2027-auction-predictions/"  # the canonical address
OLD_PAGE = "ipl-2027-predictions.html"  # first published address; now redirects
RESULTS = "ipl-auction-results.html"  # 2023 to 2026 results, formerly the home page
UPDATED = "15 December 2026"
# Cards shown before "Show more" on a wide screen; phones show fewer (see JS).
FIRST_SHOWN = 48
LIKELY = 0.5  # a chance to sell at or above this earns a "Likely to sell" chip

# Franchise colours [background, text], as on the results page (results.js).
COLOURS = {
    "CSK": ("#f9cd05", "#1a1a1a"),
    "DC": ("#17479e", "#fff"),
    "GT": ("#1c2c5b", "#fff"),
    "KKR": ("#3a225d", "#fff"),
    "LSG": ("#0b6fb0", "#fff"),
    "MI": ("#004ba0", "#fff"),
    "PBKS": ("#b3122a", "#fff"),
    "RR": ("#b4145a", "#fff"),
    "RCB": ("#c4161c", "#fff"),
    "SRH": ("#d9480f", "#fff"),
}
NAMES = {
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
ROLE = {
    "Batter": ("Batter", "chip--bat", "bat"),
    "Bowler": ("Bowler", "chip--bowl", "bowl"),
    "All-Rounder": ("All-rounder", "chip--all", "all"),
    "Wicketkeeper": ("Keeper", "chip--keep", "keep"),
}
TIER_WORDS = {
    "1": "first choice",
    "2": "backup if the first choices go",
    "3": "second backup",
}
TITLE = (
    "IPL 2027 Auction Predictions: Price, Targets and Walk-Away Bids "
    "for All 282 Players | IPL 2027 Auction War Room"
)
DESCRIPTION = (
    "IPL 2027 auction predictions for every player at the mini auction on "
    "16 December 2026: our price call, which teams' plans want him and the most "
    "each team should bid. Pick your team to see its targets. Open data and models."
)
SHARE_ALT = (
    "All 10 teams want Ghazanfar: IPL 2027 auction predictions for all 282 "
    "players, with price call and which teams want each player."
)


def esc(text) -> str:
    return html.escape(str(text))


def fold(text: str) -> str:
    """Lower-case and strip accents, so a search for "jose" finds "José"."""
    norm = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in norm if not unicodedata.combining(c))


def money(lakh: int) -> str:
    """₹30 L below a crore, ₹5.75 Cr from a crore up; never broken across lines."""
    if lakh < 100:
        return f"₹{lakh}&nbsp;L"
    return f"₹{lakh / 100:.2f}&nbsp;Cr"


def initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p[:1].isalpha()]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def team_style(code: str) -> str:
    bg, fg = COLOURS.get(code, ("#52506b", "#fff"))
    return f"--tc:{bg};--tf:{fg}"


def team_tag(code: str) -> str:
    return f'<span class="teamtag" style="{team_style(code)}">{esc(code)}</span>'


def names_list(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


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
            {"row": r, "pool": pool[r["player_id"]], "tier1": [], "plans": {}},
        )
        if r["tier"] == "1":
            p["tier1"].append(r["team"])
        if r["tier"] and r["ceiling_lakh"]:
            p["plans"][r["team"]] = (r["tier"], int(r["ceiling_lakh"]))
    rules = load_rules(2027)
    for pid, p in players.items():
        r = p["row"]
        top = max((c for _, c in p["plans"].values()), default=None)
        p["best"] = (
            None
            if top is None
            else (top, sorted(t for t, (_, c) in p["plans"].items() if c == top))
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
    for t in teams:
        t["slots"] = rules.squad_max - int(t["retained_count"])
        t["os_slots"] = rules.overseas_cap - int(t["retained_overseas"])
    return players, teams


def avatar(p: dict, size: str = "md") -> str:
    return (
        f'<span class="avatar avatar--{size}" data-photo="{esc(p["name"])}" '
        f'style="--tc:#2a1f72"><span class="avatar-initials">'
        f"{esc(initials(p['name']))}</span></span>"
    )


def card(p: dict) -> str:
    label, chip, role_key = ROLE.get(p["role"], (p["role"], "chip--all", "all"))
    tags = [f'<span class="chip {chip}">{esc(label)}</span>']
    if p["overseas"]:
        tags.append('<span class="chip chip--os">Overseas</span>')
    if not p["capped"]:
        tags.append('<span class="chip chip--un">Uncapped</span>')
    if p["sell"] is not None and p["sell"] >= LIKELY:
        tags.append('<span class="chip chip--likely">Likely to sell</span>')
    lo, _, hi = p["band"]
    lines = [
        (
            f'<p class="fc-line"><span class="fc-k">Players at a similar base price went for</span> '
            f'<span class="fc-v">{money(lo)} to {money(hi)}</span></p>'
        )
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
    # One ribbon per team whose plan has him; CSS shows only the picked team's.
    ribbons = "".join(
        f'<p class="rib" data-t="{t}" style="{team_style(t)}"><b>{t}</b> '
        f"{TIER_WORDS[tier]} · walk away above {money(c)}</p>"
        for t, (tier, c) in sorted(p["plans"].items())
    )
    plan = " ".join(f"{t}:{tier}:{c}" for t, (tier, c) in sorted(p["plans"].items()))
    sell = "" if p["sell"] is None else f"{p['sell']:.3f}"
    foot = (
        ""
        if p["sell"] is None
        else f'<p class="fc-foot">Set {p["set"]} · Lot {p["lot"]} · chance to sell {round(p["sell"] * 100)}%</p>'
    )
    attrs = (
        f'id="p-{p["id"]}" data-name="{esc(fold(p["name"]))}" data-role="{role_key}" '
        f'data-os="{int(p["overseas"])}" data-cap="{int(p["capped"])}" '
        f'data-base="{p["base"]}" data-lot="{p["lot"]}" data-sell="{sell}" '
        f'data-call="{p["expect"]}" data-points="{p["points"][1]:.1f}" '
        f'data-wanted="{len(p["tier1"])}" data-plan="{plan}"'
    )
    return f"""        <li class="pcard fcard" {attrs}>
          {ribbons}
          <div class="pcard-top">
            {avatar(p)}
            <div class="pcard-who"><span class="pcard-name">{esc(p["name"])}</span><div class="pcard-tags">{"".join(tags)}</div></div>
            <div class="pcard-price"><span>Base</span><strong>{money(p["base"])}</strong></div>
          </div>
          <div class="fc-call"><span class="fc-k">Our price call if he sells</span><strong>{money(p["expect"])}</strong></div>
          {"".join(lines)}
          {foot}
        </li>"""


def headlines(players: dict, teams: list[dict]) -> list[str]:
    """Six tiles of the page's most interesting calls, each computed from the data."""
    ps = list(players.values())
    tiles = []

    def tile(kicker, title, body, faces, action):
        imgs = "".join(avatar(p, "md") for p in faces)
        return (
            f'<li class="hl"><div class="hl-faces">{imgs}</div>'
            f'<span class="hl-k">{kicker}</span><h3>{title}</h3><p>{body}</p>'
            f"{action}</li>"
        )

    def find(p):
        return f'<button type="button" class="hl-go" data-find="{esc(p["name"])}">See his card</button>'

    wanted = max(ps, key=lambda p: (len(p["tier1"]), p["points"][1]))
    n = len(wanted["tier1"])
    tiles.append(
        tile(
            "Most wanted",
            f"{'All' if n == 10 else n} {'10' if n == 10 else 'of 10'} teams want {esc(wanted['name'])}",
            f"Every franchise's best squad plan starts with him. Base {money(wanted['base'])}; "
            f"our price call {money(wanted['expect'])}; the most any team should pay is "
            f"{money(wanted['best'][0])}.",
            [wanted],
            find(wanted),
        )
    )
    uncapped = [p for p in ps if p["calibrated"] and not p["capped"]]
    steal = max(uncapped, key=lambda p: p["points"][1])
    tiles.append(
        tile(
            "The bargain",
            f"{esc(steal['name'])}: {money(steal['base'])} base, in {len(steal['tier1'])} of 10 plans",
            f"Predicted {round(steal['points'][1])} fantasy points, the most of any uncapped "
            f"player on the list. Price call {money(steal['expect'])}.",
            [steal],
            find(steal),
        )
    )
    gems = sorted(
        (
            p
            for p in uncapped
            if p is not steal and p["base"] == min(q["base"] for q in ps)
        ),
        key=lambda p: (-len(p["tier1"]), -p["points"][1]),
    )[:3]
    tiles.append(
        tile(
            "Uncapped gems",
            f"Three {money(gems[0]['base'])} players most plans want",
            f"{names_list([esc(p['name']) for p in gems])}: each in "
            f"{min(len(p['tier1']) for p in gems)} or more of the ten plans, at the lowest base price.",
            gems,
            '<button type="button" class="hl-go" data-preset="uncapped">See every uncapped player</button>',
        )
    )
    dear = max(
        (p for p in ps if p["best"]), key=lambda p: (p["best"][0], p["points"][1])
    )
    price, at = dear["best"]
    whose = f"{names_list(at)}'s" if len(at) <= 3 else f"{len(at)} teams'"
    tiles.append(
        tile(
            "Highest walk-away",
            f"Up to {money(price)} for {esc(dear['name'])}",
            f"The highest walk-away price for any player, in {whose} plans. "
            f"Our price call is {money(dear['expect'])}, so those plans can go well past it.",
            [dear],
            find(dear),
        )
    )
    top_base = max(p["base"] for p in ps)
    stars = [p for p in ps if p["base"] == top_base]
    skipped = sorted(
        (p for p in stars if not p["plans"] and p["calibrated"]),
        key=lambda p: -p["points"][1],
    )
    unplanned = sum(1 for p in stars if not p["plans"])
    tiles.append(
        tile(
            "Big names, no plan",
            f"{unplanned} of {len(stars)} players at {money(top_base)} are in no team's plan",
            f"{names_list([esc(p['name']) for p in skipped[:4]])} are expected to cost around "
            f"{money(skipped[0]['expect'])}; at that price the same money buys more predicted points elsewhere.",
            skipped[:3],
            f'<button type="button" class="hl-go" data-preset="stars">See the {money(top_base)} players</button>',
        )
    )
    rich = max(teams, key=lambda t: int(t["starting_purse"]))
    poor = min(teams, key=lambda t: int(t["starting_purse"]))
    tiles.append(
        f'<li class="hl hl--team"><div class="hl-faces">{team_tag(rich["team"])} {team_tag(poor["team"])}</div>'
        f'<span class="hl-k">Purse watch</span><h3>{esc(NAMES[rich["team"]])} bring {money(int(rich["starting_purse"]))}</h3>'
        f"<p>The biggest purse, for {rich['slots']} open slots. {esc(NAMES[poor['team']])} have just "
        f"{money(int(poor['starting_purse']))} for {poor['slots']}.</p>"
        f'<button type="button" class="hl-go" data-pick="{rich["team"]}">See {rich["team"]}\'s targets</button></li>'
    )
    return tiles


def team_panels(players: dict, teams: list[dict]) -> str:
    out = []
    for t in sorted(teams, key=lambda t: t["team"]):
        code = t["team"]
        tiers = {"1": [], "2": [], "3": []}
        for p in players.values():
            if code in p["plans"]:
                tier, c = p["plans"][code]
                tiers[tier].append((c, p))
        cols = []
        for tier, label in (
            ("1", "First choices"),
            ("2", "If those go"),
            ("3", "Next backups"),
        ):
            items = "".join(
                f'<li><button type="button" data-find="{esc(p["name"])}">{esc(p["name"])}</button>'
                f"<span>up to {money(c)}</span></li>"
                for c, p in sorted(tiers[tier], key=lambda cp: (-cp[0], cp[1]["lot"]))
            )
            cols.append(f'<div class="tp-col"><h4>{label}</h4><ol>{items}</ol></div>')
        out.append(
            f'      <section class="tpanel" data-panel="{code}" style="{team_style(code)}" hidden>\n'
            f'        <div class="tp-head"><h3>{esc(NAMES[code])}</h3>'
            f"<p>Purse {money(int(t['starting_purse']))} · {t['slots']} open slots "
            f"({t['os_slots']} overseas)</p></div>\n"
            f'        <p class="tp-lede">The squad plan with the most predicted fantasy points {code} can afford, '
            f"and the backups if rivals take those players. Each price is the most {code} should bid.</p>\n"
            f'        <div class="tp-cols">{"".join(cols)}</div>\n'
            f'        <div class="tp-share" data-share data-share-team="{code}" '
            f'data-share-label="Share {code}\'s plan" '
            f'data-share-text="{esc(NAMES[code])} at the IPL 2027 auction: who to chase, the backups, '
            f'and the most to bid for each."></div>\n'
            f"      </section>"
        )
    return "\n".join(out)


# The buyer table's columns. On phones each row becomes a card and every cell shows
# its header as a label (data-label), so the two always read the same.
BUYER_COLS = (
    "Team",
    "Purse",
    "Open slots",
    "Indian, ₹30\u00a0L",
    "Overseas, ₹2\u00a0Cr",
)


def buyer_head() -> str:
    return "".join(
        f'<th scope="col">{esc(c).replace(chr(0xA0), "&nbsp;")}</th>'
        for c in BUYER_COLS
    )


def buyer_rows(players: dict, teams: list[dict]) -> str:
    def example(base: int, overseas: bool):
        for p in sorted(players.values(), key=lambda p: p["lot"]):
            if p["base"] == base and p["overseas"] == overseas:
                return dict(p["buyers"])
        return {}

    indian, overseas = example(30, False), example(200, True)
    rows = []
    for t in sorted(teams, key=lambda t: -indian.get(t["team"], 0)):
        code = t["team"]
        values = (
            money(int(t["starting_purse"])),
            f"{t['slots']} ({t['os_slots']} overseas)",
            *(f"{probs.get(code, 0) * 100:.0f}%" for probs in (indian, overseas)),
        )
        cells = "".join(
            f'<td data-label="{esc(label)}">{v}</td>'
            for label, v in zip(BUYER_COLS[1:], values)
        )
        rows.append(f'          <tr><th scope="row">{team_tag(code)}</th>{cells}</tr>')
    return "\n".join(rows)


def base_options(players: dict) -> str:
    bases = sorted({p["base"] for p in players.values()}, reverse=True)
    return "".join(f'<option value="{b}">{money(b)}</option>' for b in bases)


CSS = """
    .chip--keep { background: #2f6b4f; }
    .chip--os { background: #13103d; }
    .chip--un { background: #fff; color: var(--muted); border: 1px solid var(--rule); }
    .chip--likely { background: #e7f3ec; color: #1d6b3c; border: 1px solid #9cc9ae; }
    .hero h1 { max-width: 22ch; }
    .pick { margin-top: 1.1rem; }
    .pick-label { display: block; font-family: var(--display); font-weight: 800; font-size: 1.15rem; letter-spacing: .02em; color: var(--willow); margin-bottom: .45rem; }
    .teamgrid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: .45rem; max-width: 40rem; }
    .teamgrid a { display: block; text-align: center; background: var(--tc); color: var(--tf); font-family: var(--display); font-weight: 900; font-size: 1.25rem; letter-spacing: .04em; padding: .45rem 0; text-decoration: none; border: 2px solid rgba(255,255,255,.35); }
    .teamgrid a:hover { border-color: var(--willow); color: var(--tf); }
    .hl-more { display: none; text-align: center; margin: 1rem 0 0; }
    @media (max-width: 40rem) {
      .hls:not(.hls--open) > li:nth-child(n+4) { display: none; }
      .hl-more { display: block; }
    }
    .hls { list-style: none; padding: 0; margin: 1rem 0 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 21rem), 1fr)); gap: 1rem; }
    .hl { background: #fff; border: 1px solid var(--rule); border-top: 5px solid var(--willow); padding: .9rem 1rem 1rem; display: flex; flex-direction: column; gap: .3rem; }
    .hl-faces { display: flex; gap: .35rem; align-items: center; min-height: 3rem; }
    .hl-faces .teamtag { font-size: 1.1rem; padding: .2rem .6rem; }
    .hl-k { font-family: var(--display); font-weight: 800; text-transform: uppercase; letter-spacing: .05em; font-size: .85rem; color: var(--leather); }
    .wide .hl h3 { margin: 0; font-size: 1.45rem; line-height: 1.1; color: var(--board); }
    .hl p { margin: 0; font-size: 1rem; flex: 1; }
    .hl-go { align-self: flex-start; margin-top: .35rem; font: inherit; font-size: .95rem; font-weight: 600; color: var(--board); background: none; border: 0; padding: 0; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
    .hl-go:hover { color: var(--leather); }
    .fcard { border-top-color: var(--board); gap: .45rem; position: relative; }
    .fc-call { display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; background: var(--page); padding: .4rem .6rem; }
    .fc-call strong { font-family: var(--display); font-weight: 900; font-size: 1.6rem; color: var(--board); font-variant-numeric: tabular-nums; }
    .fc-k { color: var(--muted); font-size: .85rem; }
    .fc-v { font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }
    .fc-v small { color: var(--muted); font-weight: 400; }
    .fc-line { display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; margin: 0; font-size: .95rem; line-height: 1.35; }
    .fc-note { display: block; color: var(--muted); font-size: .85rem; font-style: italic; }
    .fc-wanted { margin: 0; display: flex; flex-wrap: wrap; gap: .3rem; align-items: center; font-size: .95rem; }
    .fc-wanted .fc-k { flex-basis: 100%; }
    .fc-foot { margin: .15rem 0 0; color: var(--muted); font-size: .8rem; border-top: 1px dashed var(--rule); padding-top: .4rem; }
    .rib { display: none; margin: -.9rem -1rem .1rem; padding: .35rem 1rem; background: var(--tc); color: var(--tf); font-size: .9rem; line-height: 1.3; }
    .rib b { font-family: var(--display); font-weight: 900; letter-spacing: .04em; margin-right: .2rem; }
    .finder { background: #fff; border-bottom: 1px solid var(--rule); box-shadow: 0 2px 8px rgba(19, 16, 61, .08); }
    .finder-inner { max-width: 72rem; margin: 0 auto; padding: .8rem 1.5rem .9rem; display: grid; gap: .7rem; }
    .finder-top { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .75rem; align-items: center; }
    .searchbox { position: relative; }
    .searchbox svg { position: absolute; left: .8rem; top: 50%; transform: translateY(-50%); width: 1.2rem; height: 1.2rem; color: var(--muted); pointer-events: none; }
    .searchbox input { width: 100%; font: inherit; font-size: 1.1rem; padding: .55rem 2.6rem .55rem 2.6rem; border: 2px solid var(--rule); border-radius: 999px; background: var(--page); min-height: 3rem; }
    .searchbox input:focus { border-color: var(--board); background: #fff; outline: none; box-shadow: 0 0 0 3px rgba(245, 184, 46, .5); }
    .searchbox input::-webkit-search-cancel-button { display: none; }
    .searchbox .clear { position: absolute; right: .5rem; top: 50%; transform: translateY(-50%); border: 0; background: var(--rule); color: var(--ink); width: 1.9rem; height: 1.9rem; border-radius: 50%; font-size: 1.1rem; line-height: 1; cursor: pointer; }
    .count { color: var(--muted); font-size: .95rem; white-space: nowrap; }
    .count b { color: var(--ink); }
    .teambar { display: flex; gap: .4rem; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }
    .teambar::-webkit-scrollbar { display: none; }
    .teambar button { flex: 0 0 auto; font-family: var(--display); font-weight: 900; font-size: 1.1rem; letter-spacing: .04em; min-height: 2.6rem; min-width: 3.9rem; padding: .2rem .7rem; cursor: pointer; background: #fff; color: var(--ink); border: 2px solid var(--rule); border-bottom: 5px solid var(--tc, var(--board)); }
    .teambar button:hover { border-color: var(--tc, var(--board)); }
    .teambar button[aria-pressed="true"] { background: var(--tc, var(--board)); color: var(--tf, #fff); border-color: var(--tc, var(--board)); }
    .teambar button[data-team=""] { --tc: var(--board); --tf: #fff; }
    .filters { display: flex; flex-wrap: wrap; gap: .5rem .9rem; align-items: center; }
    .seg { display: inline-flex; border: 2px solid var(--rule); border-radius: 999px; overflow: hidden; background: #fff; }
    .seg button { font: inherit; font-size: .92rem; border: 0; background: none; padding: .3rem .75rem; min-height: 2.3rem; cursor: pointer; color: var(--ink); white-space: nowrap; }
    .seg button + button { border-left: 1px solid var(--rule); }
    .seg button[aria-pressed="true"] { background: var(--board); color: var(--chalk); }
    .pickers { display: flex; flex-wrap: wrap; gap: .5rem .9rem; align-items: center; }
    .pickers label { display: inline-flex; align-items: center; gap: .4rem; font-size: .92rem; color: var(--muted); }
    .pickers select { font: inherit; font-size: .95rem; color: var(--ink); background: #fff; border: 2px solid var(--rule); border-radius: 6px; padding: .25rem .4rem; min-height: 2.3rem; }
    .toggle input { width: 1.1rem; height: 1.1rem; accent-color: var(--board); }
    .reset { font: inherit; font-size: .92rem; font-weight: 600; background: none; border: 0; color: var(--leather); text-decoration: underline; cursor: pointer; padding: .2rem; }
    .reset[hidden] { display: none; }
    .tpanel { margin: 1.25rem 0 .5rem; background: #fff; border: 1px solid var(--rule); border-left: 8px solid var(--tc); }
    .tp-share { padding: 0 1rem .2rem; }
    .tp-head { background: var(--tc); color: var(--tf); padding: .7rem 1rem; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: .25rem 1rem; }
    .wide .tp-head h3 { margin: 0; color: var(--tf); font-size: 1.7rem; }
    .wide .tp-head p { margin: 0; font-size: 1rem; }
    .wide .tp-lede { margin: .7rem 1rem 0; font-size: 1rem; color: var(--muted); }
    .tp-cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: .5rem 1.5rem; padding: .5rem 1rem 1rem; }
    .wide .tp-col h4 { margin: .4rem 0 .2rem; color: var(--board); }
    .tp-col ol { margin: 0; padding-left: 1.3rem; font-size: 1rem; }
    .tp-col li { margin: .15rem 0; }
    .tp-col li button { font: inherit; background: none; border: 0; padding: 0; color: var(--board); text-decoration: underline; text-underline-offset: 3px; cursor: pointer; text-align: left; }
    .tp-col li span { color: var(--muted); margin-left: .35rem; font-size: .92rem; white-space: nowrap; }
    .grid-title { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .25rem 1rem; }
    .empty { background: #fff; border: 1px dashed var(--rule); padding: 1.25rem; text-align: center; }
    .readme { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 19rem), 1fr)); gap: 1rem; margin: 1rem 0 0; }
    .readme > div { background: #fff; border: 1px solid var(--rule); padding: .9rem 1rem; }
    .wide .readme h3 { margin: 0 0 .3rem; font-size: 1.2rem; }
    .readme p { margin: 0; font-size: 1rem; }
    .trust { list-style: none; padding: 0; margin: .5rem 0 0; display: grid; gap: .5rem; }
    .trust li { background: #fff; border-left: 4px solid var(--rule); padding: .5rem .8rem; font-size: 1rem; }
    .trust li.ok { border-left-color: var(--good, #2f7d4a); }
    .trust li.weak { border-left-color: var(--willow); }
    .buyers { width: 100%; border-collapse: collapse; background: #fff; font-size: 1rem; }
    .buyers th, .buyers td { padding: .45rem .6rem; border-bottom: 1px solid var(--rule); text-align: left; font-variant-numeric: tabular-nums; }
    .buyers thead th { font-size: .85rem; color: var(--muted); font-weight: 600; }
    .fgrid .pcard[hidden] { display: none; }
    .tablescroll { overflow-x: auto; max-width: 100%; }
    .hero-sub { margin-top: .6rem !important; font-size: 1rem; }
    .hero-sub a { color: var(--willow); }
    .searchbox input:placeholder-shown + .clear { display: none; }
    @media (min-width: 64rem) and (min-height: 50rem) {
      .finder { position: sticky; top: 0; z-index: 20; }
      .wide section[id], .tpanel { scroll-margin-top: 13rem; }
    }
    @media (max-width: 40rem) {
      .teamgrid { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: .3rem; }
      .teamgrid a { font-size: 1rem; padding: .4rem 0; }
      .finder-inner { padding: .7rem 1rem .8rem; }
      .finder-top { grid-template-columns: minmax(0, 1fr); }
      .filters { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding-bottom: 2px; }
      .filters::-webkit-scrollbar { display: none; }
      .seg { flex: 0 0 auto; }
      /* The buyer table: a card per team (team and purse, open slots across, then the two
         chances side by side). Labels come from each cell's data-label; the header row stays
         in the markup for screen readers. */
      table.buyers, table.buyers tbody { display: block; background: none; }
      table.buyers thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
      table.buyers tbody { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(15.5rem, 100%), 1fr)); gap: .6rem; }
      table.buyers tr { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .45rem .75rem; align-items: center; background: #fff; border: 1px solid var(--rule); border-radius: 10px; padding: .7rem .85rem .8rem; }
      table.buyers th, table.buyers td { display: block; padding: 0; border: 0; font-size: 1rem; }
      table.buyers td:nth-of-type(1) { text-align: right; font-weight: 700; }
      table.buyers td:nth-of-type(2) { grid-column: 1 / -1; display: flex; justify-content: space-between; gap: .5rem; padding: .45rem 0; border-top: 1px solid var(--rule); border-bottom: 1px solid var(--rule); }
      table.buyers td:nth-of-type(n+2)::before { content: attr(data-label); font-family: var(--display); font-size: .95rem; font-weight: 600; letter-spacing: .01em; color: var(--muted); }
      table.buyers td:nth-of-type(n+3)::before { display: block; margin-bottom: .05rem; }
      table.buyers td:nth-of-type(n+3) { font-family: var(--display); font-weight: 800; font-size: 1.5rem; line-height: 1.1; }
      .fc-line { flex-wrap: wrap; }
      .pcard-top { grid-template-columns: auto minmax(0, 1fr); }
      .pcard-top .pcard-price { grid-column: 1 / -1; display: flex; justify-content: space-between; align-items: baseline; text-align: left; }
    }
"""

# Each team's ribbon shows only while that team is picked.
CSS += "".join(
    f'    body[data-team="{t}"] .fgrid .rib[data-t="{t}"] {{ display: block; }}\n'
    for t in COLOURS
)

JS = """
  (function () {
    // A phone shows one card per row, so it starts with a few and adds a few per tap.
    var NARROW = !!(window.matchMedia && window.matchMedia("(max-width: 40rem)").matches);
    var ROOT = "__ROOT__", FIRST = NARROW ? 8 : __FIRST__, STEP = NARROW ? 12 : __FIRST__;
    var grid = document.querySelector("[data-grid]");
    var cards = Array.prototype.slice.call(grid.children);
    var q = document.getElementById("q"), sortBy = document.getElementById("sort");
    var base = document.getElementById("base"), planOnly = document.getElementById("plan");
    var more = document.querySelector("[data-more]"), count = document.querySelector("[data-count]");
    var reset = document.querySelector("[data-reset]"), empty = document.querySelector("[data-empty]");
    var title = document.querySelector("[data-grid-title]");
    var state = { team: "", role: "", os: "", cap: "", all: false, limit: FIRST };
    var plans = new Map();
    cards.forEach(function (c) {
      var m = {};
      (c.dataset.plan || "").split(" ").forEach(function (s) {
        if (!s) return; var x = s.split(":"); m[x[0]] = [+x[1], +x[2]];
      });
      plans.set(c, m);
    });
    function fold(s) { return s.normalize("NFKD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase(); }
    function num(c, k) { var v = parseFloat(c.dataset[k]); return isNaN(v) ? -1 : v; }
    function inPlan(c) { return state.team ? !!plans.get(c)[state.team] : c.dataset.plan !== ""; }
    function teamRank(c) { var p = plans.get(c)[state.team]; return p ? p[0] * 1e5 - p[1] : 1e9; }
    function filtered() {
      return !!(q.value.trim() || state.role || state.os || state.cap || base.value || planOnly.checked);
    }
    function apply(write) {
      var text = fold(q.value.trim()), key = sortBy.value;
      var sorted = cards.slice().sort(function (a, b) {
        if (state.team && key === "lot") {
          var d = teamRank(a) - teamRank(b); if (d) return d;
        }
        if (key === "lot") return num(a, "lot") - num(b, "lot");
        return num(b, key) - num(a, key) || num(a, "lot") - num(b, "lot");
      });
      var shown = 0, matched = 0;
      var teamOnly = state.team && !filtered();
      sorted.forEach(function (c) {
        grid.appendChild(c);
        var ok = (!text || c.dataset.name.indexOf(text) !== -1) &&
          (!state.role || c.dataset.role === state.role) &&
          (state.os === "" || c.dataset.os === state.os) &&
          (state.cap === "" || c.dataset.cap === state.cap) &&
          (!base.value || c.dataset.base === base.value) &&
          (!planOnly.checked || inPlan(c)) &&
          (!teamOnly || state.all || inPlan(c));
        if (ok) matched++;
        var visible = ok && (state.all || text || shown < state.limit || teamOnly);
        if (visible) shown++;
        c.hidden = !visible;
      });
      var hiddenRest = teamOnly ? !state.all : (!state.all && !text && matched > state.limit);
      more.hidden = !hiddenRest;
      var left = matched - state.limit;
      more.textContent = teamOnly ? "Show every player, " + state.team + "'s targets first"
        : (left > STEP ? "Show " + STEP + " more (" + left + " to go)" : "Show the last " + left);
      count.innerHTML = "<b>" + matched + "</b> of " + cards.length + " players";
      empty.hidden = matched !== 0;
      reset.hidden = !(filtered() || state.team);
      title.textContent = state.team ? state.team + "'s targets, in plan order" : (key === "lot" ? "Every player, in auction order" : "Every player");
      if (state.team) document.body.setAttribute("data-team", state.team); else document.body.removeAttribute("data-team");
      document.querySelectorAll("[data-panel]").forEach(function (p) { p.hidden = p.dataset.panel !== state.team; });
      if (write !== false) writeURL();
    }
    function press(attr, value) {
      document.querySelectorAll("[" + attr + "]").forEach(function (x) { x.setAttribute("aria-pressed", String(x.getAttribute(attr) === value)); });
    }
    function setTeam(t) { state.team = t; state.all = false; state.limit = FIRST; press("data-team", t); }
    function group(attr, field) {
      document.querySelectorAll("[" + attr + "]").forEach(function (b) {
        b.addEventListener("click", function () {
          state[field] = b.getAttribute(attr); press(attr, state[field]);
          if (field === "team") { state.all = false; state.limit = FIRST; }
          apply();
        });
      });
    }
    function writeURL() {
      var u = new URLSearchParams();
      if (state.team) u.set("team", state.team);
      if (q.value.trim()) u.set("q", q.value.trim());
      if (state.role) u.set("role", state.role);
      if (state.os) u.set("origin", state.os === "1" ? "overseas" : "indian");
      if (state.cap) u.set("status", state.cap === "1" ? "capped" : "uncapped");
      if (base.value) u.set("base", base.value);
      if (planOnly.checked) u.set("planned", "1");
      if (sortBy.value !== "lot") u.set("sort", sortBy.value);
      var s = u.toString();
      history.replaceState(null, "", (s ? "?" + s : location.pathname) + location.hash);
    }
    function readURL() {
      var u = new URLSearchParams(location.search);
      var t = (u.get("team") || "").toUpperCase();
      if (document.querySelector('[data-team="' + t + '"]')) setTeam(t);
      if (u.get("q")) q.value = u.get("q");
      if (["bat", "bowl", "all", "keep"].indexOf(u.get("role")) !== -1) { state.role = u.get("role"); press("data-role-filter", state.role); }
      if (u.get("origin")) { state.os = u.get("origin") === "overseas" ? "1" : "0"; press("data-os-filter", state.os); }
      if (u.get("status")) { state.cap = u.get("status") === "capped" ? "1" : "0"; press("data-cap-filter", state.cap); }
      if (u.get("base") && base.querySelector('option[value="' + u.get("base") + '"]')) base.value = u.get("base");
      if (u.get("planned") === "1") planOnly.checked = true;
      if (u.get("sort") && sortBy.querySelector('option[value="' + u.get("sort") + '"]')) sortBy.value = u.get("sort");
    }
    function toGrid() { document.getElementById("players").scrollIntoView({ behavior: "smooth", block: "start" }); }
    function clearAll() {
      q.value = ""; state.role = state.os = state.cap = ""; base.value = ""; planOnly.checked = false; sortBy.value = "lot";
      press("data-role-filter", ""); press("data-os-filter", ""); press("data-cap-filter", "");
    }
    group("data-team", "team"); group("data-role-filter", "role");
    group("data-os-filter", "os"); group("data-cap-filter", "cap");
    q.addEventListener("input", function () { apply(); });
    [sortBy, base, planOnly].forEach(function (el) { el.addEventListener("change", function () { apply(); }); });
    document.querySelector("[data-clear]").addEventListener("click", function () { q.value = ""; q.focus(); apply(); });
    reset.addEventListener("click", function () { clearAll(); setTeam(""); apply(); });
    more.addEventListener("click", function () {
      if (state.team && !filtered()) state.all = true; else state.limit += STEP;
      apply();
    });
    var hlMore = document.querySelector("[data-hl-more]");
    if (hlMore) hlMore.addEventListener("click", function () {
      document.querySelector(".hls").classList.add("hls--open");
      hlMore.parentNode.remove();
    });
    document.querySelectorAll("[data-find]").forEach(function (b) {
      b.addEventListener("click", function () { clearAll(); q.value = b.getAttribute("data-find"); apply(); toGrid(); });
    });
    document.querySelectorAll("[data-pick]").forEach(function (b) {
      b.addEventListener("click", function (e) { e.preventDefault(); clearAll(); setTeam(b.getAttribute("data-pick")); apply(); toGrid(); });
    });
    document.querySelectorAll("[data-preset]").forEach(function (b) {
      b.addEventListener("click", function () {
        clearAll(); setTeam("");
        if (b.dataset.preset === "uncapped") { state.cap = "0"; press("data-cap-filter", "0"); sortBy.value = "points"; }
        if (b.dataset.preset === "stars") { base.value = base.options[1].value; sortBy.value = "points"; }
        apply(); toGrid();
      });
    });
    readURL(); apply(false);
    fetch(ROOT + "photos.json").then(function (r) { return r.ok ? r.json() : { photos: {} }; }).then(function (data) {
      var photos = data.photos || {}, used = {};
      document.querySelectorAll("[data-photo]").forEach(function (a) {
        var ph = photos[a.getAttribute("data-photo")];
        if (!ph) return;
        var img = new Image(); img.alt = ""; img.loading = "lazy"; img.src = ROOT + ph.file;
        img.onload = function () { a.replaceChildren(img); };
        used[a.getAttribute("data-photo")] = ph;
      });
      var names = Object.keys(used).sort();
      if (!names.length) return;
      var list = document.querySelector("[data-credit-list]");
      names.forEach(function (n) {
        var li = document.createElement("li"), link = document.createElement("a");
        link.href = used[n].page; link.rel = "noopener"; link.textContent = used[n].artist + ", " + used[n].licence;
        li.append(n + ": ", link); list.appendChild(li);
      });
      document.querySelector("[data-credits]").hidden = false;
    }).catch(function () {});
  })();
"""

SEARCH_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
    'aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
)


def render(root: str = "") -> str:
    """The page, with every site-relative link prefixed by ``root`` ("" or "../")."""
    players, teams = load()
    by_lot = sorted(players.values(), key=lambda p: p["lot"])
    cards = "\n".join(card(p) for p in by_lot)
    tiles = "\n".join(f"        {t}" for t in headlines(players, teams))
    hero_teams = "".join(
        f'<a href="{root}?team={t}#players" data-pick="{t}" style="{team_style(t)}" '
        f'title="{esc(NAMES[t])}">{t}</a>'
        for t in COLOURS
    )
    bar_teams = (
        '<button type="button" data-team="" aria-pressed="true">All teams</button>'
        + "".join(
            f'<button type="button" data-team="{t}" aria-pressed="false" style="{team_style(t)}" '
            f'title="{esc(NAMES[t])}">{t}</button>'
            for t in COLOURS
        )
    )
    url = SITE + SLUG
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": SITE + "#website",
                "name": "IPL 2027 Auction War Room",
                "url": SITE,
                "inLanguage": "en-IN",
            },
            {
                "@type": "WebPage",
                "name": TITLE,
                "url": url,
                "description": DESCRIPTION,
                "dateModified": "2026-12-15",
                "inLanguage": "en-IN",
                "isPartOf": {"@id": SITE + "#website"},
                "primaryImageOfPage": SITE + "assets/og-predictions.png",
            },
        ],
    }
    css = CSS
    js = JS.replace("__ROOT__", root).replace("__FIRST__", str(FIRST_SHOWN))
    n = len(players)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(TITLE)}</title>
  <meta name="description" content="{esc(DESCRIPTION)}">
  <meta name="author" content="Kshitij Vengurlekar">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#1f1b5e">
  <link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
  <link rel="manifest" href="{root}site.webmanifest">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="IPL 2027 Auction War Room">
  <meta property="og:locale" content="en_IN">
  <meta property="og:title" content="IPL 2027 auction predictions for all {n} players">
  <meta property="og:description" content="{esc(DESCRIPTION)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}assets/og-predictions.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{esc(SHARE_ALT)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="IPL 2027 auction predictions for all {n} players">
  <meta name="twitter:description" content="{esc(DESCRIPTION)}">
  <meta name="twitter:image" content="{SITE}assets/og-predictions.png">
  <meta name="twitter:image:alt" content="{esc(SHARE_ALT)}">
  <link rel="stylesheet" href="{root}style.css">
  <script>
    // Old links to the 2023 to 2026 results (which used to live here) carry ?view=, ?year= or a results sort.
    (function () {{
      var u = new URLSearchParams(location.search), s = u.get("sort");
      if (u.has("view") || u.has("year") || ["price", "jump-over-base", "above-baseline", "name"].indexOf(s) !== -1)
        location.replace("{root}{RESULTS}" + location.search + location.hash);
    }})();
  </script>
  <script type="application/ld+json">{json.dumps(ld)}</script>
  <style>{css}  </style>
</head>
<body>
  <a class="skip" href="#content">Skip to content</a>
  <header class="masthead">
    <div class="masthead-inner">
      <a class="wordmark" href="{root or "./"}" aria-label="IPL 2027 Auction War Room, home"><span>IPL 2027 Auction <em>War Room</em></span></a>
      <nav aria-label="Site">
        <a href="{root or "./"}" aria-current="page">2027 predictions</a>
        <a href="{root}ipl-2027-auction.html">2027 purses &amp; slots</a>
        <a href="{root}ipl-2027-bid-ceilings.html">2027 bid ceilings</a>
        <a href="{root}{RESULTS}">Past auction results</a>
        <a href="{root}project.html">About the project</a>
        <a href="{root}for-teams.html">For teams</a>
        <a href="{root}learn.html">How it was built</a>
        <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code</a>
      </nav>
    </div>
  </header>

  <section class="hero">
    <div class="hero-inner">
      <h1>IPL 2027 auction predictions: who your team should chase, and for how much</h1>
      <p>All {n} players going under the hammer at the mini auction on Wednesday 16 December 2026, from 11:00 IST. A price call for every one, from models trained on the 2023 to 2026 auctions and ball-by-ball records of recent T20 cricket.</p>
      <div class="share--dark share--hero" data-share data-share-label="Share with your group" data-share-text="IPL 2027 auction predictions: a price call and a walk-away bid for all {n} players, and who each team should chase."></div>
      <div class="pick">
        <span class="pick-label">Pick your team</span>
        <div class="teamgrid">{hero_teams}</div>
      </div>
      <p class="hero-sub">Or <a href="#headlines">read the headlines</a> · <a href="#players">search any player</a></p>
    </div>
  </section>

  <main id="content">
    <div class="wide" style="padding-left:1.5rem;padding-right:1.5rem">
      <section id="headlines">
        <h2>The headlines</h2>
        <p>What the models say about Wednesday's auction, frozen before the first bid.</p>
        <ul class="hls">
{tiles}
        </ul>
        <p class="hl-more"><button type="button" class="showmore" data-hl-more>Show more headlines</button></p>
      </section>
    </div>

    <div class="finder" id="players">
      <div class="finder-inner">
        <div class="finder-top">
          <div class="searchbox">
            {SEARCH_ICON}
            <label for="q" class="skip">Search players by name</label>
            <input id="q" type="search" placeholder="Search any player, e.g. Ghazanfar" autocomplete="off" spellcheck="false">
            <button type="button" class="clear" data-clear aria-label="Clear search">×</button>
          </div>
          <span class="count" data-count aria-live="polite"></span>
        </div>
        <div class="teambar" role="group" aria-label="Team">{bar_teams}</div>
        <div class="filters">
          <div class="seg" role="group" aria-label="Role">
            <button type="button" data-role-filter="" aria-pressed="true">All roles</button>
            <button type="button" data-role-filter="bat" aria-pressed="false">Batters</button>
            <button type="button" data-role-filter="bowl" aria-pressed="false">Bowlers</button>
            <button type="button" data-role-filter="all" aria-pressed="false">All-rounders</button>
            <button type="button" data-role-filter="keep" aria-pressed="false">Keepers</button>
          </div>
          <div class="seg" role="group" aria-label="Origin">
            <button type="button" data-os-filter="" aria-pressed="true">Indian &amp; overseas</button>
            <button type="button" data-os-filter="0" aria-pressed="false">Indian</button>
            <button type="button" data-os-filter="1" aria-pressed="false">Overseas</button>
          </div>
          <div class="seg" role="group" aria-label="Capped or uncapped">
            <button type="button" data-cap-filter="" aria-pressed="true">Capped &amp; uncapped</button>
            <button type="button" data-cap-filter="1" aria-pressed="false">Capped</button>
            <button type="button" data-cap-filter="0" aria-pressed="false">Uncapped</button>
          </div>
        </div>
        <div class="pickers">
          <label>Base price <select id="base"><option value="">Any</option>{base_options(players)}</select></label>
          <label>Sort <select id="sort">
            <option value="lot">Auction order</option>
            <option value="call">Highest price call</option>
            <option value="points">Most predicted points</option>
            <option value="wanted">Most wanted by teams</option>
            <option value="base">Highest base price</option>
            <option value="sell">Chance to sell</option>
          </select></label>
          <label class="toggle"><input type="checkbox" id="plan"> Only players in a team's plan</label>
          <button type="button" class="reset" data-reset hidden>Clear all</button>
        </div>
      </div>
    </div>

    <div class="wide" style="padding-left:1.5rem;padding-right:1.5rem">
{team_panels(players, teams)}
      <div class="grid-title"><h2 data-grid-title>Every player, in auction order</h2></div>
      <ul class="pgrid fgrid" data-grid>
{cards}
      </ul>
      <p class="empty" data-empty hidden>No player matches. Try fewer filters, or <button type="button" class="reset" onclick="document.querySelector('[data-reset]').click()">clear them all</button>.</p>
      <p style="text-align:center;margin-top:1rem"><button type="button" class="showmore" data-more>Show all players</button></p>

      <section id="read">
        <h2>How to read a card</h2>
        <div class="readme">
          <div><h3>Our price call</h3><p>What the model expects him to cost if he sells: the larger of what players at his base price usually fetch and the fair value of his predicted points, rounded down to a real bid.</p></div>
          <div><h3>Went for … to …</h3><p>Eight in ten players in his base-price band (₹30&nbsp;L; ₹40 to 75&nbsp;L; ₹1 to 1.5&nbsp;Cr; above that) sold inside this range at the 2023 to 2026 auctions.</p></div>
          <div><h3>First choice, walk away above</h3><p>Which teams' best squad plans include him, and the most any team should bid before walking away. Pick a team to see its own price and its backups. Every team values players the same way here, so the plans overlap.</p></div>
          <div><h3>Chance to sell</h3><p>In small print at the foot of each card. Most mini auction players go unsold and most sit between 15% and 30%, so it rarely separates one player from the next. A "Likely to sell" tag marks the few above 50%.</p></div>
        </div>
      </section>

      <section id="buyers">
        <h2>Who will buy? The ten teams</h2>
        <p>If a player sells, the chance each team is the buyer, for a typical Indian player at ₹30&nbsp;L and an overseas player at ₹2&nbsp;Cr. The model only knows each team's purse and open slots and the player's base price and nationality, not who he is, so the odds stay close to an even one in ten. Teams with more money and more empty slots buy more often.</p>
        <div class="tablescroll">
        <table class="buyers">
          <thead><tr>{buyer_head()}</tr></thead>
          <tbody>
{buyer_rows(players, teams)}
          </tbody>
        </table>
        </div>
        <p>Purses and slots are the official figures before the auction. See the <a href="{root}ipl-2027-auction.html">2027 auction page</a> for the rules, and every <a href="{root}ipl-2027-bid-ceilings.html">team's walk-away prices</a> by tier.</p>
      </section>

      <section id="trust">
        <h2>How good are these predictions?</h2>
        <p>Every part was tested on the 2023 and 2024 auctions it had not seen, against a simple rule of thumb. Here is how each did:</p>
        <ul class="trust">
          <li class="ok"><strong>Chance to sell</strong>: beat the simple rule (each base price's past sale rate) in both test auctions.</li>
          <li class="weak"><strong>Price range</strong>: the model did not beat the simple rule, so the range shown <em>is</em> the simple rule: what players at the same base price fetched.</li>
          <li class="weak"><strong>Predicted points and fair value</strong>: a recent-form baseline. A rough guide: for players with a record, the real price was typically three to four times away from the fair value in either direction.</li>
          <li class="weak"><strong>Buyer</strong>: slightly better than an even one-in-ten split.</li>
        </ul>
        <div data-share data-share-label="Lock in the call: share it before the auction" data-share-text="These IPL 2027 auction predictions were frozen before the first bid. Check back after 16 Dec to see how they did."></div>
        <p>These predictions were frozen before the auction (git tag <code>m6-freeze</code>). After 16 December we will score every one of them against what really happened and publish the result here, hits and misses alike. The method, data and code are all open: the <a href="{REPO}docs/methodology.md">full mathematical method</a>, <a href="{root}learn.html">how it was built</a>, the <a href="{REPO}reports/readiness-2027.md">readiness note</a>, and the downloads: <a href="{root}ceilings-2027.csv">ceilings and predictions (CSV)</a>, <a href="{root}buyer-forecast-2027.csv">buyer forecast (CSV)</a>.</p>
      </section>

      <div class="results-teaser">
        <p>Want to know how teams spent last time? Browse every 2023 to 2026 auction buy by team, role and nationality, against the model's baseline price.</p>
        <a href="{root}{RESULTS}">Open the past auction results</a>
      </div>

      <details class="credits" data-credits hidden>
        <summary>Photo credits</summary>
        <p>Player photos from Wikimedia Commons, used under the licences shown.</p>
        <ul data-credit-list></ul>
      </details>
      <p class="footer"><strong>Independent fan project, not affiliated with or endorsed by the IPL, the BCCI or any IPL team. Team names only identify the teams; no team logos are used.</strong> Figures come from iplt20.com and published media coverage; no figure here is an official IPL or BCCI statement. Fantasy points follow the project's own scoring (<a href="{REPO}rules/fantasy_points.json">rules</a>). Last updated {UPDATED}.<br>Built by Kshitij Vengurlekar · <a href="https://kshitijv.vercel.app/" rel="noopener">Portfolio</a> · <a href="https://www.linkedin.com/in/kshitijv97/" rel="noopener">LinkedIn</a> · <a href="https://github.com/KshitijV97/ipl-auction-war-room">Code on GitHub</a></p>
    </div>
  </main>
  <script>{js}  </script>
  <script src="{root}share.js" defer></script>
  <script data-goatcounter="https://kshitijv97.goatcounter.com/count"
          async src="//gc.zgo.at/count.js"></script>
</body>
</html>
"""


def redirect() -> str:
    """The first published address, kept so shared links still land."""
    url = SITE + SLUG
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>IPL 2027 auction predictions have moved | IPL 2027 Auction War Room</title>
  <link rel="canonical" href="{url}">
  <meta name="robots" content="noindex, follow">
  <meta http-equiv="refresh" content="0; url={SLUG}">
  <script>location.replace("{SLUG}" + location.search + location.hash);</script>
</head>
<body>
  <p>The IPL 2027 auction predictions are now at <a href="{SLUG}">{url}</a>.</p>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site", type=Path, required=True, help="the gh-pages checkout to write into"
    )
    args = parser.parse_args()
    (args.site / SLUG).mkdir(exist_ok=True)
    (args.site / "index.html").write_text(render(""), encoding="utf-8")
    (args.site / SLUG / "index.html").write_text(render("../"), encoding="utf-8")
    (args.site / OLD_PAGE).write_text(redirect(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
