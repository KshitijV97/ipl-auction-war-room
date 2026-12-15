<h1 align="center">IPL Auction War Room</h1>

<p align="center"><strong>Open data and models for the IPL 2027 Mini Auction (16 December 2026): team purses, open slots, who sells, the likely price band and which team buys.</strong></p>

<p align="center">
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/"><img alt="Project site" src="https://img.shields.io/badge/site-IPL%202027%20auction-1f1b5e"></a>
  <a href="https://github.com/KshitijV97/ipl-auction-war-room/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/KshitijV97/ipl-auction-war-room/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12 and 3.13" src="https://img.shields.io/badge/python-3.12%20%7C%203.13-cdb37a">
</p>

<p align="center">
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/ipl-2027-auction-predictions/">IPL 2027 auction predictions</a> ·
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/ipl-2027-bid-ceilings.html">Bid ceilings by team</a> ·
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/ipl-2027-auction.html">Purses and slots</a> ·
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/ipl-auction-results.html">Results 2023 to 2026</a> ·
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/for-teams.html">For team analysts</a> ·
  <a href="https://kshitijv97.github.io/ipl-auction-war-room/learn.html">How to model the IPL auction</a>
</p>

An independent fan project, not affiliated with the IPL, the BCCI or any team; no figure here is an official statement.

## What it does

Models the IPL player auction: which players sell, for roughly how much, who is likely to buy, and what a player is worth. The aim is a defensible bid ceiling for each player at the **2027 Mini Auction on 16 December 2026**.

Most public price models train on player statistics and stop. This project treats the auction as a sequential game under hard rules (purse, squad size, overseas cap, bid ladder), tests every model against a plain baseline, and keeps the 2026 auction locked away until one recorded backtest.

Public site: <https://kshitijv97.github.io/ipl-auction-war-room/>. The home page shows the 2027 predictions for all 282 players: a price call if he sells, the price range for players at his base price, predicted fantasy points, which teams have him as a first choice, and a walk-away bid, with a team picker for each team's own ceilings. It is also in Hindi and Marathi (at `hi/` and `mr/`). Every page is rendered from the committed reports, so the site cannot drift from the frozen sheet.

**New here?** Read [How this was built](docs/learning-pathway.md), the textbook walkthrough of the maths and models, with the scores and the lessons. For every formula in one place, read [the mathematics of the 2027 predictions](docs/methodology.md).

**The 2027 ceilings:** [`reports/ceilings-2027.md`](reports/ceilings-2027.md) (and [CSV](reports/ceilings-2027.csv)) gives every team's bid ceilings in three tiers (its best plan, then backups as rivals take its targets) and a band-only ceiling for each player with no usable history. Read the [readiness note](reports/readiness-2027.md) first: the sheet is an untested walk-away guide, and the note says what it rests on and where it is weak. The sheet is frozen at the git tag `m6-freeze`, the pipeline as it stood before the auction; the official pool was rechecked on 14 December 2026 and had not changed. The per-player buyer forecast is in [`reports/buyer-forecast-2027.csv`](reports/buyer-forecast-2027.csv), and the [auction-day cheat sheet](docs/auction-day.md) explains how to re-plan a team during the auction.

## Status

| Layer | State | Headline |
|---|---|---|
| Rules engine and 2026 replay | Built | All 77 sales replay; every team's final purse reproduced. The replay corrected a wrong published bid ladder. |
| Stage 1 player valuation | Built | The model does not beat the baseline in every held-out season, so the interface serves the baseline. |
| Market model | Built | Buyer and P(sold \| shortlisted) are narrowly usable (pools reconciled player by player with the official lists); the 2026 record predates the P(sold) model. Price is no better than a base-price lookup. |
| One-shot 2026 backtest | Recorded | See [`reports/backtest-2026.md`](reports/backtest-2026.md). |
| Bid-ceiling allocation engine | Built (integer program) | A ceiling for every player and team, with history labels. A retrospective 2026 replay keeps every squad legal. Monte Carlo not built: three tiers of targets and a `replan` command cover backups instead. |
| 2027 ceiling sheet | Published and frozen (`m6-freeze`), untested | Three tiers of targets for all ten teams, 282 players; see the [readiness note](reports/readiness-2027.md). |
| Public site | Live | 2027 predictions home page with a team picker, bid ceilings, purses and slots, 2023 to 2026 results, a page for team analysts, and the learning pathway. Player photos are limited to Wikimedia Commons files with an independently confirmed licence; everyone else gets an initials avatar. |
| 2027 scorecard | Not started | After the auction on 16 December 2026, the frozen predictions will be scored against the real results and published, hits and misses alike. |

## What has been tested

