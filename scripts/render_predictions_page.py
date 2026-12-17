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

Hindi and Marathi versions (words in site_text.py) are written to ``hi/`` and
``mr/``. English stays the default; the English page nudges visitors in India
towards them (see NUDGE_JS).

Usage: python scripts/render_predictions_page.py --site ../auction-war-room-pages
"""

import argparse
import csv
import html
import json
import math
import sys
import unicodedata
from pathlib import Path

from auction.ceiling.ilp import ladder
from auction.rules import load_rules

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_text import LANGS, NATIVE, NUDGE, TEXT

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
SCORECARD = (
    "ipl-2027-auction-scorecard.html"  # the 2027 predictions scored after the auction
)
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
NAMES = TEXT["en"]["teams"]
# Role in the sheet -> chip class and filter key; the label comes from site_text.
ROLE = {
    "Batter": ("chip--bat", "bat"),
    "Bowler": ("chip--bowl", "bowl"),
    "All-Rounder": ("chip--all", "all"),
    "Wicketkeeper": ("chip--keep", "keep"),
}
TITLE = TEXT["en"]["title"]
DESCRIPTION = TEXT["en"]["description"]


def esc(text) -> str:
    return html.escape(str(text))


def fold(text: str) -> str:
    """Lower-case and strip accents, so a search for "jose" finds "José"."""
    norm = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in norm if not unicodedata.combining(c))


def money(lakh: int, tx: dict = TEXT["en"]) -> str:
    """₹30 L below a crore, ₹5.75 Cr from a crore up; never broken across lines."""
    if lakh < 100:
        return f"₹{lakh}&nbsp;{tx['lakh']}"
    return f"₹{lakh / 100:.2f}&nbsp;{tx['crore']}"


def initials(name: str) -> str:
    parts = [p for p in name.replace("-", " ").split() if p[:1].isalpha()]
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def team_style(code: str) -> str:
    bg, fg = COLOURS.get(code, ("#52506b", "#fff"))
    return f"--tc:{bg};--tf:{fg}"


def team_tag(code: str) -> str:
    return f'<span class="teamtag" style="{team_style(code)}">{esc(code)}</span>'


def names_list(names: list[str], tx: dict = TEXT["en"]) -> str:
    return (
        names[0] if len(names) == 1 else ", ".join(names[:-1]) + tx["and"] + names[-1]
    )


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


def band_at(lo: int, hi: int, price: int) -> float:
    """Where ``price`` sits on the lo-to-hi bar, 0 to 100, on a log scale (prices
    spread over orders of magnitude); clamped to the bar's ends."""
    if hi <= lo:
        return 50.0
    at = (math.log(price) - math.log(lo)) / (math.log(hi) - math.log(lo)) * 100
    return round(min(100.0, max(0.0, at)), 1)


