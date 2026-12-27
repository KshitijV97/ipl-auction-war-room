# 2027 ceiling sheet: readiness note

Written 14 December 2026, two days before the 2027 Mini Auction (16 December 2026). It records what the published sheet ([`ceilings-2027.md`](ceilings-2027.md), [`ceilings-2027.csv`](ceilings-2027.csv)) rests on, what has and has not been tested, and the assumptions a reader should know before using a ceiling. It closes the readiness note asked for by the [pre-M5 remediation gate](../docs/plans/2026-12-07-pre-m5-remediation-plan.md).

## Verdict

The sheet is published as an **untested walk-away guide**. Every ceiling is legal under the 2027 rules and no higher than its market cap (the larger of the price band's 90th percentile and the FMV median), but no part of the pipeline that produced it has an independent test: the frozen 2026 backtest scored an earlier pipeline, and the 2026 ceiling replay is retrospective because 2026 has been seen.

## Inputs

Served through `data/serving/2027.json` (SHA-256 `c6c9a0e8…f73fb08216`), which `auction.serving.check` compares with the code, the verdicts and 34 pinned input hashes before any fit; CI runs the same check.

| Input | SHA-256 |
|---|---|
| `data/2027/pool.csv` (282 players, the official list of 3 December 2026) | `9d8a06d9e432a0bef035f0c83c216e5ebe6d50430f108763e4aefcb96d3d518e` |
| `data/2027/teams.csv` (official purses and retentions) | `e3c81b13cc514bacc9fdd9b638dd67c7e3342b81e654b41aa1ff22f73fb08216` |
| `raw/2027/iplt20_auction_list.pdf` | `50dfb5ba5a9d73b70c4766ef6e6b6dd163274e352d7bb4a6013b2cdf36e37fb8` |
| Training data, verdicts, rules | Pinned in `data/serving/2027.json` under `inputs` |

| Component | Trained on | Served | Evidence (2023 and 2024 folds) |
|---|---|---|---|
| Price band | 2023 to 2026 | `PriceBaseline` (quantiles within base-price bands) | The model does not beat it |
| P(sold \| shortlisted) | 2023 to 2026, reconciled rows | `SoldModel` | Beats the band sale rate in both folds |
| Buyer | 2023 to 2026 | `BuyerModel` | Beats uniform in both folds; **not used by the ceilings** (below) |
| Season points | 2023 to 2026 seasons | Baseline | The model does not beat it in every season |
| FMV | 2023, 2024, 2026 mini auctions | `power_liquidity`, a = -4.468, b = 0.772 | Beats the flat rate in both folds |

## Coverage and error by history status

From `scripts/readiness_coverage.py`. Each verdict fold rebuilds the ceiling inputs as it would have seen them (market model on the other years, FMV curve on the other mini auction only) and scores the sold players. *FMV hit*: the price falls inside the FMV 10th to 90th percentile. *FMV error*: median absolute log(price / FMV median); 1.0 is a factor of about 2.7. *Band hit*: the price falls inside the served band.

**2023 fold** (market on 2024 and 2025; FMV curve on 2024)

| History | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| linked | 243 | 59 | 83% | 1.08 | 90% |
| thin_history | 38 | 7 | 86% | 1.54 | 86% |
| no_record | 121 | 14 | 100% | 0.60 | 100% |

| Base price | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| ₹30 L | 276 | 42 | 93% | 1.44 | 95% |
| ₹40 L to ₹1 Cr | 96 | 24 | 88% | 0.94 | 92% |
| above ₹1 Cr | 30 | 14 | 64% | 0.52 | 79% |

| Role | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| All-Rounder | 134 | 28 | 89% | 0.84 | 93% |
| Batter | 81 | 17 | 82% | 1.31 | 82% |
| Bowler | 139 | 27 | 93% | 0.92 | 93% |
| Wicketkeeper | 48 | 8 | 62% | 1.30 | 100% |

**2024 fold** (market on 2023 and 2025; FMV curve on 2023)

| History | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| linked | 218 | 56 | 59% | 1.35 | 77% |
| thin_history | 22 | 5 | 60% | 1.71 | 40% |
| no_record | 92 | 11 | 91% | 0.44 | 91% |

| Base price | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| ₹30 L | 214 | 34 | 82% | 1.60 | 79% |
| ₹40 L to ₹1 Cr | 82 | 19 | 53% | 1.34 | 58% |
| above ₹1 Cr | 36 | 19 | 42% | 1.20 | 89% |

| Role | Pool | Sold | FMV hit | FMV error | Band hit |
|---|---:|---:|---:|---:|---:|
| All-Rounder | 93 | 16 | 94% | 0.44 | 100% |
| Batter | 66 | 19 | 63% | 1.51 | 74% |
| Bowler | 135 | 29 | 45% | 1.75 | 66% |
| Wicketkeeper | 38 | 8 | 75% | 1.07 | 75% |

How to read these:

- **The band is the better-calibrated range.** It covers the price at least as often as the FMV interval in almost every row, and much more often for linked players in 2024 (77% against 59%).
- **FMV is a loose anchor.** For linked players the median miss is a factor of 3 to 4. This is the same finding as the valuation report.
- **The no_record rows look good but are not.** Unlinked players who sold were mostly ₹30 L uncapped players bought near base, where the wide role-prior interval and the band both cover them easily. The tail is unbounded: in the frozen 2026 record, Cameron Green sold for ₹25.20 Cr against a no-history FMV of ₹4.72 Cr. That is why uncalibrated rows get only a band-only ceiling and never an FMV one.
- **Cells are small.** Five to sixty sold players a cell; a few players move a rate by ten points.

## The 2027 pool

282 players: 182 calibrated (linked, with enough recent matches), 18 `thin_history` and 82 `no_record`. The 100 uncalibrated players are left out of every squad plan and carry a band-only ceiling. Link sources are in the sheet's player table; Ghazanfar, Duan Jansen and other hand-checked links come from `data/valuation/id_overrides.csv`.

## What the sheet contains

- **Tier 1:** for each team, the calibrated players in its best squad plan (at most one per open slot), each with a ceiling and the limit that set it (plan, market cap or legal limit).
- **Tiers 2 and 3:** the best plan once every tier 1 target has gone elsewhere, then once every tier 1 and tier 2 target has, each with ceilings from its own plan. The ten opening plans overlap heavily (10 distinct tier 1 players across the league) because every team values players the same way, so most teams will lose most of their tier 1 targets.
- **Band-only ceilings** for the 100 uncalibrated players: the band's 90th percentile, or the legal limit if lower. It is how far the market has gone for players at that base price, not a value for the player.
- **Re-planning on the day:** `python -m auction replan 2027 <team> --purse <lakh> --open-slots <n> --open-overseas <n> --gone "<names or ids>"` re-solves one team from its live state and the players still to come, in about 35 seconds. It checks the team, purse, slots and names before fitting, accepts a gone file and a unique last name, and suggests the closest name for a typo. See the [auction-day cheat sheet](../docs/auction-day.md).

## Assumptions and open questions

1. **Value is median season points from the baseline.** The season-points model did not beat the baseline, so value comes from recent per-match points times expected matches. Points are fantasy points from `rules/fantasy_points.json`, not wins.
2. **The market cap is the larger of the band's 90th percentile and the FMV median** (user decision, 14 December 2026, revised the same day). The price band is a distribution of real sale prices by base price, so its 90th percentile is a fair "the market has gone this far" limit. The FMV interval is not a price range: its 90th percentile runs about three times its median because the season-points range starts at zero, so only the FMV median is used. The M5 rule took both 90th percentiles and gave Atharva Taide (base ₹30 L) an ₹11.40 Cr ceiling; he now gets ₹3.60 Cr (his FMV median, ₹3.79 Cr, rounded down to the bid ladder). An interim rule used both medians; it kept Taide at ₹3.60 Cr but also held players whose band runs well above the median, such as Allah Mohammad Ghazanfar (₹4.60 Cr then, ₹12.00 Cr now) and Deepak Chahar (₹5.60 Cr then, ₹17.40 Cr now), to the typical price, so most teams would have dropped out of every contested lot. The cap is a judgement, not a tested choice.
3. **Every team uses the same values.** The plans ignore team-specific needs (roles, a missing keeper, the playing-XI overseas cap of 4), so a team's own judgement on fit comes on top of the sheet.
4. **Expected cost** is P(sold) times the larger of the band and FMV medians, plus base price when unsold. A team plans as if it pays that for each target.
5. **No Monte Carlo** (user decision, 14 December 2026: build it only if it is needed). The plan's U5 (simulated lot order and rival buyers) was not built. Its main use would have been backups when rivals take a target; the tiers and `replan` cover that deterministically. Its other purpose, a stress test of the buyer prior against uniform weights (gate item P1-6), has nothing to test without it: **buyer probabilities do not enter any ceiling**, so the model and uniform weights give the same sheet. The live buyer prior (`auction.market.live`) stays a published forecast only.
6. **Lot order** is the published list order. Accelerated rounds will reorder unsold and late-nominated players; the ceilings do not depend on order, but `replan` should be run on the live state.
7. **The list can change.** If players withdraw before 16 December, rebuild `data/2027` from a fresh fetch, re-pin the manifest (`python -m auction serving-pin 2027`) and regenerate the sheet. **Rechecked 14 December 2026 (20:02 UTC feed update):** a fresh fetch of both official feeds still lists the same 282 players with the same lot order, base prices, roles and capped status, and every team's purse and retained squad are unchanged. The only differences were the feeds' timestamps and two players' ages, which no part of the pipeline reads, so `data/2027` and the sheet were not rebuilt. The official list PDF of 3 December is still the one served. The merge commit that brings this note into `main` is tagged `m6-freeze`: the pipeline and sheet as they stood before the auction.
8. **2026 replay:** row order is not lot order, so reserve and squad-margin paths are estimates; final purses reconcile exactly. With the current cap, the ceilings strategy beats the band-median strategy for 5 of 10 teams and the FMV-median one for 9 of 10, and its league total, 9,678 realised points, is above the band median's 8,614 and the real buys' 7,106, the same result as the M5 cap. The interim median cap scored 3 of 10 and 6,699. The cap was not chosen by these numbers: 2026 has been seen, so the replay cannot be used to pick between caps, and it is one season and a single-team counterfactual.

## Checks run

- `uv run --extra model pytest`, `ruff check`, `ruff format --check`, the dataset checks and the serving-manifest check.
- CI regenerates the sheet and fails if the committed copy differs.
- `data/backtest/2026.json` and `reports/backtest-2026.md` are unchanged.