The one-shot 2026 test scored the pipeline frozen at `m4-freeze`. Several components changed after it, so it is not evidence for the pipeline served today. Current choices rest on the 2023 and 2024 mini-auction folds. No part of the current pipeline has an independent 2026 test: 2026 has been seen, so any later check on it is a retrospective.

| Component | Frozen 2026 test (`m4-freeze`, scored once) | Current verdict (2023 and 2024 folds) | Served for 2027 |
|---|---|---|---|
| Price band | Model 0.242 pinball against baseline 0.213: the model lost | The model does not beat the baseline in both folds | Baseline band (percentiles within the base-price band), the comparator in the 2026 test, not its headline |
| Winning team | Model 2.237 log loss against uniform 2.303: the model won | The model beats uniform in both folds (2.285 against 2.303) | Buyer model, as a pre-auction prior |
| P(sold \| shortlisted) | Not scored: the model did not exist yet | The model beats the band sale rate in both folds (0.468 against 0.487, 0.475 against 0.490) | Sale model |
| Season points | Baseline 0.545 Spearman (headline) against model 0.583 | The model does not beat the baseline in every season | Baseline |
| FMV | Flat-rate baseline only | The power-liquidity curve beats the flat rate in both folds (1.083 against 1.115, 1.354 against 1.396) | Power-liquidity curve, added after the test |
| Bid ceilings (M5) | Not built | No fold verdict. A retrospective 2026 replay keeps every squad legal; the ceilings beat a band-median strategy for 5 of 10 teams (not used to choose the cap: 2026 has been seen) | Served as an untested walk-away guide: the 2027 sheet |

## Documentation index

Start with [How this was built](docs/learning-pathway.md) for the maths and the reasoning, use the diagrams for a visual tour, then follow the requirements for the detail behind each layer.

### Diagrams

[`docs/diagrams`](docs/diagrams/README.md) holds the full set, written in Mermaid and rendered by GitHub.

| Diagram | What it shows |
|---|---|
| [1. System overview](docs/diagrams/01-system-overview.md) | Inputs, layers, outputs and milestone progress |
| [2. Package architecture](docs/diagrams/02-package-architecture.md) | Module dependencies in `src/auction` |
| [3. Data pipeline](docs/diagrams/03-data-pipeline.md) | Raw sources to committed datasets, plus the replay schema |
| [4. Rules engine and replay](docs/diagrams/04-rules-engine-and-replay.md) | Rule checks and the replay loop |
| [5. Player valuation](docs/diagrams/05-valuation-pipeline.md) | Ball-by-ball history to season points and FMV |
| [6. Market model](docs/diagrams/06-market-model.md) | Price, sale and buyer models and their evaluation |
| [7. Backtest and hold-out guard](docs/diagrams/07-backtest-and-holdout-guard.md) | How 2026 stays clean and is scored once |
| [8. CI and testing](docs/diagrams/08-ci-and-testing.md) | What runs on every pull request |

### Functional requirements

What the system must do and why.

- [System specification](ipl_auction_system_specification.md): the auction mechanism, participants, hard constraints, prior approaches, literature, predictable targets and the two-stage pipeline.
- Product requirements per layer, from each plan's Requirements section:

| Layer | Requirements | Acceptance examples |
|---|---|---|
| Rules engine and replay | [Requirements](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#requirements) | [Examples](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#acceptance-examples) |
| Market model | [Requirements](docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md#requirements) | [Examples](docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md#acceptance-examples) |
| Player valuation | [Requirements](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#requirements) | [Examples](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#acceptance-examples) |
| 2026 backtest | [Requirements](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#requirements) | [Examples](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#acceptance-examples) |

### Technical requirements

How it is built and the decisions behind it.

| Layer | Technical decisions | Design and units | Verification |
|---|---|---|---|
| Rules engine and replay | [Key technical decisions](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#key-technical-decisions) | [Design](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#high-level-technical-design), [units](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#implementation-units) | [Contract](docs/plans/2026-12-05-1712-feat-auction-legality-engine-plan.md#verification-contract) |
| Market model | [Key technical decisions](docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md#key-technical-decisions) | [Units](docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md#implementation-units) | [Contract](docs/plans/2026-12-06-1837-feat-market-model-baseline-plan.md#verification-contract) |
| Player valuation | [Key technical decisions](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#key-technical-decisions) | [Design](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#high-level-technical-design), [units](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#implementation-units) | [Contract](docs/plans/2026-12-06-2047-feat-stage1-valuation-plan.md#verification-contract) |
| 2026 backtest | [Key technical decisions](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#key-technical-decisions) | [Design](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#high-level-technical-design), [units](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#implementation-units) | [Contract](docs/plans/2026-12-06-2327-feat-backtest-2026-plan.md#verification-contract) |

Also useful:

- [Concepts](CONCEPTS.md): glossary of project terms (verdict, FMV rate, no-history prior, backtest record).
- [The mathematics of the 2027 predictions](docs/methodology.md): every formula behind the sheet and the site, with a worked example.
- [Auction-day cheat sheet](docs/auction-day.md): using `replan` during the auction.
- [Lessons learned](docs/solutions/logic-errors/):
  - [no-history flag](docs/solutions/logic-errors/baseline-no-history-flag.md)
  - [FMV from points flattens](docs/solutions/logic-errors/fmv-from-points-flattens.md)
  - [P(sold) conditions on the shortlist](docs/solutions/logic-errors/p-sold-conditions-on-the-shortlist.md)
  - [unique name matching](docs/solutions/logic-errors/pool-unique-name-matching.md)
  - [a role-prior cell can hold one player](docs/solutions/logic-errors/role-prior-cells-can-hold-one-player.md)
  - [scorecard names need alternate names](docs/solutions/logic-errors/scorecard-names-need-alternate-names.md)
  - [the served FMV curve holds 2026 prices](docs/solutions/logic-errors/served-fmv-curve-holds-2026-prices.md)
  - [the served model must follow the verdict](docs/solutions/logic-errors/served-model-must-follow-verdict.md)
- [Rule files](rules/): purse, squad bounds, overseas cap and bid ladder per year, each with a source.

### Results and reports

| Report | Contents |
|---|---|
| [2026 replay](reports/2026-mini-auction-replay.md) | Every rule check on the real 2026 auction |
| [Market model baseline](reports/market-model-baseline.md) | Leave-one-auction-out scores for price, sale and buyer |
| [Valuation baseline](reports/valuation-baseline.md) | Per-season scores, FMV rate and the verdict |
| [2026 backtest](reports/backtest-2026.md) | The single recorded test on 2026 |
| [2026 retrospective](reports/2026-retrospective-current.md) | Current market-code diagnostic; separate from the frozen test |
| [Ceiling replay check](reports/ceiling-replay-2026.md) | The M5 ceilings against naive strategies on 2026; retrospective |
| [2027 ceiling sheet](reports/ceilings-2027.md) | Every team's ceilings, in three tiers, for the 2027 auction ([CSV](reports/ceilings-2027.csv)) |
| [2027 buyer forecast](reports/buyer-forecast-2027.csv) | Each team's chance of buying each player if he sells (a pre-auction prior; it does not enter the ceilings) |
| [2027 readiness note](reports/readiness-2027.md) | Inputs, coverage and error by history status, and the open assumptions behind the sheet |

### Learning pathway

**Start here if you want the maths, not just the results.** [How this was built](docs/learning-pathway.md) is the project's textbook: the rules, the statistics, the probability, the models, the 2026 scores, and the lessons, written for a reader with no machine-learning or Python background. It is also the main page of the [learning pathway on the site](https://kshitijv97.github.io/ipl-auction-war-room/learn.html).

The older course-and-book reading list is kept as the textbook's [Appendix D](docs/learning-pathway.md#appendix-d-reading-list), so you can go from an explanation of a model to a free source for learning it.

## Try it

Requires Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
uv run pytest -q
```

```bash
uv run python -m auction replay data/2026
```

The market, valuation and backtest commands need the `model` extra:

```bash
uv run --extra model python -m auction market-report
uv run --extra model python -m auction valuation-report
```

The 2027 ceiling sheet, and a re-plan for one team during the auction (purse in lakh; `--gone` lists players already sold, by name or id):

```bash
uv run --extra model python -m auction ceiling-sheet 2027 --out reports/ceilings-2027.md --csv reports/ceilings-2027.csv
```

```bash
uv run --extra model python -m auction replan 2027 CSK --purse 2805 --open-slots 6 --open-overseas 2 --gone "Pathum Nissanka,Allah Mohammad Ghazanfar"
```

The site lives on the `gh-pages` branch. Its pages are rendered from the committed reports, for example the predictions home page:

```bash
uv run python scripts/render_predictions_page.py --site ../auction-war-room-pages
```

`backtest` refuses to run once `data/backtest/2026.json` exists, so it will not run again.

## Repository map

| Path | Contents |
|---|---|
| `src/auction/` | The package: rules, replay, `market/`, `valuation/`, `backtest/` |
| `data/<year>/` | Replay inputs per auction; `data/valuation/` holds match history and the verdict; `data/backtest/` holds the 2026 record |
| `data/raw/` | Raw downloads, kept so builds are reproducible |
| `rules/` | Sourced rule values per year |
| `scripts/` | Dataset builds, cross-checks, and the site renderers (predictions home page, bid ceilings, learning page, results data, player photos) |
| `reports/` | Committed, CI-checked reports |
| `docs/` | Diagrams, plans and lessons learned |
| `tests/` | Unit tests and small fixtures |

Figures come from iplt20.com and published media coverage. Nothing here is an official IPL statement.