def card(p: dict, tx: dict = TEXT["en"]) -> str:
    chip, role_key = ROLE.get(p["role"], ("chip--all", "all"))
    label = tx["roles"].get(p["role"], p["role"])
    tags = [f'<span class="chip {chip}">{esc(label)}</span>']
    if p["overseas"]:
        tags.append(f'<span class="chip chip--os">{tx["chip_os"]}</span>')
    if not p["capped"]:
        tags.append(f'<span class="chip chip--un">{tx["chip_un"]}</span>')
    if p["sell"] is not None and p["sell"] >= LIKELY:
        tags.append(f'<span class="chip chip--likely">{tx["chip_likely"]}</span>')
    lo, _, hi = p["band"]
    lines = [
        (
            f'<div class="fc-range"><span class="fc-k">{tx["went_for"]}</span>'
            f'<div class="fc-bar" aria-hidden="true" style="--at:{band_at(lo, hi, p["expect"])}%"><i></i></div>'
            f'<div class="fc-ends"><span class="fc-v">{tx["range"].format(lo=money(lo, tx), hi=money(hi, tx))}</span>'
            f'<span class="fc-mark" aria-hidden="true">{tx["marker"]}</span></div></div>'
        )
    ]
    if p["calibrated"]:
        q10, q50, q90 = (round(v) for v in p["points"])
        lines.append(
            f'<p class="fc-line"><span class="fc-k">{tx["points"]}</span> '
            f'<span class="fc-v">{q50} <small>({tx["points_range"].format(lo=q10, hi=q90)})</small></span></p>'
        )
    else:
        lines.append(f'<p class="fc-line fc-note">{tx["no_record"]}</p>')
    if p["tier1"]:
        teams = " ".join(team_tag(t) for t in sorted(p["tier1"]))
        n = len(p["tier1"])
        head = tx["first_choice_1"] if n == 1 else tx["first_choice_n"].format(n=n)
        pips = "".join(
            '<i class="on"></i>' if i < n else "<i></i>" for i in range(len(COLOURS))
        )
        lines.append(
            f'<div class="fc-wanted"><span class="fc-k">{head}</span>'
            f'<span class="fc-pips" aria-hidden="true">{pips}</span>'
            f'<span class="fc-tags">{teams}</span></div>'
        )
    if p["best"]:
        price, at = p["best"]
        who = (
            team_tag(at[0])
            if len(at) == 1
            else f"<small>({tx['n_teams'].format(n=len(at))})</small>"
        )
        lines.append(
            f'<p class="fc-line"><span class="fc-k">{tx["walk_away"]}</span> '
            f'<span class="fc-v">{money(price, tx)} {who}</span></p>'
        )
    # One ribbon per team whose plan has him; CSS shows only the picked team's.
    ribbons = "".join(
        f'<p class="rib" data-t="{t}" style="{team_style(t)}"><b>{t}</b> '
        f"{tx['rib'].format(tier=tx['tiers'][tier], price=money(c, tx))}</p>"
        for t, (tier, c) in sorted(p["plans"].items())
    )
    plan = " ".join(f"{t}:{tier}:{c}" for t, (tier, c) in sorted(p["plans"].items()))
    sell = "" if p["sell"] is None else f"{p['sell']:.3f}"
    foot = (
        ""
        if p["sell"] is None
        else '<p class="fc-foot">'
        + tx["foot"].format(set=p["set"], lot=p["lot"], pct=round(p["sell"] * 100))
        + "</p>"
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
          <div class="fc-head">
            {avatar(p, "lg")}
            <div class="pcard-who"><span class="fc-name">{esc(p["name"])}</span><div class="pcard-tags">{"".join(tags)}</div></div>
            <span class="fc-lot" title="{tx["lot"]} {p["lot"]}">#{p["lot"]}</span>
          </div>
          <div class="fc-stats">
            <div class="fc-stat fc-stat--call"><span>{tx["call"]}</span><strong>{money(p["expect"], tx)}</strong></div>
            <div class="fc-stat"><span>{tx["base"]}</span><strong>{money(p["base"], tx)}</strong></div>
          </div>
          {"".join(lines)}
          {foot}
        </li>"""


def headlines(players: dict, teams: list[dict], tx: dict = TEXT["en"]) -> list[str]:
    """Six tiles of the page's most interesting calls, each computed from the data."""
    ps = list(players.values())
    tiles = []

    def m(lakh):
        return money(lakh, tx)

    def tile(kicker, title, body, faces, action):
        imgs = "".join(avatar(p, "md") for p in faces)
        return (
            f'<li class="hl"><div class="hl-faces">{imgs}</div>'
            f'<span class="hl-k">{kicker}</span><h3>{title}</h3><p>{body}</p>'
            f"{action}</li>"
        )

    def find(p):
        return f'<button type="button" class="hl-go" data-find="{esc(p["name"])}">{tx["find"]}</button>'

    wanted = max(ps, key=lambda p: (len(p["tier1"]), p["points"][1]))
    n = len(wanted["tier1"])
    name = esc(wanted["name"])
    tiles.append(
        tile(
            tx["hl_wanted_k"],
            tx["hl_wanted_all"].format(name=name)
            if n == 10
            else tx["hl_wanted_some"].format(n=n, name=name),
            tx["hl_wanted_body"].format(
                base=m(wanted["base"]),
                call=m(wanted["expect"]),
                top=m(wanted["best"][0]),
            ),
            [wanted],
            find(wanted),
        )
    )
    uncapped = [p for p in ps if p["calibrated"] and not p["capped"]]
    steal = max(uncapped, key=lambda p: p["points"][1])
    tiles.append(
        tile(
            tx["hl_bargain_k"],
            tx["hl_bargain_title"].format(
                name=esc(steal["name"]), base=m(steal["base"]), n=len(steal["tier1"])
            ),
            tx["hl_bargain_body"].format(
                pts=round(steal["points"][1]), call=m(steal["expect"])
            ),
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
            tx["hl_gems_k"],
            tx["hl_gems_title"].format(base=m(gems[0]["base"])),
            tx["hl_gems_body"].format(
                names=names_list([esc(p["name"]) for p in gems], tx),
                n=min(len(p["tier1"]) for p in gems),
            ),
            gems,
            f'<button type="button" class="hl-go" data-preset="uncapped">{tx["hl_gems_go"]}</button>',
        )
    )
    dear = max(
        (p for p in ps if p["best"]), key=lambda p: (p["best"][0], p["points"][1])
    )
    price, at = dear["best"]
    whose = (
        tx["hl_dear_whose_names"].format(names=names_list(at, tx))
        if len(at) <= 3
        else tx["hl_dear_whose_n"].format(n=len(at))
    )
    tiles.append(
        tile(
            tx["hl_dear_k"],
            tx["hl_dear_title"].format(price=m(price), name=esc(dear["name"])),
            tx["hl_dear_body"].format(whose=whose, call=m(dear["expect"])),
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
            tx["hl_stars_k"],
            tx["hl_stars_title"].format(k=unplanned, n=len(stars), base=m(top_base)),
            tx["hl_stars_body"].format(
                names=names_list([esc(p["name"]) for p in skipped[:4]], tx),
                call=m(skipped[0]["expect"]),
            ),
            skipped[:3],
            f'<button type="button" class="hl-go" data-preset="stars">{tx["hl_stars_go"].format(base=m(top_base))}</button>',
        )
    )
    rich = max(teams, key=lambda t: int(t["starting_purse"]))
    poor = min(teams, key=lambda t: int(t["starting_purse"]))
    tiles.append(
        f'<li class="hl hl--team"><div class="hl-faces">{team_tag(rich["team"])} {team_tag(poor["team"])}</div>'
        f'<span class="hl-k">{tx["hl_purse_k"]}</span>'
        f"<h3>{tx['hl_purse_title'].format(team=esc(tx['teams'][rich['team']]), purse=m(int(rich['starting_purse'])))}</h3>"
        "<p>"
        + tx["hl_purse_body"].format(
            slots=rich["slots"],
            poor=esc(tx["teams"][poor["team"]]),
            poor_purse=m(int(poor["starting_purse"])),
            poor_slots=poor["slots"],
        )
        + "</p>"
        f'<button type="button" class="hl-go" data-pick="{rich["team"]}">{esc(tx["hl_purse_go"].format(code=rich["team"]))}</button></li>'
    )
    return tiles


def team_panels(players: dict, teams: list[dict], tx: dict = TEXT["en"]) -> str:
    out = []
    for t in sorted(teams, key=lambda t: t["team"]):
        code = t["team"]
        tiers = {"1": [], "2": [], "3": []}
        for p in players.values():
            if code in p["plans"]:
                tier, c = p["plans"][code]
                tiers[tier].append((c, p))
        cols = []
        for tier, label in zip(("1", "2", "3"), tx["tp_tiers"]):
            items = "".join(
                f'<li><button type="button" data-find="{esc(p["name"])}">{esc(p["name"])}</button>'
                f"<span>{tx['tp_up_to'].format(price=money(c, tx))}</span></li>"
                for c, p in sorted(tiers[tier], key=lambda cp: (-cp[0], cp[1]["lot"]))
            )
            cols.append(f'<div class="tp-col"><h4>{label}</h4><ol>{items}</ol></div>')
        head = tx["tp_head"].format(
            purse=money(int(t["starting_purse"]), tx),
            slots=t["slots"],
            os=t["os_slots"],
        )
        out.append(
            f'      <section class="tpanel" data-panel="{code}" style="{team_style(code)}" hidden>\n'
            f'        <div class="tp-head"><h3>{esc(tx["teams"][code])}</h3><p>{head}</p></div>\n'
            f'        <p class="tp-lede">{tx["tp_lede"].format(code=code)}</p>\n'
            f'        <div class="tp-cols">{"".join(cols)}</div>\n'
            f'        <div class="tp-share" data-share data-share-team="{code}" '
            f'data-share-label="{esc(tx["tp_share_label"].format(code=code))}" '
            f'data-share-text="{esc(tx["tp_share_text"].format(team=tx["teams"][code]))}"></div>\n'
            f"      </section>"
        )
    return "\n".join(out)


def buyer_cols(tx: dict = TEXT["en"]) -> tuple:
    """The buyer table's columns. On phones each row becomes a card and every cell
    shows its header as a label (data-label), so the two always read the same."""
    m30 = html.unescape(money(30, tx))
    m200 = html.unescape(money(200, tx))
    return tuple(c.format(m30=m30, m200=m200) for c in tx["buyer_cols"])


BUYER_COLS = buyer_cols()


def buyer_head(tx: dict = TEXT["en"]) -> str:
    return "".join(
        f'<th scope="col">{esc(c).replace(chr(0xA0), "&nbsp;")}</th>'
        for c in buyer_cols(tx)
    )


def buyer_rows(players: dict, teams: list[dict], tx: dict = TEXT["en"]) -> str:
    def example(base: int, overseas: bool):
        for p in sorted(players.values(), key=lambda p: p["lot"]):
            if p["base"] == base and p["overseas"] == overseas:
                return dict(p["buyers"])
        return {}

    indian, overseas = example(30, False), example(200, True)
    labels = buyer_cols(tx)[1:]
    rows = []
    for t in sorted(teams, key=lambda t: -indian.get(t["team"], 0)):
        code = t["team"]
        values = (
            money(int(t["starting_purse"]), tx),
            tx["slots_cell"].format(slots=t["slots"], os=t["os_slots"]),
            *(f"{probs.get(code, 0) * 100:.0f}%" for probs in (indian, overseas)),
        )
        cells = "".join(
            f'<td data-label="{esc(label)}">{v}</td>'
            for label, v in zip(labels, values)
        )
        rows.append(f'          <tr><th scope="row">{team_tag(code)}</th>{cells}</tr>')
    return "\n".join(rows)


def base_options(players: dict, tx: dict = TEXT["en"]) -> str:
    bases = sorted({p["base"] for p in players.values()}, reverse=True)
    return "".join(f'<option value="{b}">{money(b, tx)}</option>' for b in bases)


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
    /* Player cards: a dark header band (photo, name, lot), the price call as the hero
       number, where it sits in the base-price range, and a ten-pip demand meter. */
    .fcard { border: 1px solid var(--rule); border-radius: 14px; overflow: hidden; padding: 0 1rem .85rem; gap: .65rem; position: relative; align-content: start; box-shadow: 0 1px 2px rgba(19, 16, 61, .06); transition: transform .15s ease, box-shadow .15s ease; }
    .fcard:hover { transform: translateY(-2px); box-shadow: 0 12px 26px rgba(19, 16, 61, .14); }
    .fc-head { margin: 0 -1rem; padding: .85rem 1rem; background: var(--board) var(--board-grad); color: var(--chalk); display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: .8rem; align-items: center; }
    .fc-head .avatar { width: 3.75rem; height: 3.75rem; border: 3px solid var(--willow); box-shadow: 0 0 0 4px rgba(255, 255, 255, .1); }
    .fc-name { display: block; font-family: var(--display); font-weight: 800; font-size: 1.5rem; line-height: 1.02; letter-spacing: .01em; overflow-wrap: anywhere; }
    .fc-head .pcard-tags { margin-top: .35rem; }
    .fc-head .chip { box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .4); }
    .fc-head .chip--un { background: rgba(255, 255, 255, .92); }
    .fc-lot { align-self: start; font-family: var(--display); font-weight: 800; font-size: 1rem; color: var(--willow); background: rgba(255, 255, 255, .1); border-radius: 999px; padding: .1rem .55rem; white-space: nowrap; font-variant-numeric: tabular-nums; }
    .fc-stats { display: grid; grid-template-columns: minmax(0, 1.45fr) minmax(0, 1fr); gap: .5rem; }
    .fc-stat { background: var(--page); border-radius: 10px; padding: .5rem .7rem .55rem; display: flex; flex-direction: column; justify-content: space-between; gap: .2rem; min-width: 0; }
    .fc-stat span { color: var(--muted); font-size: .8rem; line-height: 1.25; }
    .fc-stat strong { font-family: var(--display); font-weight: 900; font-size: 1.45rem; line-height: 1; color: var(--board); font-variant-numeric: tabular-nums; }
    .fc-stat--call { background: linear-gradient(135deg, #fff7de, #ffe7a3); box-shadow: inset 0 0 0 1px #efcb63; }
    .fc-stat--call span { color: #6b5212; }
    .fc-stat--call strong { font-size: 1.9rem; color: var(--board-deep); }
    .fc-range { display: grid; gap: .3rem; }
    .fc-bar { position: relative; height: .45rem; border-radius: 999px; background: linear-gradient(90deg, #dcd9f2, #8e85d8 60%, var(--board)); margin: .2rem .45rem 0; }
    .fc-bar i { position: absolute; top: 50%; left: var(--at); width: .85rem; height: .85rem; background: var(--willow); border: 2px solid var(--board-deep); border-radius: 2px; transform: translate(-50%, -50%) rotate(45deg); }
    .fc-ends { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .1rem .75rem; font-size: .9rem; }
    .fc-ends .fc-v { text-align: left; }
    .fc-mark { color: var(--muted); font-size: .8rem; }
    .fc-pips { display: flex; gap: 3px; }
    .fc-pips i { flex: 1; height: .4rem; border-radius: 999px; background: var(--rule); }
    .fc-pips i.on { background: var(--willow); box-shadow: inset 0 0 0 1px #d99a10; }
    .fc-tags { display: flex; flex-wrap: wrap; gap: .3rem; }
    @media (prefers-reduced-motion: reduce) { .fcard, .fcard:hover { transition: none; transform: none; } }
    /* Language strip: the India-only nudge on the English page, the switcher on hi/mr. */
    .langbar { background: #fff8e6; border-bottom: 1px solid #f0dca4; font-size: .92rem; }
    .langbar[hidden] { display: none; }
    .langbar-inner { max-width: 72rem; margin: 0 auto; padding: .35rem 1.5rem; display: flex; flex-wrap: wrap; align-items: center; gap: .2rem .6rem; color: var(--muted); }
    .langbar a { font-weight: 600; }
    .langbar a[aria-current] { color: var(--ink); text-decoration: none; }
    .langbar-alt { font-weight: 400 !important; color: var(--muted); }
    .langbar-x { margin-left: auto; border: 0; background: none; font-size: 1.2rem; line-height: 1; color: var(--muted); cursor: pointer; padding: .1rem .35rem; }
    .wide--tight { padding-left: 0; padding-right: 0; }
    .fc-k { color: var(--muted); font-size: .85rem; }
    .fc-v { font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }
    .fc-v small { color: var(--muted); font-weight: 400; }
    .fc-line { display: flex; justify-content: space-between; align-items: baseline; gap: .75rem; margin: 0; font-size: .95rem; line-height: 1.35; }
    .fc-note { display: block; color: var(--muted); font-size: .85rem; font-style: italic; }
    .fc-wanted { margin: 0; display: grid; gap: .35rem; font-size: .95rem; }
    .fc-foot { margin: .15rem 0 0; color: var(--muted); font-size: .8rem; border-top: 1px dashed var(--rule); padding-top: .4rem; }
    .rib { display: none; margin: 0 -1rem -.65rem; padding: .35rem 1rem; background: var(--tc); color: var(--tf); font-size: .9rem; line-height: 1.3; }
    .rib b { font-family: var(--display); font-weight: 900; letter-spacing: .04em; margin-right: .2rem; }
    .finder { background: #fff; border-bottom: 1px solid var(--rule); box-shadow: 0 2px 8px rgba(19, 16, 61, .08); margin: 0 -1.5rem; }
    .finder-inner { max-width: 75rem; margin: 0 auto; padding: .8rem 1.5rem .9rem; display: grid; gap: .7rem; }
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
    .showmore[hidden] { display: none; }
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
    .hero p.hero-over { display: inline-block; margin: 0 0 .9rem !important; padding: .35rem .75rem; background: var(--willow); color: #1f1b5e; font-weight: 600; font-size: .98rem; border-radius: 3px; }
    .hero p.hero-over a { color: #1f1b5e; text-decoration: underline; font-weight: 800; }
    .searchbox input:placeholder-shown + .clear { display: none; }
    @media (min-width: 64rem) and (min-height: 50rem) {
      .finder { position: sticky; top: 0; z-index: 20; }
      .wide section[id], .tpanel { scroll-margin-top: 13rem; }
    }
    @media (max-width: 40rem) {
      .teamgrid { grid-template-columns: repeat(5, minmax(0, 1fr)); gap: .3rem; }
      .teamgrid a { font-size: 1rem; padding: .4rem 0; }
      main { padding: 0 1rem; }
      .finder { margin: 0 -1rem; }
      .langbar-inner { padding: .35rem 1rem; }
      .finder-inner { padding: .7rem 1rem .8rem; }
      /* Every team button visible at once: All teams across two columns, then 4 + 6. */
      .teambar { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: .3rem; overflow: visible; }
      .teambar button { min-width: 0; padding: .2rem 0; font-size: 1rem; }
      .teambar button[data-team=""] { grid-column: span 2; }
      .finder-top { grid-template-columns: minmax(0, 1fr); }
      .seg { flex-wrap: wrap; border-radius: 14px; }
      .seg button { flex: 1 1 auto; }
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
      .fc-name { font-size: 1.35rem; }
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
    var T = __TEXT__;
    function say(k, o) { return T[k].replace(/\\{(\\w+)\\}/g, function (_, x) { return o[x]; }); }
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
      var left = Math.max(0, matched - state.limit);
      more.textContent = teamOnly ? say("more_team", { team: state.team })
        : (left > STEP ? say("more_n", { step: STEP, left: left }) : say("more_last", { left: left }));
      count.innerHTML = say("count", { m: matched, total: cards.length });
      empty.hidden = matched !== 0;
      reset.hidden = !(filtered() || state.team);
      // With a search or filter on, the grid is not just the team's plan: say so.
      title.textContent = state.team && !filtered() ? say("title_team", { team: state.team })
        : state.team && key === "lot" ? say("title_team_search", { team: state.team })
        : say(key === "lot" ? "title_lot" : "title_all", {});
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


def lang_url(lang: str) -> str:
    """The canonical address of the page in ``lang``."""
    return SITE + (SLUG if lang == "en" else f"{lang}/")


def lang_bar(root: str, lang: str) -> str:
    """Hindi and Marathi pages: a slim strip to switch language, English first.
    The English page gets only the India-only nudge (NUDGE_JS) instead."""
    if lang == "en":
        nudge = json.dumps({k: list(v) for k, v in NUDGE.items()}, ensure_ascii=False)
        return (
            '  <div class="langbar" data-nudge hidden>'
            f'<script type="application/json" data-nudge-text>{nudge}</script></div>\n'
        )
    links = []
    for code in LANGS:
        href = root if code == "en" else f"{root}{code}/"
        if code == lang:
            links.append(
                f'<a href="{href}" lang="{code}" aria-current="true">{NATIVE[code]}</a>'
            )
        else:
            links.append(
                f'<a href="{href}" lang="{code}" hreflang="{code}" data-keep-query>{NATIVE[code]}</a>'
            )
    return (
        f'  <nav class="langbar" aria-label="{TEXT[lang]["lang_label"]}">'
        f'<div class="langbar-inner">{" · ".join(links)}</div></nav>\n'
    )


# English page only: offer Hindi or Marathi to visitors whose browser says they are
# in India (time zone Asia/Kolkata), and to nobody else. Marathi first when the
# browser lists Marathi among its languages, else Hindi. No location lookup leaves
# the browser. Dismissing it hides it for good on this device.
NUDGE_JS = """
  (function () {
    var bar = document.querySelector("[data-nudge]");
    if (!bar) return;
    try { if (localStorage.getItem("langNudge") === "off") return; } catch (e) {}
    var tz = "";
    try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
    if (tz !== "Asia/Kolkata" && tz !== "Asia/Calcutta") return;
    var text = JSON.parse(bar.querySelector("[data-nudge-text]").textContent);
    var langs = (navigator.languages || [navigator.language || ""]).join(",").toLowerCase();
    var order = /(^|,)mr\\b/.test(langs) ? ["mr", "hi"] : ["hi", "mr"];
    var inner = document.createElement("div"); inner.className = "langbar-inner";
    var first = order[0], second = order[1];
    function link(code, label) {
      var a = document.createElement("a");
      a.href = "__ROOT__" + code + "/" + location.search + location.hash;
      a.lang = code; a.hreflang = code; a.textContent = label;
      return a;
    }
    var say = document.createElement("span"); say.lang = first; say.textContent = text[first][0] + " ";
    var other = link(second, second === "hi" ? "हिंदी" : "मराठी");
    other.className = "langbar-alt";
    var close = document.createElement("button");
    close.type = "button"; close.className = "langbar-x"; close.setAttribute("aria-label", "Close"); close.textContent = "×";
    close.addEventListener("click", function () {
      bar.hidden = true;
      try { localStorage.setItem("langNudge", "off"); } catch (e) {}
    });
    inner.append(say, link(first, text[first][1] + " →"), other, close);
    bar.appendChild(inner); bar.hidden = false;
  })();
"""

DEVANAGARI_CSS = """
    :root { --display: "Big Shoulders Display", "Mukta", "Arial Narrow", sans-serif; --body: "Source Serif 4", "Mukta", Georgia, serif; }
    body * { letter-spacing: normal !important; }
    .hero h1 { font-size: clamp(1.75rem, 4.2vw, 2.7rem); line-height: 1.2; max-width: 26ch; }
    .wide h2, .wide h3, .wide h4, .hl h3, .fc-name, .tp-head h3 { line-height: 1.3 !important; }
    .wide h2 { font-size: clamp(1.5rem, 3.4vw, 1.9rem); }
    .wide .hl h3 { font-size: 1.25rem; }
    .pick-label, .hl-k, .fc-name { line-height: 1.35; }
"""


def render(root: str = "", lang: str = "en") -> str:
    """The page in ``lang``, with every site-relative link prefixed by ``root``
    ("" or "../")."""
    tx = TEXT[lang]
    players, teams = load()
    by_lot = sorted(players.values(), key=lambda p: p["lot"])
    cards = "\n".join(card(p, tx) for p in by_lot)
    tiles = "\n".join(f"        {t}" for t in headlines(players, teams, tx))
    names = tx["teams"]
    hero_teams = "".join(
        f'<a href="?team={t}#players" data-pick="{t}" style="{team_style(t)}" '
        f'title="{esc(names[t])}">{t}</a>'
        for t in COLOURS
    )
    bar_teams = (
        f'<button type="button" data-team="" aria-pressed="true">{tx["all_teams"]}</button>'
        + "".join(
            f'<button type="button" data-team="{t}" aria-pressed="false" style="{team_style(t)}" '
            f'title="{esc(names[t])}">{t}</button>'
            for t in COLOURS
        )
    )
    url = lang_url(lang)
    title, description = tx["title"], tx["description"]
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
                "name": title,
                "url": url,
                "description": description,
                "dateModified": "2026-12-15",
                "inLanguage": tx["in_language"],
                "isPartOf": {"@id": SITE + "#website"},
                "primaryImageOfPage": SITE + "assets/og-predictions.png",
            },
        ],
    }
    alternates = (
        "\n".join(
            f'  <link rel="alternate" hreflang="{code}" href="{lang_url(code)}">'
            for code in LANGS
        )
        + f'\n  <link rel="alternate" hreflang="x-default" href="{lang_url("en")}">'
    )
    css = CSS + (DEVANAGARI_CSS if lang != "en" else "")
    fonts = (
        ""
        if lang == "en"
        else '  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Mukta:wght@400;600;800&display=swap">\n'
    )
    js = (
        JS.replace("__ROOT__", root)
        .replace("__FIRST__", str(FIRST_SHOWN))
        .replace("__TEXT__", json.dumps(tx["js"], ensure_ascii=False))
    )
    if lang == "en":
        js += NUDGE_JS.replace("__ROOT__", root)
    else:
        # Switching language keeps the picked team, filters and anchor.
        js += """
  document.querySelectorAll("[data-keep-query]").forEach(function (a) {
    a.addEventListener("click", function () { a.href = a.getAttribute("href") + location.search + location.hash; });
  });
"""
    n = len(players)
    m30, m200 = money(30, tx), money(200, tx)
    nav = tx["nav"]
    home = root or "./"
    readme = "".join(
        f"<div><h3>{h}</h3><p>{p.format(m30=m30)}</p></div>" for h, p in tx["read"]
    )
    trust = "".join(f'<li class="{k}">{t}</li>' for k, t in tx["trust"])
    roles = tuple(zip(("", "bat", "bowl", "all", "keep"), tx["role_f"]))
    origins = tuple(zip(("", "0", "1"), tx["origin_f"]))
    caps = tuple(zip(("", "1", "0"), tx["cap_f"]))

    def seg(attr, label, opts):
        buttons = "".join(
            f'<button type="button" {attr}="{v}" aria-pressed="{str(not v).lower()}">{t}</button>'
            for v, t in opts
        )
        return f'<div class="seg" role="group" aria-label="{label}">{buttons}</div>'

    sorts = "".join(
        f'<option value="{v}">{t}</option>'
        for v, t in zip(
            ("lot", "call", "points", "wanted", "base", "sell"), tx["sorts"]
        )
    )
    page_home = f"{root}{lang}/" if lang != "en" else home
    return f"""<!DOCTYPE html>
<html lang="{tx["html_lang"]}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <meta name="author" content="Kshitij Vengurlekar">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <link rel="canonical" href="{url}">
{alternates}
  <meta name="theme-color" content="#1f1b5e">
  <link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
  <link rel="manifest" href="{root}site.webmanifest">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="IPL 2027 Auction War Room">
  <meta property="og:locale" content="{tx["locale"]}">
  <meta property="og:title" content="{esc(tx["og_title"].format(n=n))}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}assets/og-predictions.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{esc(tx["share_alt"])}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(tx["og_title"].format(n=n))}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{SITE}assets/og-predictions.png">
  <meta name="twitter:image:alt" content="{esc(tx["share_alt"])}">
  <link rel="stylesheet" href="{root}style.css">
{fonts}  <script>
    // Old links to the 2023 to 2026 results (which used to live here) carry ?view=, ?year= or a results sort.
    (function () {{
      var u = new URLSearchParams(location.search), s = u.get("sort");
      if (u.has("view") || u.has("year") || ["price", "jump-over-base", "above-baseline", "name"].indexOf(s) !== -1)
        location.replace("{root}{RESULTS}" + location.search + location.hash);
    }})();
  </script>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <style>{css}  </style>
</head>
<body>
  <a class="skip" href="#content">{tx["skip"]}</a>
  <header class="masthead">
    <div class="masthead-inner">
      <a class="wordmark" href="{page_home}" aria-label="{tx["home_label"]}" lang="en"><span>IPL 2027 Auction <em>War Room</em></span></a>
      <nav aria-label="Site">
        <a href="{page_home}" aria-current="page">{nav[0]}</a>
        <a href="{root}{SCORECARD}">{nav[1]}</a>
        <a href="{root}ipl-2027-auction.html">{nav[2]}</a>
        <a href="{root}ipl-2027-bid-ceilings.html">{nav[3]}</a>
        <a href="{root}{RESULTS}">{nav[4]}</a>
        <a href="{root}project.html">{nav[5]}</a>
        <a href="{root}for-teams.html">{nav[6]}</a>
        <a href="{root}learn.html">{nav[7]}</a>
        <a href="https://github.com/KshitijV97/ipl-auction-war-room">{nav[8]}</a>
      </nav>
    </div>
  </header>
{lang_bar(root, lang)}
  <section class="hero">
    <div class="hero-inner">
      <p class="hero-over">{tx["over"].format(root=root)}</p>
      <h1>{tx["h1"]}</h1>
      <p>{tx["hero_p"].format(n=n)}</p>
      <div class="share--dark share--hero" data-share data-share-label="{esc(tx["hero_share_label"])}" data-share-text="{esc(tx["hero_share_text"].format(n=n))}"></div>
      <div class="pick">
        <span class="pick-label">{tx["pick"]}</span>
        <div class="teamgrid">{hero_teams}</div>
      </div>
      <p class="hero-sub">{tx["hero_sub"]}</p>
    </div>
  </section>

  <main id="content">
    <div class="wide wide--tight">
      <section id="headlines">
        <h2>{tx["hl_h2"]}</h2>
        <p>{tx["hl_p"]}</p>
        <ul class="hls">
{tiles}
        </ul>
        <p class="hl-more"><button type="button" class="showmore" data-hl-more>{tx["hl_more"]}</button></p>
      </section>
    </div>

    <div class="finder" id="players">
      <div class="finder-inner">
        <div class="finder-top">
          <div class="searchbox">
            {SEARCH_ICON}
            <label for="q" class="skip">{tx["search_label"]}</label>
            <input id="q" type="search" placeholder="{esc(tx["search_ph"])}" autocomplete="off" spellcheck="false">
            <button type="button" class="clear" data-clear aria-label="{tx["clear_search"]}">×</button>
          </div>
          <span class="count" data-count aria-live="polite"></span>
        </div>
        <div class="teambar" role="group" aria-label="{tx["g_team"]}">{bar_teams}</div>
        <div class="filters">
          {seg("data-role-filter", tx["g_role"], roles)}
          {seg("data-os-filter", tx["g_origin"], origins)}
          {seg("data-cap-filter", tx["g_cap"], caps)}
        </div>
        <div class="pickers">
          <label>{tx["base_label"]} <select id="base"><option value="">{tx["any"]}</option>{base_options(players, tx)}</select></label>
          <label>{tx["sort_label"]} <select id="sort">{sorts}</select></label>
          <label class="toggle"><input type="checkbox" id="plan"> {tx["plan_only"]}</label>
          <button type="button" class="reset" data-reset hidden>{tx["clear_all"]}</button>
        </div>
      </div>
    </div>

    <div class="wide wide--tight">
{team_panels(players, teams, tx)}
      <div class="grid-title"><h2 data-grid-title>{tx["js"]["title_lot"]}</h2></div>
      <ul class="pgrid fgrid" data-grid>
{cards}
      </ul>
      <p class="empty" data-empty hidden>{tx["empty"]}</p>
      <p style="text-align:center;margin-top:1rem"><button type="button" class="showmore" data-more>{tx["show_all"]}</button></p>

      <section id="read">
        <h2>{tx["read_h2"]}</h2>
        <div class="readme">{readme}</div>
      </section>

      <section id="buyers">
        <h2>{tx["buyers_h2"]}</h2>
        <p>{tx["buyers_p"].format(m30=m30, m200=m200)}</p>
        <div class="tablescroll">
        <table class="buyers">
          <thead><tr>{buyer_head(tx)}</tr></thead>
          <tbody>
{buyer_rows(players, teams, tx)}
          </tbody>
        </table>
        </div>
        <p>{tx["buyers_after"].format(root=root)}</p>
      </section>

      <section id="trust">
        <h2>{tx["trust_h2"]}</h2>
        <p>{tx["trust_p"]}</p>
        <ul class="trust">{trust}</ul>
        <div data-share data-share-label="{esc(tx["lock_label"])}" data-share-text="{esc(tx["lock_text"])}"></div>
        <p>{tx["trust_after"].format(root=root, repo=REPO)}</p>
      </section>

      <div class="results-teaser">
        <p>{tx["teaser"]}</p>
        <a href="{root}{RESULTS}">{tx["teaser_go"]}</a>
      </div>

      <details class="credits" data-credits hidden>
        <summary>{tx["credits"]}</summary>
        <p>{tx["credits_p"]}</p>
        <ul data-credit-list></ul>
      </details>
      <p class="footer">{tx["footer"].format(repo=REPO, updated=tx["updated"])}<br>{tx["built_by"]} · <a href="https://kshitijv.vercel.app/" rel="noopener">{tx["portfolio"]}</a> · <a href="https://www.linkedin.com/in/kshitijv97/" rel="noopener">LinkedIn</a> · <a href="https://github.com/KshitijV97/ipl-auction-war-room">{tx["code_gh"]}</a></p>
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
    for lang in LANGS[1:]:
        (args.site / lang).mkdir(exist_ok=True)
        (args.site / lang / "index.html").write_text(
            render("../", lang), encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
